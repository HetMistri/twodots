"""Phase 4 tests: CV download records the current (newest) version.

Covers F22b: after a new CV version is uploaded (the current version changes),
download records the NEW version and does not serve the old version.

* ``CVDownload`` logs the exact ``cv.version`` of the current CV.
* When the current version changes after an entitlement is created, the next
  download records the new version, not the stale one.

S3/presigned download is mocked -- no real object store is used.
"""

import uuid

import pytest
from django.contrib.auth import get_user_model
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APIClient

from apps.discovery.models import CVDownload, PurchaseEntitlement
from apps.discovery.services import get_current_cv
from apps.employees.models import EmployeeCV, EmployeeProfile
from apps.employers.models import EmployerProfile
from apps.payments.models import Order, OrderItem, Payment
from apps.pricing.models import ProfilePrice

User = get_user_model()

PASSWORD = "Phase2TestPass123!"

DOWNLOAD_URL = "/api/v1/discovery/candidates/{}/cv/download"


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _make_user(role, email=None, full_name=None):
    return User.objects.create_user(
        email=email or f"t{uuid.uuid4().hex[:8]}@twodots.test",
        password=PASSWORD,
        full_name=full_name or f"{role} user",
        role=role,
    )


def _make_employer(company="Test Co"):
    u = _make_user("employer")
    EmployerProfile.objects.create(user=u, company_name=company)
    return u


def _make_employer_client(user):
    c = APIClient()
    c.force_authenticate(user=user)
    return c


def _make_employee(*, category=None, subcategory=None):
    u = _make_user("employee")
    EmployeeProfile.objects.create(
        user=u,
        category=category,
        subcategory=subcategory,
        visibility=EmployeeProfile.Visibility.PUBLIC,
    )
    return u


def _make_category(name="Engineering", slug=None):
    from apps.catalog.models import Category

    return Category.objects.create(
        name=name, slug=slug or f"cat-{uuid.uuid4().hex[:6]}"
    )


def _make_subcategory(category, name="Software Developer", slug=None):
    from apps.catalog.models import Subcategory

    return Subcategory.objects.create(
        name=name,
        slug=slug or f"sub-{uuid.uuid4().hex[:6]}",
        category=category,
    )


def _make_price(
    category=None,
    subcategory=None,
    price_paise=50000,
    scope_type="subcategory",
    is_active=True,
):
    return ProfilePrice.objects.create(
        scope_type=scope_type,
        category=category,
        subcategory=subcategory,
        price_paise=price_paise,
        currency="INR",
        effective_from=timezone.now(),
        is_active=is_active,
        changed_by=None,
    )


def _discoverable_employee(price_paise=50000):
    category = _make_category()
    subcategory = _make_subcategory(category)
    _make_price(subcategory=subcategory, price_paise=price_paise)
    return _make_employee(category=category, subcategory=subcategory)


def _make_entitlement(employer, employee, price_paise=50000):
    order = Order.objects.create(
        employer=employer,
        idempotency_key=f"ent-{uuid.uuid4().hex[:8]}",
        cart_contents_hash="h",
        total_paise=price_paise,
        currency="INR",
        status="created",
    )
    payment = Payment.objects.create(
        order=order,
        razorpay_payment_id=f"pay-{uuid.uuid4().hex[:8]}",
        amount_paise=price_paise,
        currency="INR",
        status="confirmed",
    )
    order_item = OrderItem.objects.create(
        order=order,
        employee=employee,
        category_label="Engineering",
        subcategory_label="Software Developer",
        price_version=1,
        unit_price_paise=price_paise,
        currency="INR",
    )
    return PurchaseEntitlement.objects.create(
        employer=employer,
        employee=employee,
        order_item=order_item,
        order=order,
        payment=payment,
        price_paise=price_paise,
        status="active",
    )


def _make_cv(employee, version, is_current, s3_key=None):
    """Create a generated profile CV; current versions must be validated."""
    return EmployeeCV.objects.create(
        employee=employee,
        version=version,
        s3_key=s3_key or f"private/cvs/v{version}.pdf",
        original_filename="cv.pdf",
        mime_type="application/pdf",
        size_bytes=100,
        sha256="a" * 64,
        is_current=is_current,
        validated_at=timezone.now() if is_current else None,
        kind=EmployeeCV.Kind.GENERATED,
        generation_status=EmployeeCV.GenerationStatus.READY,
    )


@pytest.fixture
def mock_presigned_download(monkeypatch):
    """Mock presigned download URL generation so no real S3/MinIO is needed."""
    monkeypatch.setattr(
        "apps.discovery.views.generate_presigned_download_url",
        lambda key, expires_in=3600, filename=None: "https://example.com/presigned-download",
    )
    return True


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------


@pytest.mark.django_db
def test_cv_download_records_current_version_after_version_change(
    api, mock_presigned_download
):
    """Entitlement created with v1 current; v2 becomes current; download
    records v2 (the new current), not v1."""
    employer = _make_employer()
    client = _make_employer_client(employer)
    emp = _discoverable_employee()
    profile = emp.employee_profile

    # Entitlement exists while generated profile CV v1 is current.
    _make_entitlement(employer, profile)
    cv1 = _make_cv(profile, version=1, is_current=True)

    # New generated profile CV v2 becomes current, v1 is superseded.
    cv1.is_current = False
    cv1.save(update_fields=["is_current"])
    cv2 = _make_cv(profile, version=2, is_current=True)

    assert get_current_cv(employee=profile).id == cv2.id

    url = DOWNLOAD_URL.format(profile.id)
    resp = client.post(url, format="json")
    assert resp.status_code == status.HTTP_200_OK, resp.data
    assert resp.data["cv_version"] == cv2.version, resp.data

    download = CVDownload.objects.get(employer=employer, employee=profile)
    assert download.cv_version == cv2.version
    assert download.cv_id == cv2.id
    assert download.cv_version != cv1.version


@pytest.mark.django_db
def test_cv_download_old_version_not_served_after_change(api, mock_presigned_download):
    """After the current version changes, no download record references the
    stale version and the response never reports the old version."""
    employer = _make_employer()
    client = _make_employer_client(employer)
    emp = _discoverable_employee()
    profile = emp.employee_profile

    cv1 = _make_cv(profile, version=1, is_current=True)
    _make_entitlement(employer, profile)

    # Generated profile version changes to v2 after entitlement creation.
    cv1.is_current = False
    cv1.save(update_fields=["is_current"])
    cv2 = _make_cv(profile, version=2, is_current=True)

    # Two downloads (simulating repeat access after the version change).
    for _ in range(2):
        resp = client.post(DOWNLOAD_URL.format(profile.id), format="json")
        assert resp.status_code == status.HTTP_200_OK, resp.data
        assert resp.data["cv_version"] == cv2.version

    downloads = CVDownload.objects.filter(employer=employer, employee=profile)
    assert downloads.count() == 2
    assert all(d.cv_version == cv2.version for d in downloads)
    assert not downloads.filter(cv_version=cv1.version).exists()
    assert all(d.cv_id == cv2.id for d in downloads)


@pytest.mark.django_db
def test_cv_download_logs_exact_version(api, mock_presigned_download):
    """CVDownload.cv_version equals the current CV's version exactly."""
    employer = _make_employer()
    client = _make_employer_client(employer)
    emp = _discoverable_employee()
    profile = emp.employee_profile
    _make_cv(profile, version=7, is_current=True)
    _make_entitlement(employer, profile)

    resp = client.post(DOWNLOAD_URL.format(profile.id), format="json")
    assert resp.status_code == status.HTTP_200_OK, resp.data
    assert resp.data["cv_version"] == 7

    download = CVDownload.objects.get(employer=employer, employee=profile)
    assert download.cv_version == 7
    assert download.cv.version == 7
