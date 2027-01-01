"""Phase 4 backend tests: checkout, Razorpay verify/webhook, entitlements,
payment/purchase/download history.

Covers OrderCheckoutView, RazorpayVerifyView, RazorpayWebhookView and the
employer history views. Test-and-report only: no production code is modified.
"""

import hashlib
import hmac
import json
import uuid

import pytest
from django.conf import settings
from django.contrib.auth import get_user_model
from django.db import IntegrityError, transaction
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APIClient

from apps.catalog.models import Category, Subcategory
from apps.discovery.models import Cart, CartItem, PurchaseEntitlement
from apps.employees.models import EmployeeProfile
from apps.employers.models import EmployerProfile
from apps.payments.models import Order, OrderItem, Payment, WebhookEvent
from apps.pricing.models import ProfilePrice

User = get_user_model()

PASSWORD = "Phase2TestPass123!"

CHECKOUT = "/api/v1/employees/me/orders/checkout"
VERIFY = "/api/v1/payments/razorpay/verify"
WEBHOOK = "/api/v1/payments/razorpay/webhook"
ORDERS = "/api/v1/payments/orders"
PAYMENTS = "/api/v1/payments/payments"
PURCHASES = "/api/v1/payments/purchases"
DOWNLOADS = "/api/v1/payments/downloads"

MOCK_RAZORPAY_ORDER = {"id": "order_test_123"}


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
    *, category=None, subcategory=None, headline="Software Engineer", city="Pune"
):
    u = _make_user("employee")
    EmployeeProfile.objects.create(
        user=u,
        category=category,
        subcategory=subcategory,
        headline=headline,
        city=city,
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


def _discoverable_employee(price_paise=50000):
    category = _make_category()
    subcategory = _make_subcategory(category)
    _make_price(subcategory=subcategory, price_paise=price_paise)
    return _make_employee(category=category, subcategory=subcategory)


def _make_cart(employer, pairs):
    """Build a Cart with CartItem(s) directly via the ORM.

    ``pairs`` is a list of ``(employee, price_paise)``. Each employee must have
    a confirmed category/subcategory with a resolvable price (created by
    ``_discoverable_employee`` beforehand).
    """
    cart = Cart.objects.create(employer=employer)
    for employee, price_paise in pairs:
        profile = employee.employee_profile
        price = (
            ProfilePrice.objects.filter(
                scope_type="subcategory",
                subcategory=profile.subcategory,
                is_active=True,
            )
            .order_by("-effective_from", "-version")
            .first()
        )
        CartItem.objects.create(
            cart=cart,
            employee=profile,
            profile_price=price,
            unit_price_paise=price.price_paise,
            currency="INR",
        )
    return cart


def _make_order(
    employer, total_paise=50000, razorpay_order_id="order_x", status_="created"
):
    return Order.objects.create(
        employer=employer,
        idempotency_key=f"ord-{uuid.uuid4().hex[:8]}",
        cart_contents_hash="h",
        total_paise=total_paise,
        currency="INR",
        status=status_,
        razorpay_order_id=razorpay_order_id,
    )


def _add_order_item(order, employee, unit_price_paise=50000):
    return OrderItem.objects.create(
        order=order,
        employee=employee,
        category_label="Engineering",
        subcategory_label="Software Developer",
        price_version=1,
        unit_price_paise=unit_price_paise,
        currency="INR",
    )


def _make_entitlement(employer, employee, price_paise=50000):
    order = _make_order(employer, total_paise=price_paise)
    payment = Payment.objects.create(
        order=order,
        razorpay_payment_id=f"pay-{uuid.uuid4().hex[:8]}",
        amount_paise=price_paise,
        currency="INR",
        status="confirmed",
    )
    order_item = _add_order_item(order, employee, unit_price_paise=price_paise)
    return PurchaseEntitlement.objects.create(
        employer=employer,
        employee=employee,
        order_item=order_item,
        order=order,
        payment=payment,
        price_paise=price_paise,
        status="active",
    )


def _checkout_signature(order_id, payment_id, secret=settings.RAZORPAY_KEY_SECRET):
    msg = f"{order_id}|{payment_id}".encode()
    return hmac.new(str(secret).encode(), msg, hashlib.sha256).hexdigest()


def _webhook_body_signature(
    event_type, order_id, payment_id, secret=settings.RAZORPAY_WEBHOOK_SECRET
):
    payload = {
        "id": f"evt-{uuid.uuid4().hex[:8]}",
        "event": event_type,
        "payload": {
            "payment": {"entity": {"id": payment_id, "order_id": order_id}},
            "order": {"entity": {"id": order_id}},
        },
    }
    body = json.dumps(payload).encode()
    sig = hmac.new(str(secret).encode(), body, hashlib.sha256).hexdigest()
    return payload, body, sig


def _post_webhook(client, body, sig):
    return client.post(
        WEBHOOK,
        data=body,
        content_type="application/json",
        HTTP_X_RAZORPAY_SIGNATURE=sig,
    )


# ---------------------------------------------------------------------------
# Checkout
# ---------------------------------------------------------------------------


@pytest.mark.django_db
def test_checkout_creates_order_from_cart(api, monkeypatch):
    monkeypatch.setattr(
        "apps.employees.views._create_razorpay_order",
        lambda amount, key: MOCK_RAZORPAY_ORDER,
    )
    employer = _make_employer()
    client = _make_employer_client(employer)
    employee = _discoverable_employee(price_paise=50000)
    _make_cart(employer, [(employee, 50000)])

    resp = client.post(CHECKOUT, {"idempotency_key": "key-1"}, format="json")
    assert resp.status_code == status.HTTP_201_CREATED, resp.data
    assert resp.data["razorpay_order_id"] == "order_test_123"

    order = Order.objects.get(idempotency_key="key-1")
    assert order.employer_id == employer.id
    assert order.razorpay_order_id == "order_test_123"
    assert order.items.count() == 1


@pytest.mark.django_db
def test_checkout_idempotent_same_key_returns_same_order(api, monkeypatch):
    monkeypatch.setattr(
        "apps.employees.views._create_razorpay_order",
        lambda amount, key: MOCK_RAZORPAY_ORDER,
    )
    employer = _make_employer()
    client = _make_employer_client(employer)
    employee = _discoverable_employee(price_paise=50000)
    _make_cart(employer, [(employee, 50000)])

    first = client.post(CHECKOUT, {"idempotency_key": "key-idem"}, format="json")
    assert first.status_code == status.HTTP_201_CREATED, first.data
    order_id = first.data["id"]

    second = client.post(CHECKOUT, {"idempotency_key": "key-idem"}, format="json")
    assert second.status_code == status.HTTP_200_OK, second.data
    assert second.data["id"] == order_id
    assert Order.objects.filter(idempotency_key="key-idem").count() == 1


@pytest.mark.django_db
def test_checkout_requires_idempotency_key(api, monkeypatch):
    monkeypatch.setattr(
        "apps.employees.views._create_razorpay_order",
        lambda amount, key: MOCK_RAZORPAY_ORDER,
    )
    employer = _make_employer()
    client = _make_employer_client(employer)
    employee = _discoverable_employee(price_paise=50000)
    _make_cart(employer, [(employee, 50000)])

    resp = client.post(CHECKOUT, {}, format="json")
    assert resp.status_code == status.HTTP_400_BAD_REQUEST, resp.data


@pytest.mark.django_db
def test_checkout_valid_succeeds(api, monkeypatch):
    """Price revalidation passes when prices are unchanged (happy path)."""
    monkeypatch.setattr(
        "apps.employees.views._create_razorpay_order",
        lambda amount, key: MOCK_RAZORPAY_ORDER,
    )
    employer = _make_employer()
    client = _make_employer_client(employer)
    employee = _discoverable_employee(price_paise=50000)
    _make_cart(employer, [(employee, 50000)])

    resp = client.post(CHECKOUT, {"idempotency_key": "key-valid"}, format="json")
    assert resp.status_code == status.HTTP_201_CREATED, resp.data


@pytest.mark.django_db
def test_checkout_already_purchased_in_cart_409(api, monkeypatch):
    monkeypatch.setattr(
        "apps.employees.views._create_razorpay_order",
        lambda amount, key: MOCK_RAZORPAY_ORDER,
    )
    employer = _make_employer()
    client = _make_employer_client(employer)
    employee = _discoverable_employee(price_paise=50000)
    profile = employee.employee_profile

    # Add to cart first, then purchase (entitlement) before checkout.
    _make_cart(employer, [(employee, 50000)])
    _make_entitlement(employer, profile)

    resp = client.post(CHECKOUT, {"idempotency_key": "key-purchased"}, format="json")
    assert resp.status_code == status.HTTP_409_CONFLICT, resp.data
    assert resp.data["code"] == "already_purchased"


@pytest.mark.django_db
def test_checkout_total_matches_cart_sum(api, monkeypatch):
    monkeypatch.setattr(
        "apps.employees.views._create_razorpay_order",
        lambda amount, key: MOCK_RAZORPAY_ORDER,
    )
    employer = _make_employer()
    client = _make_employer_client(employer)
    emp1 = _discoverable_employee(price_paise=50000)
    emp2 = _discoverable_employee(price_paise=30000)
    _make_cart(employer, [(emp1, 50000), (emp2, 30000)])

    resp = client.post(CHECKOUT, {"idempotency_key": "key-total"}, format="json")
    assert resp.status_code == status.HTTP_201_CREATED, resp.data
    assert resp.data["total_paise"] == 80000

    order = Order.objects.get(idempotency_key="key-total")
    assert order.total_paise == 80000


@pytest.mark.django_db
def test_checkout_currency_is_inr(api, monkeypatch):
    monkeypatch.setattr(
        "apps.employees.views._create_razorpay_order",
        lambda amount, key: MOCK_RAZORPAY_ORDER,
    )
    employer = _make_employer()
    client = _make_employer_client(employer)
    employee = _discoverable_employee(price_paise=50000)
    _make_cart(employer, [(employee, 50000)])

    resp = client.post(CHECKOUT, {"idempotency_key": "key-curr"}, format="json")
    assert resp.status_code == status.HTTP_201_CREATED, resp.data
    order = Order.objects.get(idempotency_key="key-curr")
    assert order.currency == "INR"


@pytest.mark.django_db
def test_checkout_cart_contents_hash_stored(api, monkeypatch):
    monkeypatch.setattr(
        "apps.employees.views._create_razorpay_order",
        lambda amount, key: MOCK_RAZORPAY_ORDER,
    )
    employer = _make_employer()
    client = _make_employer_client(employer)
    employee = _discoverable_employee(price_paise=50000)
    _make_cart(employer, [(employee, 50000)])

    profile = employee.employee_profile
    resolved_items = [
        {"employee_id": profile.id, "unit_price_paise": 50000, "currency": "INR"}
    ]
    expected_hash = hashlib.sha256(
        json.dumps(resolved_items, sort_keys=True).encode()
    ).hexdigest()

    resp = client.post(CHECKOUT, {"idempotency_key": "key-hash"}, format="json")
    assert resp.status_code == status.HTTP_201_CREATED, resp.data
    order = Order.objects.get(idempotency_key="key-hash")
    assert order.cart_contents_hash == expected_hash


# ---------------------------------------------------------------------------
# Razorpay verify
# ---------------------------------------------------------------------------


@pytest.mark.django_db
def test_verify_valid_signature_confirms_payment_and_entitlement(api, razorpay_mock):
    employer = _make_employer()
    employee = _discoverable_employee(price_paise=50000)
    profile = employee.employee_profile
    order = _make_order(
        employer,
        total_paise=50000,
        razorpay_order_id="order_verify_ok",
    )
    _add_order_item(order, profile, unit_price_paise=50000)

    razorpay_mock(
        "pay_verify_ok",
        order_id="order_verify_ok",
        amount=50000,
        currency="INR",
        status="captured",
    )
    sig = _checkout_signature("order_verify_ok", "pay_verify_ok")
    resp = APIClient().post(
        VERIFY,
        {
            "razorpay_order_id": "order_verify_ok",
            "razorpay_payment_id": "pay_verify_ok",
            "razorpay_signature": sig,
        },
        format="json",
    )
    # Unauthenticated -> 401
    assert resp.status_code == status.HTTP_401_UNAUTHORIZED, resp.data

    client = _make_employer_client(employer)
    resp = client.post(
        VERIFY,
        {
            "razorpay_order_id": "order_verify_ok",
            "razorpay_payment_id": "pay_verify_ok",
            "razorpay_signature": sig,
        },
        format="json",
    )
    assert resp.status_code == status.HTTP_200_OK, resp.data

    order.refresh_from_db()
    assert order.status == Order.Status.PAID
    assert order.razorpay_payment_id == "pay_verify_ok"
    payment = Payment.objects.get(order=order)
    assert payment.status == "confirmed"
    assert payment.razorpay_payment_id == "pay_verify_ok"
    assert PurchaseEntitlement.objects.filter(
        employer=employer,
        employee=profile,
        status="active",
    ).exists()


@pytest.mark.django_db
def test_verify_invalid_signature_400(api):
    employer = _make_employer()
    employee = _discoverable_employee(price_paise=50000)
    profile = employee.employee_profile
    order = _make_order(
        employer,
        total_paise=50000,
        razorpay_order_id="order_verify_bad",
    )
    _add_order_item(order, profile, unit_price_paise=50000)

    client = _make_employer_client(employer)
    resp = client.post(
        VERIFY,
        {
            "razorpay_order_id": "order_verify_bad",
            "razorpay_payment_id": "pay_verify_bad",
            "razorpay_signature": "invalid-signature",
        },
        format="json",
    )
    assert resp.status_code == status.HTTP_400_BAD_REQUEST, resp.data
    assert resp.data["code"] == "invalid_signature"


@pytest.mark.django_db
def test_verify_already_confirmed_idempotent(api, razorpay_mock):
    employer = _make_employer()
    employee = _discoverable_employee(price_paise=50000)
    profile = employee.employee_profile
    order = _make_order(
        employer,
        total_paise=50000,
        razorpay_order_id="order_verify_idem",
    )
    _add_order_item(order, profile, unit_price_paise=50000)

    razorpay_mock(
        "pay_verify_idem",
        order_id="order_verify_idem",
        amount=50000,
        currency="INR",
        status="captured",
    )
    sig = _checkout_signature("order_verify_idem", "pay_verify_idem")
    client = _make_employer_client(employer)
    first = client.post(
        VERIFY,
        {
            "razorpay_order_id": "order_verify_idem",
            "razorpay_payment_id": "pay_verify_idem",
            "razorpay_signature": sig,
        },
        format="json",
    )
    assert first.status_code == status.HTTP_200_OK, first.data
    payment_id = first.data["id"]

    second = client.post(
        VERIFY,
        {
            "razorpay_order_id": "order_verify_idem",
            "razorpay_payment_id": "pay_verify_idem",
            "razorpay_signature": sig,
        },
        format="json",
    )
    assert second.status_code == status.HTTP_200_OK, second.data
    assert second.data["id"] == payment_id
    assert Payment.objects.filter(order=order).count() == 1


@pytest.mark.django_db
def test_verify_invalid_amount_rejected(api):
    employer = _make_employer()
    employee = _discoverable_employee(price_paise=50000)
    profile = employee.employee_profile
    # Zero-amount order must be rejected by confirm_payment.
    order = _make_order(
        employer,
        total_paise=0,
        razorpay_order_id="order_verify_zero",
    )
    _add_order_item(order, profile, unit_price_paise=0)

    sig = _checkout_signature("order_verify_zero", "pay_verify_zero")
    client = _make_employer_client(employer)
    resp = client.post(
        VERIFY,
        {
            "razorpay_order_id": "order_verify_zero",
            "razorpay_payment_id": "pay_verify_zero",
            "razorpay_signature": sig,
        },
        format="json",
    )
    assert resp.status_code == status.HTTP_400_BAD_REQUEST, resp.data
    assert resp.data["code"] == "invalid_amount"
    order.refresh_from_db()
    assert order.status != Order.Status.PAID


# ---------------------------------------------------------------------------
# Webhook
# ---------------------------------------------------------------------------


@pytest.mark.django_db
def test_webhook_valid_signature_recorded_200(api):
    employer = _make_employer()
    order = _make_order(
        employer,
        total_paise=50000,
        razorpay_order_id="order_wh_ok",
    )
    _add_order_item(
        order,
        _discoverable_employee().employee_profile,
        unit_price_paise=50000,
    )
    _, body, sig = _webhook_body_signature(
        "payment.captured", "order_wh_ok", "pay_wh_ok"
    )

    resp = _post_webhook(APIClient(), body, sig)
    assert resp.status_code == status.HTTP_200_OK, resp.data

    assert WebhookEvent.objects.filter(event_id__startswith="evt-").count() >= 1
    order.refresh_from_db()
    assert order.status == Order.Status.PAID


@pytest.mark.django_db
def test_webhook_invalid_signature_400(api):
    _, body, _ = _webhook_body_signature(
        "payment.captured", "order_wh_bad", "pay_wh_bad"
    )
    resp = _post_webhook(APIClient(), body, "invalid-signature")
    assert resp.status_code == status.HTTP_400_BAD_REQUEST, resp.data
    assert resp.data["code"] == "invalid_webhook_signature"


@pytest.mark.django_db
def test_webhook_duplicate_event_idempotent(api):
    employer = _make_employer()
    employee = _discoverable_employee(price_paise=50000)
    profile = employee.employee_profile
    order = _make_order(
        employer,
        total_paise=50000,
        razorpay_order_id="order_wh_dup",
    )
    _add_order_item(order, profile, unit_price_paise=50000)
    _, body, sig = _webhook_body_signature(
        "payment.captured",
        "order_wh_dup",
        "pay_wh_dup",
    )

    resp1 = _post_webhook(APIClient(), body, sig)
    assert resp1.status_code == status.HTTP_200_OK, resp1.data
    resp2 = _post_webhook(APIClient(), body, sig)
    assert resp2.status_code == status.HTTP_200_OK, resp2.data

    order.refresh_from_db()
    assert order.status == Order.Status.PAID
    assert Payment.objects.filter(order=order).count() == 1
    event_id = json.loads(body)["id"]
    assert WebhookEvent.objects.filter(event_id=event_id).count() == 1
    assert (
        PurchaseEntitlement.objects.filter(
            employer=employer,
            employee=profile,
            status="active",
        ).count()
        == 1
    )


@pytest.mark.django_db
def test_webhook_failed_payment_order_failed(api):
    employer = _make_employer()
    order = _make_order(
        employer,
        total_paise=50000,
        razorpay_order_id="order_wh_fail",
    )
    _add_order_item(
        order,
        _discoverable_employee().employee_profile,
        unit_price_paise=50000,
    )
    _, body, sig = _webhook_body_signature(
        "payment.failed", "order_wh_fail", "pay_wh_fail"
    )

    resp = _post_webhook(APIClient(), body, sig)
    assert resp.status_code == status.HTTP_200_OK, resp.data

    order.refresh_from_db()
    assert order.status == Order.Status.FAILED


# ---------------------------------------------------------------------------
# Entitlements
# ---------------------------------------------------------------------------


@pytest.mark.django_db
def test_entitlement_unique_per_employer_employee(api):
    employer = _make_employer()
    employee = _discoverable_employee()
    profile = employee.employee_profile
    _make_entitlement(employer, profile)

    with pytest.raises(IntegrityError):
        _make_entitlement(employer, profile)


@pytest.mark.django_db
def test_entitlement_status_active_after_confirmed_payment(api, razorpay_mock):
    employer = _make_employer()
    employee = _discoverable_employee(price_paise=50000)
    profile = employee.employee_profile
    order = _make_order(
        employer,
        total_paise=50000,
        razorpay_order_id="order_ent_ok",
    )
    _add_order_item(order, profile, unit_price_paise=50000)

    razorpay_mock(
        "pay_ent_ok",
        order_id="order_ent_ok",
        amount=50000,
        currency="INR",
        status="captured",
    )
    sig = _checkout_signature("order_ent_ok", "pay_ent_ok")
    client = _make_employer_client(employer)
    client.post(
        VERIFY,
        {
            "razorpay_order_id": "order_ent_ok",
            "razorpay_payment_id": "pay_ent_ok",
            "razorpay_signature": sig,
        },
        format="json",
    )

    ent = PurchaseEntitlement.objects.get(employer=employer, employee=profile)
    assert ent.status == "active"


@pytest.mark.django_db
def test_cross_employer_cannot_access_entitlement(api):
    owner = _make_employer()
    other = _make_employer(company="Other")
    employee = _discoverable_employee(price_paise=50000)
    profile = employee.employee_profile
    _make_entitlement(owner, profile)

    # Other employer's purchase list must not include owner's entitlement.
    other_client = _make_employer_client(other)
    resp = other_client.get(PURCHASES)
    assert resp.status_code == status.HTTP_200_OK, resp.data
    assert all(p["employee_id"] != profile.id for p in resp.data["results"])

    # Direct cross-employer download authorization must be denied.
    from apps.discovery.services import authorize_download

    with transaction.atomic():
        with pytest.raises(Exception):
            authorize_download(employer=other, employee=profile)


# ---------------------------------------------------------------------------
# History
# ---------------------------------------------------------------------------


@pytest.mark.django_db
def test_history_lists_orders_payments_purchases_downloads(api):
    employer = _make_employer()
    client = _make_employer_client(employer)
    employee = _discoverable_employee(price_paise=50000)
    profile = employee.employee_profile

    order = _make_order(employer, total_paise=50000, razorpay_order_id="order_hist")
    _add_order_item(order, profile, unit_price_paise=50000)
    payment = Payment.objects.create(
        order=order,
        razorpay_payment_id="pay_hist",
        amount_paise=50000,
        currency="INR",
        status="confirmed",
    )
    order.status = Order.Status.PAID
    order.razorpay_payment_id = "pay_hist"
    order.save(update_fields=["status", "razorpay_payment_id"])

    order_item = order.items.first()
    ent = PurchaseEntitlement.objects.create(
        employer=employer,
        employee=profile,
        order_item=order_item,
        order=order,
        payment=payment,
        price_paise=50000,
        status="active",
    )

    from apps.employees.models import EmployeeCV

    cv = EmployeeCV.objects.create(
        employee=profile,
        version=1,
        s3_key="k",
        original_filename="cv.pdf",
        mime_type="application/pdf",
        size_bytes=100,
        sha256="a" * 64,
        is_current=True,
        validated_at=timezone.now(),
    )
    from apps.discovery.models import CVDownload

    CVDownload.objects.create(
        employer=employer,
        employee=profile,
        cv=cv,
        entitlement=ent,
        cv_version=1,
    )

    orders_resp = client.get(ORDERS)
    assert orders_resp.status_code == status.HTTP_200_OK, orders_resp.data
    assert len(orders_resp.data["results"]) == 1

    payments_resp = client.get(PAYMENTS)
    assert payments_resp.status_code == status.HTTP_200_OK, payments_resp.data
    assert len(payments_resp.data["results"]) == 1

    purchases_resp = client.get(PURCHASES)
    assert purchases_resp.status_code == status.HTTP_200_OK, purchases_resp.data
    assert len(purchases_resp.data["results"]) == 1

    downloads_resp = client.get(DOWNLOADS)
    assert downloads_resp.status_code == status.HTTP_200_OK, downloads_resp.data
    assert len(downloads_resp.data["results"]) == 1


@pytest.mark.django_db
def test_history_cross_employer_isolation(api):
    owner = _make_employer()
    other = _make_employer(company="Other")
    employee = _discoverable_employee(price_paise=50000)
    profile = employee.employee_profile

    order = _make_order(owner, total_paise=50000, razorpay_order_id="order_iso")
    _add_order_item(order, profile, unit_price_paise=50000)

    owner_client = _make_employer_client(owner)
    other_client = _make_employer_client(other)

    owner_resp = owner_client.get(ORDERS)
    assert owner_resp.status_code == status.HTTP_200_OK, owner_resp.data
    assert len(owner_resp.data["results"]) == 1

    other_resp = other_client.get(ORDERS)
    assert other_resp.status_code == status.HTTP_200_OK, other_resp.data
    assert len(other_resp.data["results"]) == 0
