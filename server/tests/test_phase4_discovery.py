"""Phase 4 backend tests: candidate discovery, employer cart, CV download.

Covers CandidateListView, CandidatePreviewView, cart CRUD and CV download
authorization. Test-and-report only: no production code is modified.
"""

import uuid

import pytest
from django.contrib.auth import get_user_model
from django.db import IntegrityError, connection
from django.test.utils import CaptureQueriesContext
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APIClient

from apps.catalog.models import Category, Subcategory
from apps.discovery.models import CartItem, CVDownload, PurchaseEntitlement
from apps.employees.models import EmployeeCV, EmployeeProfile
from apps.employers.models import EmployerProfile
from apps.payments.models import Order, OrderItem, Payment
from apps.pricing.models import ProfilePrice

User = get_user_model()

PASSWORD = "Phase2TestPass123!"

CANDIDATES = "/api/v1/discovery/candidates"
CART = "/api/v1/discovery/cart"
CART_ITEMS = "/api/v1/discovery/cart/items"


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _email():
    return f"t{uuid.uuid4().hex[:8]}@twodots.test"


def _make_user(role, email=None, full_name=None):
    return User.objects.create_user(
        email=email or _email(),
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


def _make_employee(
    *,
    category=None,
    subcategory=None,
    headline="Software Engineer",
    city="Pune",
    is_active=True,
    visibility=EmployeeProfile.Visibility.PUBLIC,
    job_status=EmployeeProfile.JobStatus.LOOKING,
):
    u = _make_user("employee")
    u.is_active = is_active
    u.save(update_fields=["is_active"])
    EmployeeProfile.objects.create(
        user=u,
        category=category,
        subcategory=subcategory,
        headline=headline,
        city=city,
        visibility=visibility,
        job_status=job_status,
    )
    return u


def _make_category(name="Engineering", slug=None):
    return Category.objects.create(
        name=name, slug=slug or f"cat-{uuid.uuid4().hex[:6]}"
    )


def _make_subcategory(category, name="Software Developer", slug=None):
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


def _discoverable_employee(
    headline="Software Engineer", city="Pune", price_paise=50000
):
    """Employee with confirmed category + subcategory and a resolvable price."""
    category = _make_category()
    subcategory = _make_subcategory(category)
    _make_price(subcategory=subcategory, price_paise=price_paise)
    return _make_employee(
        category=category,
        subcategory=subcategory,
        headline=headline,
        city=city,
    )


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


def _make_current_cv(employee, version=1, s3_key="private/cvs/key.pdf"):
    return EmployeeCV.objects.create(
        employee=employee,
        version=version,
        s3_key=s3_key,
        original_filename="cv.pdf",
        mime_type="application/pdf",
        size_bytes=1000,
        sha256="a" * 64,
        is_current=True,
        validated_at=timezone.now(),
        extraction_status=EmployeeCV.ExtractionStatus.CONFIRMED,
        kind=EmployeeCV.Kind.GENERATED,
        generation_status=EmployeeCV.GenerationStatus.READY,
    )


# ---------------------------------------------------------------------------
# CandidateListView
# ---------------------------------------------------------------------------


@pytest.mark.django_db
def test_candidate_list_employer_can_list_eligible(api):
    employer = _make_employer()
    client = _make_employer_client(employer)
    emp = _discoverable_employee()

    resp = client.get(CANDIDATES)
    assert resp.status_code == status.HTTP_200_OK, resp.data
    ids = [c["id"] for c in resp.data["results"]]
    assert emp.employee_profile.id in ids, ids


@pytest.mark.django_db
def test_candidate_list_employee_forbidden(api):
    employee = _make_user("employee")
    client = APIClient()
    client.force_authenticate(user=employee)

    resp = client.get(CANDIDATES)
    assert resp.status_code == status.HTTP_403_FORBIDDEN, resp.data


@pytest.mark.django_db
def test_candidate_list_unauthenticated_401(api):
    client = APIClient()
    resp = client.get(CANDIDATES)
    assert resp.status_code == status.HTTP_401_UNAUTHORIZED, resp.data


@pytest.mark.django_db
def test_candidate_list_filters_keyword_category_subcategory_city(api):
    employer = _make_employer()
    client = _make_employer_client(employer)

    category = _make_category()
    subcategory = _make_subcategory(category)
    _make_price(subcategory=subcategory)
    emp = _make_employee(
        category=category,
        subcategory=subcategory,
        headline="Python Developer",
        city="Bangalore",
    )

    resp = client.get(CANDIDATES, {"keyword": "Python"})
    assert resp.status_code == status.HTTP_200_OK, resp.data
    assert any(c["id"] == emp.employee_profile.id for c in resp.data["results"])

    resp = client.get(CANDIDATES, {"category": category.id})
    assert resp.status_code == status.HTTP_200_OK, resp.data
    assert any(c["id"] == emp.employee_profile.id for c in resp.data["results"])

    resp = client.get(CANDIDATES, {"subcategory": subcategory.id})
    assert resp.status_code == status.HTTP_200_OK, resp.data
    assert any(c["id"] == emp.employee_profile.id for c in resp.data["results"])

    resp = client.get(CANDIDATES, {"city": "Bangalore"})
    assert resp.status_code == status.HTTP_200_OK, resp.data
    assert any(c["id"] == emp.employee_profile.id for c in resp.data["results"])


@pytest.mark.django_db
def test_candidate_list_excludes_without_confirmed_category(api):
    employer = _make_employer()
    client = _make_employer_client(employer)
    category = _make_category()
    subcategory = _make_subcategory(category)
    _make_price(subcategory=subcategory)
    # No category/subcategory confirmed on the profile.
    _make_employee(category=None, subcategory=None, headline="No Category", city="Pune")

    resp = client.get(CANDIDATES)
    assert resp.status_code == status.HTTP_200_OK, resp.data
    assert resp.data["results"] == []


@pytest.mark.django_db
def test_candidate_list_excludes_without_resolvable_price(api):
    employer = _make_employer()
    client = _make_employer_client(employer)
    category = _make_category()
    subcategory = _make_subcategory(category)
    # Confirmed category/subcategory but NO price -> not resolvable -> excluded.
    _make_employee(
        category=category, subcategory=subcategory, headline="No Price", city="Pune"
    )

    resp = client.get(CANDIDATES)
    assert resp.status_code == status.HTTP_200_OK, resp.data
    assert resp.data["results"] == []


@pytest.mark.django_db
def test_candidate_list_pagination(api):
    employer = _make_employer()
    client = _make_employer_client(employer)
    for _ in range(3):
        _discoverable_employee()

    resp = client.get(CANDIDATES, {"page_size": 2})
    assert resp.status_code == status.HTTP_200_OK, resp.data
    assert len(resp.data["results"]) == 2
    assert "count" in resp.data
    assert resp.data["count"] == 3
    assert resp.data["next"] is not None


@pytest.mark.django_db
def test_candidate_preview_fields_exclude_contact_cv_salary(api):
    employer = _make_employer()
    client = _make_employer_client(employer)
    emp = _discoverable_employee()
    profile = emp.employee_profile

    resp = client.get(CANDIDATES)
    assert resp.status_code == status.HTTP_200_OK, resp.data
    row = resp.data["results"][0]
    assert row["id"] == profile.id
    assert "price_paise" in row
    # Whitelist fields present (OQ-004/OQ-016 interim):
    assert "anonymous_label" in row, row
    assert "headline" in row, row
    assert "skills" in row, row
    assert "experience_months" in row, row
    assert "city" in row, row
    assert "category" in row, row
    # Privacy-safe: no candidate name, no contact, no CV, no salary.
    forbidden = {
        "email",
        "phone",
        "s3_key",
        "expected_salary_paise",
        "cv",
        "summary",
        "full_name",
        "country",
        "subcategory",
        "visibility",
    }
    assert not (set(row) & forbidden), set(row)


# ---------------------------------------------------------------------------
# CandidatePreviewView
# ---------------------------------------------------------------------------


@pytest.mark.django_db
def test_candidate_preview_returns_resolved_price(api):
    employer = _make_employer()
    client = _make_employer_client(employer)
    emp = _discoverable_employee(price_paise=75000)
    profile = emp.employee_profile

    url = f"/api/v1/discovery/candidates/{profile.id}/preview"
    resp = client.get(url)
    assert resp.status_code == status.HTTP_200_OK, resp.data
    assert resp.data["id"] == profile.id
    assert resp.data["price_paise"] == 75000


@pytest.mark.django_db
def test_candidate_preview_404_nonexistent(api):
    employer = _make_employer()
    client = _make_employer_client(employer)

    url = "/api/v1/discovery/candidates/999999/preview"
    resp = client.get(url)
    assert resp.status_code == status.HTTP_404_NOT_FOUND, resp.data


@pytest.mark.django_db
def test_candidate_preview_404_no_resolvable_price(api):
    employer = _make_employer()
    client = _make_employer_client(employer)
    category = _make_category()
    subcategory = _make_subcategory(category)
    # Confirmed category/subcategory but no price -> not purchasable -> 404.
    emp = _make_employee(
        category=category, subcategory=subcategory, headline="No Price", city="Pune"
    )
    profile = emp.employee_profile

    url = f"/api/v1/discovery/candidates/{profile.id}/preview"
    resp = client.get(url)
    assert resp.status_code == status.HTTP_404_NOT_FOUND, resp.data


# ---------------------------------------------------------------------------
# Cart
# ---------------------------------------------------------------------------


@pytest.mark.django_db
def test_cart_empty_for_new_employer(api):
    employer = _make_employer()
    client = _make_employer_client(employer)

    resp = client.get(CART)
    assert resp.status_code == status.HTTP_200_OK, resp.data
    assert resp.data["id"] is None
    assert resp.data["items"] == []
    assert resp.data["total_paise"] == 0


@pytest.mark.django_db
def test_cart_add_creates_item_with_price_snapshot(api):
    employer = _make_employer()
    client = _make_employer_client(employer)
    emp = _discoverable_employee(price_paise=50000)
    profile = emp.employee_profile

    resp = client.post(CART_ITEMS, {"employee_id": profile.id}, format="json")
    assert resp.status_code == status.HTTP_201_CREATED, resp.data
    assert resp.data["unit_price_paise"] == 50000
    assert resp.data["currency"] == "INR"
    assert resp.data["employee"]["id"] == profile.id
    # price_version snapshot is set from the resolved ProfilePrice version.
    assert resp.data["price_version"] is not None, resp.data

    assert (
        CartItem.objects.filter(cart__employer=employer, employee=profile).count() == 1
    )
    item = CartItem.objects.get(cart__employer=employer, employee=profile)
    assert item.price_version is not None
    assert item.price_version == item.profile_price.version


@pytest.mark.django_db
def test_cart_add_same_employee_idempotent(api):
    employer = _make_employer()
    client = _make_employer_client(employer)
    emp = _discoverable_employee(price_paise=50000)
    profile = emp.employee_profile

    first = client.post(CART_ITEMS, {"employee_id": profile.id}, format="json")
    assert first.status_code == status.HTTP_201_CREATED, first.data
    second = client.post(CART_ITEMS, {"employee_id": profile.id}, format="json")
    assert second.status_code == status.HTTP_200_OK, second.data
    assert second.data["id"] == first.data["id"]
    assert (
        CartItem.objects.filter(cart__employer=employer, employee=profile).count() == 1
    )


@pytest.mark.django_db
def test_cart_add_without_confirmed_category_409(api):
    employer = _make_employer()
    client = _make_employer_client(employer)
    emp = _make_employee(
        category=None, subcategory=None, headline="No Cat", city="Pune"
    )
    profile = emp.employee_profile

    resp = client.post(CART_ITEMS, {"employee_id": profile.id}, format="json")
    assert resp.status_code == status.HTTP_409_CONFLICT, resp.data
    assert resp.data["code"] == "profile_not_purchasable"


@pytest.mark.django_db
def test_cart_add_without_resolvable_price_409(api):
    employer = _make_employer()
    client = _make_employer_client(employer)
    category = _make_category()
    subcategory = _make_subcategory(category)
    emp = _make_employee(
        category=category, subcategory=subcategory, headline="No Price", city="Pune"
    )
    profile = emp.employee_profile

    resp = client.post(CART_ITEMS, {"employee_id": profile.id}, format="json")
    assert resp.status_code == status.HTTP_409_CONFLICT, resp.data
    assert resp.data["code"] == "profile_not_purchasable"


@pytest.mark.django_db
def test_cart_add_already_purchased_409(api):
    employer = _make_employer()
    client = _make_employer_client(employer)
    emp = _discoverable_employee(price_paise=50000)
    profile = emp.employee_profile
    _make_entitlement(employer, profile)

    resp = client.post(CART_ITEMS, {"employee_id": profile.id}, format="json")
    assert resp.status_code == status.HTTP_409_CONFLICT, resp.data
    assert resp.data["code"] == "already_purchased"


@pytest.mark.django_db
def test_cart_remove_item(api):
    employer = _make_employer()
    client = _make_employer_client(employer)
    emp = _discoverable_employee(price_paise=50000)
    profile = emp.employee_profile

    add = client.post(CART_ITEMS, {"employee_id": profile.id}, format="json")
    assert add.status_code == status.HTTP_201_CREATED, add.data
    item_id = add.data["id"]

    resp = client.delete(f"/api/v1/discovery/cart/items/{item_id}")
    assert resp.status_code == status.HTTP_204_NO_CONTENT, resp.data
    assert CartItem.objects.filter(id=item_id).count() == 0


@pytest.mark.django_db
def test_cart_remove_another_employers_item_404(api):
    employer = _make_employer()
    other = _make_employer(company="Other")
    client = _make_employer_client(employer)
    other_client = _make_employer_client(other)
    emp = _discoverable_employee(price_paise=50000)
    profile = emp.employee_profile

    add = other_client.post(CART_ITEMS, {"employee_id": profile.id}, format="json")
    assert add.status_code == status.HTTP_201_CREATED, add.data
    item_id = add.data["id"]

    resp = client.delete(f"/api/v1/discovery/cart/items/{item_id}")
    assert resp.status_code == status.HTTP_404_NOT_FOUND, resp.data


@pytest.mark.django_db
def test_cart_total_sums(api):
    employer = _make_employer()
    client = _make_employer_client(employer)
    emp1 = _discoverable_employee(price_paise=50000)
    emp2 = _discoverable_employee(price_paise=30000)

    client.post(CART_ITEMS, {"employee_id": emp1.employee_profile.id}, format="json")
    client.post(CART_ITEMS, {"employee_id": emp2.employee_profile.id}, format="json")

    resp = client.get(CART)
    assert resp.status_code == status.HTTP_200_OK, resp.data
    assert resp.data["total_paise"] == 80000


# ---------------------------------------------------------------------------
# CV download
# ---------------------------------------------------------------------------


@pytest.mark.django_db
def test_cv_download_without_entitlement_404(api, mock_presigned_download):
    employer = _make_employer()
    client = _make_employer_client(employer)
    emp = _discoverable_employee()
    _make_current_cv(emp.employee_profile)

    url = f"/api/v1/discovery/candidates/{emp.employee_profile.id}/cv/download"
    resp = client.post(url, format="json")
    assert resp.status_code == status.HTTP_404_NOT_FOUND, resp.data
    assert resp.data["code"] == "not_found"


@pytest.mark.django_db
def test_cv_download_no_current_cv_404(api, mock_presigned_download):
    employer = _make_employer()
    client = _make_employer_client(employer)
    emp = _discoverable_employee()
    _make_entitlement(employer, emp.employee_profile)
    # No EmployeeCV at all.

    url = f"/api/v1/discovery/candidates/{emp.employee_profile.id}/cv/download"
    resp = client.post(url, format="json")
    assert resp.status_code == status.HTTP_404_NOT_FOUND, resp.data


@pytest.mark.django_db
def test_cv_download_success_presigned_url_cv_version(api, mock_presigned_download):
    employer = _make_employer()
    client = _make_employer_client(employer)
    emp = _discoverable_employee()
    profile = emp.employee_profile
    cv = _make_current_cv(profile)
    _make_entitlement(employer, profile)

    url = f"/api/v1/discovery/candidates/{profile.id}/cv/download"
    resp = client.post(url, format="json")
    assert resp.status_code == status.HTTP_200_OK, resp.data
    assert resp.data["download_url"] == "https://example.com/presigned-download"
    assert resp.data["cv_version"] == cv.version
    assert resp.data["expires_in"] == 3600


@pytest.mark.django_db
def test_cv_download_recorded_exact_version(api, mock_presigned_download):
    employer = _make_employer()
    client = _make_employer_client(employer)
    emp = _discoverable_employee()
    profile = emp.employee_profile
    cv = _make_current_cv(profile, version=3)
    _make_entitlement(employer, profile)

    url = f"/api/v1/discovery/candidates/{profile.id}/cv/download"
    resp = client.post(url, format="json")
    assert resp.status_code == status.HTTP_200_OK, resp.data
    assert resp.data["cv_version"] == 3

    download = CVDownload.objects.get(employer=employer, employee=profile)
    assert download.cv_version == 3
    assert download.cv_id == cv.id


@pytest.mark.django_db
def test_cv_download_s3_key_not_leaked(api, mock_presigned_download):
    employer = _make_employer()
    client = _make_employer_client(employer)
    emp = _discoverable_employee()
    profile = emp.employee_profile
    _make_current_cv(profile, s3_key="super-secret-s3-key")
    _make_entitlement(employer, profile)

    url = f"/api/v1/discovery/candidates/{profile.id}/cv/download"
    resp = client.post(url, format="json")
    assert resp.status_code == status.HTTP_200_OK, resp.data
    body = resp.data
    assert "s3_key" not in body
    assert "super-secret-s3-key" not in str(body)
    assert body["download_url"] == "https://example.com/presigned-download"


@pytest.mark.django_db
def test_uploaded_source_cv_is_not_delivered_to_entitled_employer(
    api, mock_presigned_download
):
    employer = _make_employer()
    client = _make_employer_client(employer)
    employee = _discoverable_employee().employee_profile
    _make_entitlement(employer, employee)
    source_cv = EmployeeCV.objects.create(
        employee=employee,
        version=1,
        s3_key="private/source-cv.pdf",
        original_filename="source-cv.pdf",
        mime_type="application/pdf",
        size_bytes=100,
        sha256="b" * 64,
        is_current=True,
        validated_at=timezone.now(),
        kind=EmployeeCV.Kind.UPLOADED,
    )

    response = client.post(
        f"/api/v1/discovery/candidates/{employee.id}/cv/download", format="json"
    )

    assert response.status_code == status.HTTP_404_NOT_FOUND, response.data
    assert not CVDownload.objects.filter(cv=source_cv).exists()


# ---------------------------------------------------------------------------
# Model constraints
# ---------------------------------------------------------------------------


@pytest.mark.django_db
def test_purchase_entitlement_unique_constraint(api):
    employer = _make_employer()
    emp = _discoverable_employee()
    profile = emp.employee_profile
    _make_entitlement(employer, profile)

    # Unique constraint on (employer, employee) blocks a duplicate row.
    with pytest.raises(IntegrityError):
        _make_entitlement(employer, profile)


@pytest.fixture
def mock_presigned_download(monkeypatch):
    """Mock presigned download URL generation so no real S3/MinIO is needed."""
    monkeypatch.setattr(
        "apps.discovery.views.generate_presigned_download_url",
        lambda key, expires_in=3600, filename=None: "https://example.com/presigned-download",
    )
    return True


# ---------------------------------------------------------------------------
# P4-T3: Query / index performance regression tests (Task 4.8)
# ---------------------------------------------------------------------------


def _discoverable_employee_with_price(category, subcategory):
    """Employee with confirmed category/subcategory and a resolvable price."""
    return _make_employee(
        category=category,
        subcategory=subcategory,
        headline="Software Engineer",
        city="Pune",
    )


@pytest.mark.django_db
def test_candidate_list_query_count_bounded_independent_of_table_size(api):
    """Regression: the candidate list query count must be bounded by page size
    and must NOT grow with the total number of candidates (no cross-table N+1).

    Both calls request the same page size and return the same number of rows
    (one full page), so any difference in query count would indicate per-row
    work that scales with total table size rather than page size. This is
    backend-independent (SQLite/PostgreSQL alike) and environment-tolerant:
    the absolute count may vary, but equality across table sizes must hold.
    """
    employer = _make_employer()
    client = _make_employer_client(employer)
    category = _make_category()
    subcategory = _make_subcategory(category)
    _make_price(subcategory=subcategory)

    PAGE = 20

    def page1_query_count(total):
        for _ in range(total):
            _discoverable_employee_with_price(category, subcategory)
        with CaptureQueriesContext(connection) as ctx:
            resp = client.get(CANDIDATES, {"page_size": PAGE, "page": 1})
        assert resp.status_code == status.HTTP_200_OK, resp.data
        assert len(resp.data["results"]) == min(PAGE, total), resp.data
        return len(ctx.captured_queries)

    small = page1_query_count(PAGE)  # one full page returned
    large = page1_query_count(200)  # same full page returned
    assert small == large, (
        f"candidate list query count grew with total table size: {small} "
        f"(20 candidates) vs {large} (200 candidates) — possible cross-table N+1"
    )
    assert small <= 2 * PAGE + 5, (
        f"candidate list query count not bounded by page size: {small} "
        f"(page_size={PAGE}) — possible per-row N+1"
    )


@pytest.mark.django_db
def test_discovery_filter_columns_have_indexes():
    """Regression: the columns used for discovery filtering/listing should be
    backed by database indexes so filtered lookups stay bounded as the table
    grows. Reports which columns are missing indexes rather than silently
    accepting table scans."""
    from apps.employees.models import EmployeeProfile

    indexed_field_names = set()
    for index in EmployeeProfile._meta.indexes:
        indexed_field_names.update(index.fields)

    required = {
        "category_id",  # category filter
        "subcategory_id",  # subcategory filter
        "city",  # city filter
        "visibility",  # visibility eligibility predicate (P4-T1)
        "job_status",  # job_status eligibility predicate (P4-T1)
        "user_id",  # user__is_active filter + select_related join
        "created_at",  # ordering (-created_at) pagination,
    }
    missing = sorted(required - indexed_field_names)
    assert not missing, (
        f"EmployeeProfile is missing database indexes on filter columns: {missing}. "
        f"Existing indexes: {[list(i.fields) for i in EmployeeProfile._meta.indexes]}"
    )


# ---------------------------------------------------------------------------
# P4-T4: Direct-ID negative / IDOR tests (Task 4.9)
#
# A private / not_looking / ineligible employee must return 404 when guessed
# by ID on the direct-ID discovery path (CandidatePreviewView). These are
# security-sensitive IDOR negative tests. They currently FAIL because
# CandidatePreviewView does not filter on visibility/job_status — reported
# as a production defect (server/apps/discovery/views.py:111-122).
# ---------------------------------------------------------------------------


def _employee_with_visibility_jobstatus(
    *, visibility, job_status, category=None, subcategory=None
):
    emp = _make_employee(
        category=category,
        subcategory=subcategory,
        headline="Software Engineer",
        city="Pune",
    )
    profile = emp.employee_profile
    profile.visibility = visibility
    profile.job_status = job_status
    profile.save(update_fields=["visibility", "job_status"])
    return emp, profile


@pytest.mark.django_db
def test_candidate_preview_404_private_profile(api):
    """A private profile must not be reachable by direct ID on the preview path."""
    employer = _make_employer()
    client = _make_employer_client(employer)
    category = _make_category()
    subcategory = _make_subcategory(category)
    _make_price(subcategory=subcategory)
    emp, profile = _employee_with_visibility_jobstatus(
        visibility=EmployeeProfile.Visibility.PRIVATE,
        job_status=EmployeeProfile.JobStatus.LOOKING,
        category=category,
        subcategory=subcategory,
    )

    url = f"/api/v1/discovery/candidates/{profile.id}/preview"
    resp = client.get(url)
    assert resp.status_code == status.HTTP_404_NOT_FOUND, resp.data


@pytest.mark.django_db
def test_candidate_preview_404_not_looking_profile(api):
    """A not_looking profile must not be reachable by direct ID on the preview
    path even when visibility is public (isolates the job_status predicate)."""
    employer = _make_employer()
    client = _make_employer_client(employer)
    category = _make_category()
    subcategory = _make_subcategory(category)
    _make_price(subcategory=subcategory)
    emp, profile = _employee_with_visibility_jobstatus(
        visibility=EmployeeProfile.Visibility.PUBLIC,
        job_status=EmployeeProfile.JobStatus.NOT_LOOKING,
        category=category,
        subcategory=subcategory,
    )

    url = f"/api/v1/discovery/candidates/{profile.id}/preview"
    resp = client.get(url)
    assert resp.status_code == status.HTTP_404_NOT_FOUND, resp.data


@pytest.mark.django_db
def test_candidate_preview_404_inactive_user(api):
    """An employee whose user account is inactive must return 404 on preview."""
    employer = _make_employer()
    client = _make_employer_client(employer)
    category = _make_category()
    subcategory = _make_subcategory(category)
    _make_price(subcategory=subcategory)
    emp, profile = _employee_with_visibility_jobstatus(
        visibility=EmployeeProfile.Visibility.PUBLIC,
        job_status=EmployeeProfile.JobStatus.LOOKING,
        category=category,
        subcategory=subcategory,
    )
    emp.is_active = False
    emp.save(update_fields=["is_active"])

    url = f"/api/v1/discovery/candidates/{profile.id}/preview"
    resp = client.get(url)
    assert resp.status_code == status.HTTP_404_NOT_FOUND, resp.data


@pytest.mark.django_db
def test_candidate_preview_404_no_confirmed_category(api):
    """An employee without a confirmed category/subcategory must return 404 on
    preview even if visibility is public."""
    employer = _make_employer()
    client = _make_employer_client(employer)
    emp = _make_employee(
        category=None,
        subcategory=None,
        headline="No Category",
        city="Pune",
        visibility=EmployeeProfile.Visibility.PUBLIC,
    )
    profile = emp.employee_profile

    url = f"/api/v1/discovery/candidates/{profile.id}/preview"
    resp = client.get(url)
    assert resp.status_code == status.HTTP_404_NOT_FOUND, resp.data


@pytest.mark.django_db
def test_candidate_list_excludes_private_and_not_looking(api):
    """Private and not_looking profiles must not leak into the candidate list
    (direct-ID IDOR equivalent at the list surface)."""
    employer = _make_employer()
    client = _make_employer_client(employer)
    category = _make_category()
    subcategory = _make_subcategory(category)
    _make_price(subcategory=subcategory)

    private_emp, private_profile = _employee_with_visibility_jobstatus(
        visibility=EmployeeProfile.Visibility.PRIVATE,
        job_status=EmployeeProfile.JobStatus.LOOKING,
        category=category,
        subcategory=subcategory,
    )
    not_looking_emp, not_looking_profile = _employee_with_visibility_jobstatus(
        visibility=EmployeeProfile.Visibility.PUBLIC,
        job_status=EmployeeProfile.JobStatus.NOT_LOOKING,
        category=category,
        subcategory=subcategory,
    )

    resp = client.get(CANDIDATES)
    assert resp.status_code == status.HTTP_200_OK, resp.data
    ids = [c["id"] for c in resp.data["results"]]
    assert private_profile.id not in ids, ids
    assert not_looking_profile.id not in ids, ids


# ---------------------------------------------------------------------------
# P4-T4 (extended): CV download direct-ID negative / IDOR tests
#
# The CV download path (CVDownloadView) is a direct-ID discovery surface.
# The discovery gate runs before the entitlement gate, so a private /
# not_looking / ineligible employee must return 404 even when they have a
# current CV and an active entitlement -- the entitlement check is never
# reached for a non-discoverable profile.
# ---------------------------------------------------------------------------


@pytest.mark.django_db
def test_cv_download_404_private_profile(api, mock_presigned_download):
    """A private profile must not be reachable by direct ID on cv download."""
    employer = _make_employer()
    client = _make_employer_client(employer)
    category = _make_category()
    subcategory = _make_subcategory(category)
    _make_price(subcategory=subcategory)
    emp, profile = _employee_with_visibility_jobstatus(
        visibility=EmployeeProfile.Visibility.PRIVATE,
        job_status=EmployeeProfile.JobStatus.LOOKING,
        category=category,
        subcategory=subcategory,
    )
    _make_current_cv(profile)
    _make_entitlement(employer, profile)  # active entitlement; discovery gate must win

    url = f"/api/v1/discovery/candidates/{profile.id}/cv/download"
    resp = client.post(url, format="json")
    assert resp.status_code == status.HTTP_404_NOT_FOUND, resp.data


@pytest.mark.django_db
def test_cv_download_404_not_looking_profile(api, mock_presigned_download):
    """A not_looking profile must not be reachable by direct ID on cv download
    even when visibility is public (isolates the job_status predicate)."""
    employer = _make_employer()
    client = _make_employer_client(employer)
    category = _make_category()
    subcategory = _make_subcategory(category)
    _make_price(subcategory=subcategory)
    emp, profile = _employee_with_visibility_jobstatus(
        visibility=EmployeeProfile.Visibility.PUBLIC,
        job_status=EmployeeProfile.JobStatus.NOT_LOOKING,
        category=category,
        subcategory=subcategory,
    )
    _make_current_cv(profile)
    _make_entitlement(employer, profile)

    url = f"/api/v1/discovery/candidates/{profile.id}/cv/download"
    resp = client.post(url, format="json")
    assert resp.status_code == status.HTTP_404_NOT_FOUND, resp.data


@pytest.mark.django_db
def test_cv_download_404_inactive_user(api, mock_presigned_download):
    """An employee whose user account is inactive must return 404 on cv download."""
    employer = _make_employer()
    client = _make_employer_client(employer)
    category = _make_category()
    subcategory = _make_subcategory(category)
    _make_price(subcategory=subcategory)
    emp, profile = _employee_with_visibility_jobstatus(
        visibility=EmployeeProfile.Visibility.PUBLIC,
        job_status=EmployeeProfile.JobStatus.LOOKING,
        category=category,
        subcategory=subcategory,
    )
    emp.is_active = False
    emp.save(update_fields=["is_active"])
    _make_current_cv(profile)
    _make_entitlement(employer, profile)

    url = f"/api/v1/discovery/candidates/{profile.id}/cv/download"
    resp = client.post(url, format="json")
    assert resp.status_code == status.HTTP_404_NOT_FOUND, resp.data


@pytest.mark.django_db
def test_cv_download_404_no_confirmed_category(api, mock_presigned_download):
    """An employee without a confirmed category/subcategory must return 404 on
    cv download even if visibility is public."""
    employer = _make_employer()
    client = _make_employer_client(employer)
    emp = _make_employee(
        category=None,
        subcategory=None,
        headline="No Category",
        city="Pune",
        visibility=EmployeeProfile.Visibility.PUBLIC,
    )
    profile = emp.employee_profile
    _make_current_cv(profile)
    _make_entitlement(employer, profile)

    url = f"/api/v1/discovery/candidates/{profile.id}/cv/download"
    resp = client.post(url, format="json")
    assert resp.status_code == status.HTTP_404_NOT_FOUND, resp.data


@pytest.mark.django_db
def test_cv_download_404_nonexistent(api, mock_presigned_download):
    """A guessed ID with no matching profile returns 404 on cv download."""
    employer = _make_employer()
    client = _make_employer_client(employer)

    url = "/api/v1/discovery/candidates/999999/cv/download"
    resp = client.post(url, format="json")
    assert resp.status_code == status.HTTP_404_NOT_FOUND, resp.data
