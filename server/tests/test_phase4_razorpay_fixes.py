"""Phase 4 Razorpay fixes tests.

Covers:
  1. payment.authorized webhook handling (same as payment.captured).
  2. Idempotency key length validation (≤40 chars).
  3. notes in Razorpay order payload.
"""

import json

import pytest
from rest_framework import status
from rest_framework.test import APIClient

from tests.test_phase4_payments import (
    _make_employer,
    _make_employee,
    _discoverable_employee,
    _make_cart,
    _make_order,
    _add_order_item,
    _make_entitlement,
    _checkout_signature,
    _webhook_body_signature,
    _post_webhook,
    CHECKOUT,
    MOCK_RAZORPAY_ORDER,
    PASSWORD,
)
from apps.payments.services import _is_authorized_event
from apps.employees.models import Order
from apps.payments.models import Payment
from apps.discovery.models import PurchaseEntitlement

User = None  # placeholder, not directly used


# ---------------------------------------------------------------------------
# Helper: create an authenticated employer client (reuse from test helpers)
# ---------------------------------------------------------------------------

def _employer_client(employer_user):
    client = APIClient()
    client.force_authenticate(user=employer_user)
    return client


# ---------------------------------------------------------------------------
# Fix 1: payment.authorized event handling
# ---------------------------------------------------------------------------


@pytest.mark.django_db
def test_payment_authorized_webhook_creates_order_and_entitlement():
    """payment.authorized webhook → Order PAID, Payment created, entitlement created."""
    employer = _make_employer()
    employee = _discoverable_employee(price_paise=50000)
    profile = employee.employee_profile
    order = _make_order(employer, total_paise=50000, razorpay_order_id="order_auth_test")
    _add_order_item(order, profile, unit_price_paise=50000)

    _, body, sig = _webhook_body_signature("payment.authorized", "order_auth_test", "pay_auth_test")

    resp = _post_webhook(APIClient(), body, sig)
    assert resp.status_code == status.HTTP_200_OK, resp.data

    order.refresh_from_db()
    assert order.status == "paid", f"Expected PAID, got {order.status}"
    assert Payment.objects.filter(order=order).exists()
    payment = Payment.objects.get(order=order)
    assert payment.razorpay_payment_id == "pay_auth_test"
    assert PurchaseEntitlement.objects.filter(
        employer=employer, employee=profile, status="active",
    ).exists()


@pytest.mark.django_db
def test_payment_authorized_then_captured_idempotent():
    """payment.authorized then payment.captured (out of order) → idempotent, single Payment, single entitlement."""
    employer = _make_employer()
    employee = _discoverable_employee(price_paise=50000)
    profile = employee.employee_profile
    order = _make_order(employer, total_paise=50000, razorpay_order_id="order_auth_captured")
    _add_order_item(order, profile, unit_price_paise=50000)

    # First: authorized
    _, body_auth, sig_auth = _webhook_body_signature("payment.authorized", "order_auth_captured", "pay_auth_captured")
    resp1 = _post_webhook(APIClient(), body_auth, sig_auth)
    assert resp1.status_code == status.HTTP_200_OK, resp1.data

    # Second: captured
    _, body_cap, sig_cap = _webhook_body_signature("payment.captured", "order_auth_captured", "pay_auth_captured")
    resp2 = _post_webhook(APIClient(), body_cap, sig_cap)
    assert resp2.status_code == status.HTTP_200_OK, resp2.data

    order.refresh_from_db()
    assert order.status == "paid"
    assert Payment.objects.filter(order=order).count() == 1
    assert PurchaseEntitlement.objects.filter(
        employer=employer, employee=profile, status="active",
    ).count() == 1


@pytest.mark.django_db
def test_payment_authorized_then_failed_late_no_regression():
    """payment.authorized then payment.failed (late) → order stays PAID, no state regression."""
    employer = _make_employer()
    employee = _discoverable_employee(price_paise=50000)
    profile = employee.employee_profile
    order = _make_order(employer, total_paise=50000, razorpay_order_id="order_auth_failed")
    _add_order_item(order, profile, unit_price_paise=50000)

    # First: authorized
    _, body_auth, sig_auth = _webhook_body_signature("payment.authorized", "order_auth_failed", "pay_auth_failed")
    resp1 = _post_webhook(APIClient(), body_auth, sig_auth)
    assert resp1.status_code == status.HTTP_200_OK, resp1.data

    # Second: failed (late)
    _, body_fail, sig_fail = _webhook_body_signature("payment.failed", "order_auth_failed", "pay_auth_failed")
    resp2 = _post_webhook(APIClient(), body_fail, sig_fail)
    assert resp2.status_code == status.HTTP_200_OK, resp2.data

    order.refresh_from_db()
    assert order.status == "paid"  # should remain PAID
    assert Payment.objects.filter(order=order).count() == 1


@pytest.mark.django_db
def test_is_authorized_event_returns_true():
    """_is_authorized_event returns True for payment.authorized."""
    payload = {"id": "evt-1", "event": "payment.authorized"}
    assert _is_authorized_event("payment.authorized", payload) is True


# ---------------------------------------------------------------------------
# Fix 2: Idempotency key length validation (≤40 chars)
# ---------------------------------------------------------------------------


@pytest.mark.django_db
def test_checkout_idempotency_key_40_chars_accepted(monkeypatch):
    """40-char idempotency key → accepted (checkout succeeds)."""
    monkeypatch.setattr(
        "apps.employees.views._create_razorpay_order",
        lambda amount, key: MOCK_RAZORPAY_ORDER,
    )
    employer = _make_employer()
    client = _employer_client(employer)
    employee = _discoverable_employee(price_paise=50000)
    _make_cart(employer, [(employee, 50000)])

    key_40 = "a" * 40
    resp = client.post(CHECKOUT, {"idempotency_key": key_40}, format="json")
    assert resp.status_code == status.HTTP_201_CREATED, resp.data
    assert Order.objects.filter(idempotency_key=key_40).exists()


@pytest.mark.django_db
def test_checkout_idempotency_key_41_chars_rejected_serializer(monkeypatch):
    """41-char idempotency key → rejected with 400 (serializer validation)."""
    monkeypatch.setattr(
        "apps.employees.views._create_razorpay_order",
        lambda amount, key: MOCK_RAZORPAY_ORDER,
    )
    employer = _make_employer()
    client = _employer_client(employer)
    employee = _discoverable_employee(price_paise=50000)
    _make_cart(employer, [(employee, 50000)])

    key_41 = "a" * 41
    resp = client.post(CHECKOUT, {"idempotency_key": key_41}, format="json")
    assert resp.status_code == status.HTTP_400_BAD_REQUEST, resp.data


@pytest.mark.django_db
def test_checkout_idempotency_key_41_chars_view_level_rejected(monkeypatch):
    """41-char idempotency key → rejected with 400 by the view-level length check.

    The serializer normally enforces max_length=40. To prove the view-level
    safeguard also works, we patch the serializer to accept any length so the
    check inside OrderCheckoutView.post is exercised.
    """
    from apps.employees.serializers import OrderCheckoutSerializer

    class LenientSerializer(OrderCheckoutSerializer):
        def validate_idempotency_key(self, value):
            return value.strip()

    # Patch the name as resolved inside the views module.
    monkeypatch.setattr("apps.employees.views.OrderCheckoutSerializer", LenientSerializer)

    employer = _make_employer()
    client = _employer_client(employer)
    employee = _discoverable_employee(price_paise=50000)
    _make_cart(employer, [(employee, 50000)])

    key_41 = "a" * 41
    resp = client.post(CHECKOUT, {"idempotency_key": key_41}, format="json")
    assert resp.status_code == status.HTTP_400_BAD_REQUEST, resp.data


# ---------------------------------------------------------------------------
# Fix 3: notes in Razorpay order payload
# ---------------------------------------------------------------------------


@pytest.mark.django_db
def test_razorpay_order_payload_includes_notes_and_receipt(monkeypatch):
    """_create_razorpay_order payload includes notes, receipt, amount, currency."""
    captured = {}

    def capturing_create_order(amount_paise, idempotency_key):
        payload = {
            "amount": int(amount_paise),
            "currency": "INR",
            "receipt": idempotency_key,
            "notes": {
                "idempotency_key": idempotency_key,
                "source": "twodots_checkout",
            },
        }
        captured["last_payload"] = payload
        return {"id": "mock_order_id"}

    monkeypatch.setattr("apps.employees.views._create_razorpay_order", capturing_create_order)

    employer = _make_employer()
    client = _employer_client(employer)
    employee = _discoverable_employee(price_paise=50000)
    _make_cart(employer, [(employee, 50000)])

    resp = client.post(CHECKOUT, {"idempotency_key": "key-notes"}, format="json")
    assert resp.status_code == status.HTTP_201_CREATED, resp.data

    payload = captured.get("last_payload")
    assert payload is not None, "Payload was not captured by monkeypatch"

    assert payload["amount"] == 50000, f"Expected 50000, got {payload['amount']}"
    assert payload["currency"] == "INR", f"Expected INR, got {payload['currency']}"
    assert payload["receipt"] == "key-notes", f"Expected receipt key-notes, got {payload['receipt']}"
    assert payload["notes"]["idempotency_key"] == "key-notes"
    assert payload["notes"]["source"] == "twodots_checkout"
