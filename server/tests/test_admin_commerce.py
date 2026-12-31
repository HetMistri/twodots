import pytest
from django.contrib.auth import get_user_model
from django.utils import timezone
from rest_framework.test import APIClient

from apps.discovery.models import CVDownload, PurchaseEntitlement
from apps.employees.models import EmployeeCV, EmployeeProfile
from apps.employers.models import EmployerProfile
from apps.payments.models import Order, OrderItem, Payment

User = get_user_model()


def _client(user):
    client = APIClient()
    client.force_authenticate(user=user)
    return client


def _commerce_records(*, suffix, amount=150000):
    employer = User.objects.create_user(
        email=f"commerce-employer-{suffix}@example.test",
        password="StrongPass123!",
        full_name=f"Employer {suffix}",
        role=User.Role.EMPLOYER,
    )
    EmployerProfile.objects.create(
        user=employer,
        company_name=f"Company {suffix}",
    )
    candidate_user = User.objects.create_user(
        email=f"commerce-candidate-{suffix}@example.test",
        password="StrongPass123!",
        full_name=f"Private Candidate Name {suffix}",
        role=User.Role.EMPLOYEE,
    )
    employee = EmployeeProfile.objects.create(
        user=candidate_user,
        headline="Private candidate headline",
    )
    order = Order.objects.create(
        employer=employer,
        idempotency_key=f"commerce-{suffix}",
        cart_contents_hash=f"{suffix:0>64}"[-64:],
        total_paise=amount,
        currency="INR",
        status=Order.Status.PAID,
        razorpay_order_id=f"order_{suffix}",
        razorpay_payment_id=f"pay_{suffix}",
    )
    payment = Payment.objects.create(
        order=order,
        razorpay_payment_id=f"pay_{suffix}",
        razorpay_signature="must-never-be-exposed",
        amount_paise=amount,
        currency="INR",
        status=Payment.Status.CONFIRMED,
    )
    item = OrderItem.objects.create(
        order=order,
        employee=employee,
        category_label="Engineering",
        subcategory_label="Frontend",
        price_version=3,
        unit_price_paise=amount,
        currency="INR",
    )
    entitlement = PurchaseEntitlement.objects.create(
        employer=employer,
        employee=employee,
        order_item=item,
        order=order,
        payment=payment,
        price_paise=amount,
        status="active",
    )
    cv = EmployeeCV.objects.create(
        employee=employee,
        version=4,
        s3_key=f"private/generated/{suffix}.pdf",
        original_filename="profile.pdf",
        mime_type="application/pdf",
        size_bytes=1024,
        sha256="a" * 64,
        is_current=True,
        validated_at=timezone.now(),
        extraction_status=EmployeeCV.ExtractionStatus.CONFIRMED,
        kind=EmployeeCV.Kind.GENERATED,
        generation_status=EmployeeCV.GenerationStatus.READY,
    )
    download = CVDownload.objects.create(
        employer=employer,
        employee=employee,
        cv=cv,
        entitlement=entitlement,
        cv_version=cv.version,
    )
    return employer, employee, order, payment, entitlement, download


@pytest.mark.django_db
@pytest.mark.parametrize(
    ("permission", "path"),
    [
        ("view_orders", "/api/v1/admin/orders"),
        ("view_payments", "/api/v1/admin/payments"),
        ("view_purchases", "/api/v1/admin/purchases"),
        ("view_downloads", "/api/v1/admin/downloads"),
    ],
)
def test_admin_commerce_endpoints_require_their_named_permission(
    subadmin_factory, permission, path
):
    _commerce_records(suffix="denied")
    user = subadmin_factory("commerce-no-permission@example.test", [])
    response = _client(user).get(path)
    assert response.status_code == 403


@pytest.mark.django_db
def test_non_admin_roles_cannot_read_commerce_even_with_a_permission(db):
    from django.contrib.auth.models import Group, Permission

    for role in (User.Role.EMPLOYEE, User.Role.EMPLOYER):
        user = User.objects.create_user(
            email=f"commerce-non-admin-{role}@example.test",
            password="StrongPass123!",
            full_name="Non-admin user",
            role=role,
        )
        group = Group.objects.create(name=f"Commerce views for {role}")
        group.permissions.add(Permission.objects.get(codename="view_orders"))
        user.groups.add(group)
        response = _client(user).get("/api/v1/admin/orders")
        assert response.status_code == 403


@pytest.mark.django_db
def test_admin_commerce_lists_are_platform_wide_and_permission_scoped(subadmin_factory):
    _commerce_records(suffix="one")
    _commerce_records(suffix="two")
    user = subadmin_factory(
        "commerce-order-viewer@example.test",
        [("payments", "view_orders")],
    )

    response = _client(user).get("/api/v1/admin/orders")

    assert response.status_code == 200, response.data
    assert response.data["count"] == 2
    assert {row["employer_company"] for row in response.data["results"]} == {
        "Company one",
        "Company two",
    }
    assert response.data["results"][0]["item_count"] == 1
    assert response.data["results"][0]["items"][0]["category_label"] == "Engineering"


@pytest.mark.django_db
def test_admin_commerce_lists_are_searchable_and_paginated(subadmin_factory):
    _commerce_records(suffix="alpha")
    _commerce_records(suffix="beta")
    user = subadmin_factory(
        "commerce-payment-viewer@example.test",
        [("payments", "view_payments")],
    )

    response = _client(user).get(
        "/api/v1/admin/payments?search=Company%20alpha&page_size=1"
    )

    assert response.status_code == 200, response.data
    assert response.data["count"] == 1
    assert response.data["results"][0]["employer_company"] == "Company alpha"
    assert "razorpay_signature" not in response.data["results"][0]


@pytest.mark.django_db
def test_admin_purchase_and_download_lists_hide_cv_and_candidate_private_data(
    subadmin_factory,
):
    _commerce_records(suffix="privacy")
    purchase_viewer = subadmin_factory(
        "commerce-purchase-viewer@example.test",
        [("discovery", "view_purchases")],
    )
    download_viewer = subadmin_factory(
        "commerce-download-viewer@example.test",
        [("discovery", "view_downloads")],
    )

    purchases = _client(purchase_viewer).get("/api/v1/admin/purchases")
    downloads = _client(download_viewer).get("/api/v1/admin/downloads")

    assert purchases.status_code == 200, purchases.data
    assert purchases.data["results"][0]["download_count"] == 1
    assert purchases.data["results"][0]["latest_downloaded_cv_version"] == 4
    assert downloads.status_code == 200, downloads.data
    assert downloads.data["results"][0]["cv_version"] == 4
    combined = str(purchases.data) + str(downloads.data)
    assert "Private Candidate Name" not in combined
    assert "commerce-candidate-privacy@example.test" not in combined
    assert "private/generated" not in combined
    assert "cv_id" not in combined
