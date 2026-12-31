"""Phase 8 regression tests: security-hardening findings.

Covers the gaps identified in the Phase 8 security audit:

1. Cross-employer IDOR on ``EmployerFullProfileView`` -- a non-entitled
   employer must receive 404 (never 403/200) so profile/entitlement existence
   is not disclosed.
2. Cross-employer IDOR on CV download -- same 404 contract, with a positive
   control proving the entitled employer can still download.
3. Stale-session access after a ban -- an inactive user (and a session whose
   ``session_version`` was bumped) must be blocked by ``IsRole.is_active`` /
   session invalidation, even when a valid entitlement still exists.
4. Audit-log PII -- password-reset audit metadata must not contain the raw
   email (the request path stores ``email_hash``; failed OTP attempts must
   follow the same invariant).
5. ``EmployerFullProfileView`` is audited (``profile.viewed_full``).
6. Money is stored as integer paise in INR only.

Server-side enforcement only: the tests drive the HTTP API with real ORM data
and never trust a client-supplied entitlement/ownership flag. No production
code is modified by this file.
"""

import hashlib
import json
import uuid

import pytest
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APIClient

from apps.audit.models import AuditLog
from apps.catalog.models import Category, Subcategory
from apps.discovery.models import CVDownload, PurchaseEntitlement
from apps.employees.models import EmployeeCV, EmployeeProfile
from apps.employers.models import EmployerProfile

# Order was relocated to the payments app (db_table ``employees_order``).
# Import it from its current home; the old employees import is stale.
from apps.payments.models import Order, OrderItem, Payment
from apps.pricing.models import ProfilePrice

User = get_user_model()

PASSWORD = "P8RegressionPass123!"
NEW_PASSWORD = "P8RegressionNew123!"

FULL_PROFILE_URL = "/api/v1/employees/{employee_id}/full"
CV_DOWNLOAD_URL = "/api/v1/discovery/candidates/{employee_id}/cv/download"
PASSWORD_RESET_REQUEST_URL = "/api/v1/auth/password-reset/request"
PASSWORD_RESET_CONFIRM_URL = "/api/v1/auth/password-reset/confirm"

CANDIDATE_NAME = "Candidate Zebra"


def _email():
    return f"p8reg{uuid.uuid4().hex[:10]}@twodots.test"


def _make_user(role, email=None, full_name=None, is_active=True):
    return User.objects.create_user(
        email=email or _email(),
        password=PASSWORD,
        full_name=full_name or f"{role} user",
        role=role,
        is_active=is_active,
    )


def _make_employer(company="Test Co"):
    user = _make_user("employer")
    EmployerProfile.objects.create(user=user, company_name=company)
    return user


def _make_employer_client(user):
    client = APIClient()
    client.force_authenticate(user=user)
    return client


def _make_catalog(price_paise=50000):
    """Create a category/subcategory and an active subcategory-scoped INR price.

    A subcategory-scoped price must have ``category=None`` (the model's
    ``clean`` and the DB scope-references check both require this).
    """
    category = Category.objects.create(
        name="Engineering",
        slug=f"p8reg-cat-{uuid.uuid4().hex[:8]}",
    )
    subcategory = Subcategory.objects.create(
        name="Software Developer",
        slug=f"p8reg-sub-{uuid.uuid4().hex[:8]}",
        category=category,
    )
    price = ProfilePrice.objects.create(
        scope_type="subcategory",
        category=None,
        subcategory=subcategory,
        price_paise=price_paise,
        currency="INR",
        effective_from=timezone.now(),
        is_active=True,
        changed_by=None,
    )
    return category, subcategory, price


def _make_employee_profile(category, subcategory, *, full_name=CANDIDATE_NAME):
    user = _make_user("employee", full_name=full_name)
    profile = EmployeeProfile.objects.create(
        user=user,
        category=category,
        subcategory=subcategory,
        visibility=EmployeeProfile.Visibility.PUBLIC,
        job_status=EmployeeProfile.JobStatus.LOOKING,
    )
    return user, profile


def _make_discoverable_employee(price_paise=50000):
    category, subcategory, price = _make_catalog(price_paise=price_paise)
    user, profile = _make_employee_profile(category, subcategory)
    return user, profile, price


def _make_cv(profile, version=1, is_current=True):
    """Create an EmployeeCV; a current CV requires ``validated_at`` (DB check)."""
    return EmployeeCV.objects.create(
        employee=profile,
        version=version,
        s3_key=f"private/cvs/p8reg/v{version}.pdf",
        original_filename="cv.pdf",
        mime_type="application/pdf",
        size_bytes=100,
        sha256="a" * 64,
        is_current=is_current,
        validated_at=timezone.now() if is_current else None,
        kind=EmployeeCV.Kind.GENERATED,
        generation_status=EmployeeCV.GenerationStatus.READY,
    )


def _make_entitlement(employer, profile, price, price_paise=None):
    """Create a paid order + confirmed payment + active entitlement."""
    amount = price.price_paise if price_paise is None else price_paise
    order = Order.objects.create(
        employer=employer,
        idempotency_key=f"p8reg-ent-{uuid.uuid4().hex[:12]}",
        cart_contents_hash="p8reg",
        total_paise=amount,
        currency="INR",
        status="paid",
    )
    payment = Payment.objects.create(
        order=order,
        razorpay_payment_id=f"pay_{uuid.uuid4().hex[:16]}",
        amount_paise=amount,
        currency="INR",
        status="confirmed",
        verified_at=timezone.now(),
    )
    item = OrderItem.objects.create(
        order=order,
        employee=profile,
        profile_price=price,
        category_label=profile.category.name,
        subcategory_label=profile.subcategory.name,
        price_version=price.version,
        unit_price_paise=amount,
        currency="INR",
    )
    return PurchaseEntitlement.objects.create(
        employer=employer,
        employee=profile,
        order_item=item,
        order=order,
        payment=payment,
        price_paise=amount,
        status="active",
    )


def _assert_no_pii(response, *subjects):
    body = response.content.decode()
    for subject in subjects:
        assert subject not in body, (
            f"response leaked PII {subject!r}: {body}"
        )


# ---------------------------------------------------------------------------
# 1. Cross-employer IDOR on EmployerFullProfileView
# ---------------------------------------------------------------------------


@pytest.mark.django_db
def test_cross_employer_full_profile_returns_404():
    """Employer A must not read employer B's purchased full profile.

    Contract: cross-employer access returns 404 (never 403 or 200) so the
    existence of the profile/entitlement is not disclosed to A.
    """
    employer_a = _make_employer("Employer A")
    employer_b = _make_employer("Employer B")
    candidate, profile, price = _make_discoverable_employee()
    _make_entitlement(employer_b, profile, price)

    response = _make_employer_client(employer_a).get(
        FULL_PROFILE_URL.format(employee_id=profile.id)
    )

    assert response.status_code == status.HTTP_404_NOT_FOUND, (
        f"cross-employer full-profile access returned {response.status_code} "
        f"({response.data}); the contract requires 404"
    )
    _assert_no_pii(response, candidate.email, candidate.full_name)


# ---------------------------------------------------------------------------
# 2. Cross-employer IDOR on CV download (+ entitled-employer control)
# ---------------------------------------------------------------------------


@pytest.mark.django_db
def test_cross_employer_cv_download_returns_404():
    """Employer A must not download employer B's purchased CV.

    Contract: cross-employer CV download returns 404 (never 403/200). The
    employee is fully discoverable and priced so the denial is caused by the
    missing entitlement, not by an earlier 404.
    """
    employer_a = _make_employer("Employer A")
    employer_b = _make_employer("Employer B")
    candidate, profile, price = _make_discoverable_employee()
    _make_entitlement(employer_b, profile, price)

    response = _make_employer_client(employer_a).post(
        CV_DOWNLOAD_URL.format(employee_id=profile.id),
        data={},
        format="json",
    )

    assert response.status_code == status.HTTP_404_NOT_FOUND, (
        f"cross-employer CV download returned {response.status_code} "
        f"({response.data}); the contract requires 404"
    )
    _assert_no_pii(response, candidate.email, candidate.full_name)


@pytest.mark.django_db
def test_entitled_employer_can_download_own_cv(monkeypatch):
    """Control: the 404 above is specific to a non-entitled employer.

    Without this positive case, an implementation that denied every CV
    download would also pass the cross-employer test. S3/presigned generation
    is mocked so no object store is contacted.
    """
    monkeypatch.setattr(
        "apps.discovery.views.generate_presigned_download_url",
        lambda key, expires_in=3600, filename=None: (
            "https://example.com/presigned-download"
        ),
    )
    employer = _make_employer()
    candidate, profile, price = _make_discoverable_employee()
    _make_entitlement(employer, profile, price)
    _make_cv(profile, version=1, is_current=True)

    response = _make_employer_client(employer).post(
        CV_DOWNLOAD_URL.format(employee_id=profile.id),
        data={},
        format="json",
    )

    assert response.status_code == status.HTTP_200_OK, response.data
    assert response.data["cv_version"] == 1
    assert response.data["download_url"] == "https://example.com/presigned-download"
    assert CVDownload.objects.filter(
        employer=employer, employee=profile, cv_version=1
    ).exists()


# ---------------------------------------------------------------------------
# 3. Stale-session access after a ban (is_active / session invalidation)
# ---------------------------------------------------------------------------


@pytest.mark.django_db
def test_deactivated_employer_blocked_from_protected_endpoint():
    """An inactive employer with a still-valid entitlement is blocked (401/403).

    The entitlement exists, so a missing ``IsRole.is_active`` check would yield
    200. This therefore proves the permission layer, not just entitlement
    lookup.
    """
    employer = _make_employer()
    candidate, profile, price = _make_discoverable_employee()
    _make_entitlement(employer, profile, price)

    employer.is_active = False
    employer.save(update_fields=["is_active"])

    response = _make_employer_client(employer).get(
        FULL_PROFILE_URL.format(employee_id=profile.id)
    )

    assert response.status_code in (
        status.HTTP_401_UNAUTHORIZED,
        status.HTTP_403_FORBIDDEN,
    ), response.data
    assert response.status_code != status.HTTP_200_OK


@pytest.mark.django_db
def test_stale_session_rejected_after_ban():
    """A session captured before a ban is rejected after the ban.

    Simulates the ban by deactivating the user and bumping ``session_version``
    (the model's session-invalidation mechanism). The same APIClient/session
    must not access the protected endpoint afterwards.
    """
    employer = _make_employer()
    candidate, profile, price = _make_discoverable_employee()
    _make_entitlement(employer, profile, price)

    client = APIClient()
    client.force_login(
        employer, backend="django.contrib.auth.backends.ModelBackend"
    )

    # Sanity: the pre-ban session is valid and entitled.
    sanity = client.get(FULL_PROFILE_URL.format(employee_id=profile.id))
    assert sanity.status_code == status.HTTP_200_OK, sanity.data

    employer.is_active = False
    employer.session_version += 1
    employer.save(update_fields=["is_active", "session_version"])

    response = client.get(FULL_PROFILE_URL.format(employee_id=profile.id))
    assert response.status_code in (
        status.HTTP_401_UNAUTHORIZED,
        status.HTTP_403_FORBIDDEN,
    ), response.data
    assert response.status_code != status.HTTP_200_OK


# ---------------------------------------------------------------------------
# 4. Audit-log PII: password reset metadata must not contain the raw email
# ---------------------------------------------------------------------------


@pytest.mark.django_db
def test_password_reset_audit_metadata_excludes_raw_email():
    """The password-reset request audit stores ``email_hash``, not the raw email.

    Asserts the raw address is absent from the metadata (key and serialized
    value) and that the audit is scoped to the requesting user.
    """
    email = _email()
    user = _make_user("employee", email=email, full_name="Reset User")
    client = APIClient()

    response = client.post(
        PASSWORD_RESET_REQUEST_URL,
        {"email": email},
        format="json",
        REMOTE_ADDR="10.81.0.1",
    )

    assert response.status_code == status.HTTP_200_OK, response.data
    audit = (
        AuditLog.objects.filter(
            action_code="password_reset.otp_sent", actor=user
        )
        .order_by("-created_at")
        .first()
    )
    assert audit is not None, "password_reset.otp_sent audit record missing"
    metadata = audit.metadata or {}
    assert "email" not in metadata, metadata
    assert metadata.get("email_hash") == hashlib.sha256(email.encode()).hexdigest()
    assert email not in json.dumps(metadata), metadata
    assert set(metadata) <= {"email_hash", "purpose"}, metadata
    assert audit.target_type == "user"
    assert str(audit.target_id) == str(user.id)


@pytest.mark.django_db
def test_password_reset_failed_otp_audit_excludes_raw_email():
    """A failed password-reset OTP must not store the raw email in audit metadata.

    The ``email_otp.failed`` record must follow the same no-raw-PII invariant as
    the successful request path. This test also proves the failure path was
    exercised (the audit exists) so the assertion is not vacuous.
    """
    email = _email()
    _make_user("employee", email=email, full_name="Reset Failure User")
    client = APIClient()

    response = client.post(
        PASSWORD_RESET_CONFIRM_URL,
        {
            "email": email,
            "otp": "000000",
            "password": NEW_PASSWORD,
            "password2": NEW_PASSWORD,
        },
        format="json",
        REMOTE_ADDR="10.81.0.2",
    )

    assert response.status_code == status.HTTP_400_BAD_REQUEST, response.data
    failures = list(
        AuditLog.objects.filter(action_code="email_otp.failed").order_by("-created_at")
    )
    assert failures, "email_otp.failed audit record missing (path not exercised)"
    for audit in failures:
        metadata = audit.metadata or {}
        assert email not in json.dumps(metadata), (
            f"raw password-reset email leaked into audit metadata: {metadata}"
        )
        # If an email-ish key is retained, it must not be the raw address.
        assert metadata.get("email") != email, metadata


# ---------------------------------------------------------------------------
# 5. EmployerFullProfileView is audited
# ---------------------------------------------------------------------------


@pytest.mark.django_db
def test_employer_full_profile_is_audited():
    """A successful full-profile view records a profile.viewed_full event."""
    employer = _make_employer()
    candidate, profile, price = _make_discoverable_employee()
    _make_entitlement(employer, profile, price)

    response = _make_employer_client(employer).get(
        FULL_PROFILE_URL.format(employee_id=profile.id)
    )

    assert response.status_code == status.HTTP_200_OK, response.data
    audit = (
        AuditLog.objects.filter(
            action_code="profile.viewed_full",
            target_type="employee_profile",
            target_id=str(profile.id),
        )
        .order_by("-created_at")
        .first()
    )
    assert audit is not None, "profile.viewed_full audit record missing"
    assert audit.actor == employer


# ---------------------------------------------------------------------------
# 6. Money is integer paise in INR only
# ---------------------------------------------------------------------------


def _assert_integer_paise(value, expected):
    assert isinstance(value, int) and not isinstance(value, bool)
    assert value == expected


@pytest.mark.django_db
def test_money_stored_as_integer_paise_in_inr():
    """Monetary values are integer paise in INR; never float/decimal."""
    employer = _make_employer()
    candidate, profile, price = _make_discoverable_employee(price_paise=50000)
    entitlement = _make_entitlement(employer, profile, price, price_paise=50000)

    _assert_integer_paise(entitlement.price_paise, 50000)
    _assert_integer_paise(entitlement.order.total_paise, 50000)
    _assert_integer_paise(entitlement.order_item.unit_price_paise, 50000)
    _assert_integer_paise(entitlement.payment.amount_paise, 50000)
    _assert_integer_paise(price.price_paise, 50000)

    assert entitlement.order.currency == "INR"
    assert entitlement.order_item.currency == "INR"
    assert entitlement.payment.currency == "INR"
    assert price.currency == "INR"

    # The persisted columns must be integer types, not float/decimal.
    for field in (
        entitlement.order._meta.get_field("total_paise"),
        entitlement.order_item._meta.get_field("unit_price_paise"),
        entitlement.payment._meta.get_field("amount_paise"),
        entitlement._meta.get_field("price_paise"),
        price._meta.get_field("price_paise"),
    ):
        assert "Integer" in field.get_internal_type(), (
            f"{field.name} is not an integer paise column: "
            f"{field.get_internal_type()}"
        )


@pytest.mark.django_db
def test_profile_price_rejects_non_inr_currency():
    """The pricing invariant rejects non-INR money at the model boundary."""
    category, subcategory, _ = _make_catalog()
    price = ProfilePrice(
        scope_type="subcategory",
        category=None,
        subcategory=subcategory,
        price_paise=50000,
        currency="USD",
        effective_from=timezone.now(),
        is_active=True,
    )
    with pytest.raises(ValidationError) as excinfo:
        price.full_clean()
    assert "currency" in excinfo.value.message_dict
