"""Phase 4 tests: entitlement revocation/expiry blocks protected access.

Covers PurchaseEntitlement status gating on protected profile/CV download:

* An ``active`` PurchaseEntitlement grants CV download access (HTTP 200).
* A non-active entitlement (``expired``, ``revoked``, ``inactive``) blocks
  protected access with HTTP 404, both through the API and through the
  ``authorize_download`` service.

Ref policy: OBR-024 (revocation/expiry policy open). This test pins the
behaviour that only ``status='active'`` authorises access.

S3/presigned download is mocked -- no real object store is used.
"""

import uuid

import pytest
from django.contrib.auth import get_user_model
from rest_framework import status
from rest_framework.test import APIClient

from apps.core.exceptions import NotFoundError
from apps.discovery.models import CVDownload, PurchaseEntitlement
from apps.discovery.services import authorize_download
from apps.employees.models import EmployeeCV, EmployeeProfile
from apps.employers.models import EmployerProfile
from apps.payments.models import Order, OrderItem, Payment
from apps.pricing.models import ProfilePrice

User = get_user_model()

PASSWORD = "Phase2TestPass123!"

DOWNLOAD_URL = "/api/v1/discovery/candidates/{}/cv/download"

NON_ACTIVE_STATUSES = ["expired", "revoked", "inactive"]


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
        effective_from=__import__("django.utils.timezone", fromlist=["now"]).now(),
        is_active=is_active,
        changed_by=None,
    )


def _discoverable_employee(price_paise=50000):

    category = _make_category()
    subcategory = _make_subcategory(category)
    _make_price(subcategory=subcategory, price_paise=price_paise)
    return _make_employee(category=category, subcategory=subcategory)


def _make_entitlement(employer, employee, status="active", price_paise=50000):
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
        status=status,
    )


def _make_current_cv(employee, version=1, s3_key="private/cvs/key.pdf"):
    from django.utils import timezone

    return EmployeeCV.objects.create(
        employee=employee,
        version=version,
        s3_key=s3_key,
        original_filename="cv.pdf",
        mime_type="application/pdf",
        size_bytes=100,
        sha256="a" * 64,
        is_current=True,
        validated_at=timezone.now(),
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
# API-level: CV download gated on active entitlement
# ---------------------------------------------------------------------------


@pytest.mark.django_db
def test_active_entitlement_grants_cv_download(api, mock_presigned_download):
    """Active entitlement → CV download returns 200 and records the version."""
    employer = _make_employer()
    client = _make_employer_client(employer)
    emp = _discoverable_employee()
    profile = emp.employee_profile
    cv = _make_current_cv(profile, version=1)
    _make_entitlement(employer, profile, status="active")

    url = DOWNLOAD_URL.format(profile.id)
    resp = client.post(url, format="json")
    assert resp.status_code == status.HTTP_200_OK, resp.data
    assert resp.data["cv_version"] == cv.version
    assert resp.data["download_url"] == "https://example.com/presigned-download"

    download = CVDownload.objects.get(employer=employer, employee=profile)
    assert download.cv_version == cv.version
    assert download.cv_id == cv.id
    assert download.entitlement.status == "active"


@pytest.mark.django_db
@pytest.mark.parametrize("entitlement_status", NON_ACTIVE_STATUSES)
def test_non_active_entitlement_blocks_cv_download_404(
    api, mock_presigned_download, entitlement_status
):
    """Expired/revoked/inactive entitlement → CV download returns 404 not_found."""
    employer = _make_employer()
    client = _make_employer_client(employer)
    emp = _discoverable_employee()
    profile = emp.employee_profile
    _make_current_cv(profile, version=1)
    _make_entitlement(employer, profile, status=entitlement_status)

    url = DOWNLOAD_URL.format(profile.id)
    resp = client.post(url, format="json")
    assert resp.status_code == status.HTTP_404_NOT_FOUND, resp.data
    assert resp.data["code"] == "not_found"

    # No download record may be created when access is denied.
    assert not CVDownload.objects.filter(employer=employer, employee=profile).exists()


@pytest.mark.django_db
def test_cross_employer_with_active_entitlement_still_404(api, mock_presigned_download):
    """An employer without any entitlement for the employee gets 404 not_found."""
    owner = _make_employer()
    other = _make_employer(company="Other")
    client = _make_employer_client(other)
    emp = _discoverable_employee()
    profile = emp.employee_profile
    _make_current_cv(profile, version=1)
    _make_entitlement(
        owner, profile, status="active"
    )  # owner's entitlement, not other's

    url = DOWNLOAD_URL.format(profile.id)
    resp = client.post(url, format="json")
    assert resp.status_code == status.HTTP_404_NOT_FOUND, resp.data
    assert resp.data["code"] == "not_found"


# ---------------------------------------------------------------------------
# Service-level: authorize_download gated on active entitlement
# ---------------------------------------------------------------------------


@pytest.mark.django_db
def test_authorize_download_active_returns_entitlement():
    """authorize_download returns the entitlement when status is active."""
    employer = _make_employer()
    emp = _discoverable_employee()
    profile = emp.employee_profile
    ent = _make_entitlement(employer, profile, status="active")

    result = authorize_download(employer=employer, employee=profile)
    assert result.id == ent.id
    assert result.status == "active"


@pytest.mark.django_db
@pytest.mark.parametrize("entitlement_status", NON_ACTIVE_STATUSES)
def test_authorize_download_non_active_raises_404(entitlement_status):
    """authorize_download raises NotFoundError (404/not_found) for non-active entitlements."""
    employer = _make_employer()
    emp = _discoverable_employee()
    profile = emp.employee_profile
    _make_entitlement(employer, profile, status=entitlement_status)

    with pytest.raises(NotFoundError) as exc:
        authorize_download(employer=employer, employee=profile)
    assert exc.value.code == "not_found"
    assert exc.value.status_code == status.HTTP_404_NOT_FOUND


@pytest.mark.django_db
def test_authorize_download_no_entitlement_raises_404():
    """authorize_download raises NotFoundError (404/not_found) when no entitlement row exists."""
    employer = _make_employer()
    emp = _discoverable_employee()
    profile = emp.employee_profile

    with pytest.raises(NotFoundError) as exc:
        authorize_download(employer=employer, employee=profile)
    assert exc.value.code == "not_found"
    assert exc.value.status_code == status.HTTP_404_NOT_FOUND
