"""Tests for the Phase 0 remediation changes (FK on_delete behavior,
DB-level constraints, pagination limits, duplicate health endpoint removal).

These tests cover only behavior that was changed by the Phase 0 remediation.
Phase 1 features are intentionally not tested here.
"""

import pytest
from django.contrib.auth import get_user_model
from django.db import IntegrityError, transaction
from django.db.models import ProtectedError
from django.test import Client
from django.utils import timezone
from rest_framework.test import APIRequestFactory

from apps.catalog.models import Category, Subcategory
from apps.core.pagination import TwodotsPagination
from apps.employees.models import EmployeeProfile
from apps.pricing.models import ProfilePrice


def _now():
    return timezone.now()


# ---------------------------------------------------------------------------
# Subcategory.category: nullable, and deleting a Category deactivates (not
# deletes) the referencing Subcategory rows.
# ---------------------------------------------------------------------------


@pytest.mark.django_db
def test_subcategory_category_is_nullable():
    sub = Subcategory(name="Standalone", slug="standalone-sub")
    sub.full_clean()
    sub.save()
    sub.refresh_from_db()
    assert sub.category is None


@pytest.mark.django_db
def test_delete_category_deactivates_subcategories():
    cat = Category.objects.create(name="Engineering", slug="eng-del")
    sub = Subcategory.objects.create(name="Backend", slug="backend-del", category=cat)
    assert sub.category_id == cat.pk

    cat.delete()

    # The Category row is deleted...
    assert not Category.objects.filter(pk=cat.pk).exists()
    # ...but the Subcategory row survives, deactivated, with a severed FK.
    sub.refresh_from_db()
    assert Subcategory.objects.filter(pk=sub.pk).exists()
    assert sub.is_active is False
    assert sub.category is None


# ---------------------------------------------------------------------------
# ProfilePrice scope FKs use PROTECT.
# ---------------------------------------------------------------------------


@pytest.mark.django_db
def test_delete_category_with_profile_price_is_protected():
    cat = Category.objects.create(name="Engineering", slug="eng-pp")
    ProfilePrice.objects.create(
        scope_type="category",
        category=cat,
        price_paise=1000,
        currency="INR",
        effective_from=_now(),
    )
    with pytest.raises(ProtectedError):
        cat.delete()


@pytest.mark.django_db
def test_delete_subcategory_with_profile_price_is_protected():
    cat = Category.objects.create(name="Engineering", slug="eng-pp2")
    sub = Subcategory.objects.create(name="Backend", slug="backend-pp2", category=cat)
    ProfilePrice.objects.create(
        scope_type="subcategory",
        subcategory=sub,
        price_paise=1000,
        currency="INR",
        effective_from=_now(),
    )
    with pytest.raises(ProtectedError):
        sub.delete()


# ---------------------------------------------------------------------------
# User FKs on profile models use PROTECT.
# ---------------------------------------------------------------------------


@pytest.mark.django_db
def test_delete_user_with_employee_profile_is_protected():
    User = get_user_model()
    user = User.objects.create_user(
        email="emp-pp@example.com", password="Pass12345!", full_name="Emp"
    )
    EmployeeProfile.objects.create(user=user)
    with pytest.raises(ProtectedError):
        user.delete()


@pytest.mark.django_db
def test_delete_user_with_subadmin_profile_is_protected():
    User = get_user_model()
    user = User.objects.create_user(
        email="sub-pp@example.com",
        password="Pass12345!",
        full_name="Sub",
        role="subadmin",
    )
    from apps.accounts.models import SubadminProfile

    SubadminProfile.objects.create(user=user)
    with pytest.raises(ProtectedError):
        user.delete()


# ---------------------------------------------------------------------------
# Database-level constraints on ProfilePrice and EmployeeProfile.
# These are enforced at the database level (defense in depth), so they are
# tested by saving invalid data without full_clean().
# ---------------------------------------------------------------------------


@pytest.mark.django_db
def test_profile_price_rejects_zero_price():
    cat = Category.objects.create(name="Engineering", slug="eng-zero")
    with pytest.raises(IntegrityError):
        with transaction.atomic():
            ProfilePrice.objects.create(
                scope_type="category",
                category=cat,
                price_paise=0,
                currency="INR",
                effective_from=_now(),
            )


@pytest.mark.django_db
def test_profile_price_rejects_non_inr_currency():
    cat = Category.objects.create(name="Engineering", slug="eng-usd")
    with pytest.raises(IntegrityError):
        with transaction.atomic():
            ProfilePrice.objects.create(
                scope_type="category",
                category=cat,
                price_paise=100,
                currency="USD",
                effective_from=_now(),
            )


@pytest.mark.django_db
def test_profile_price_scope_requires_matching_references():
    # scope_type=category but no category reference.
    with pytest.raises(IntegrityError):
        with transaction.atomic():
            ProfilePrice.objects.create(
                scope_type="category",
                price_paise=100,
                currency="INR",
                effective_from=_now(),
            )
    # scope_type=category but a subcategory is also set.
    cat = Category.objects.create(name="Engineering", slug="eng-mismatch")
    sub = Subcategory.objects.create(
        name="Backend", slug="backend-mismatch", category=cat
    )
    with pytest.raises(IntegrityError):
        with transaction.atomic():
            ProfilePrice.objects.create(
                scope_type="category",
                category=cat,
                subcategory=sub,
                price_paise=100,
                currency="INR",
                effective_from=_now(),
            )


@pytest.mark.django_db
def test_employee_profile_rejects_zero_salary():
    User = get_user_model()
    user = User.objects.create_user(
        email="emp-salary@example.com", password="Pass12345!", full_name="Emp"
    )
    with pytest.raises(IntegrityError):
        with transaction.atomic():
            EmployeeProfile.objects.create(user=user, expected_salary_paise=0)


# ---------------------------------------------------------------------------
# Pagination: default 20, max 50.
# ---------------------------------------------------------------------------


def test_pagination_defaults():
    p = TwodotsPagination()
    assert p.page_size == 20
    assert p.max_page_size == 50


def test_pagination_page_size_query_clamped_to_max():
    from rest_framework.request import Request

    factory = APIRequestFactory()
    p = TwodotsPagination()
    request = Request(factory.get("/?page_size=100"))
    assert p.get_page_size(request) == 50
    request = Request(factory.get("/?page_size=5"))
    assert p.get_page_size(request) == 5
    request = Request(factory.get("/"))
    assert p.get_page_size(request) == 20


# ---------------------------------------------------------------------------
# Duplicate /api/v1/healthz endpoint has been removed; /healthz is canonical.
# ---------------------------------------------------------------------------


@pytest.mark.django_db
def test_api_v1_healthz_removed():
    client = Client()
    resp = client.get("/api/v1/healthz")
    assert resp.status_code == 404
