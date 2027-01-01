"""Phase 4 tests: Razorpay webhook out-of-order handling beyond authorized→failed.

Covers F22c:

* A late ``payment.failed`` event after ``payment.captured`` must NOT regress a
  PAID order (order stays PAID, no duplicate payment/entitlement).
* Replay with a different ``event_id`` but the same payment must be idempotent
  (no duplicate fulfillment/payment).

Both paths go through the webhook endpoint (``POST /payments/razorpay/webhook``).
The real Razorpay API is never called; webhook handling trusts the verified
webhook event type.
"""

import pytest
from rest_framework import status
from rest_framework.test import APIClient

from apps.discovery.models import PurchaseEntitlement
from apps.payments.models import Order, Payment, WebhookEvent
from tests.test_phase4_payments import (
    _add_order_item,
    _discoverable_employee,
    _make_employer,
    _make_order,
    _post_webhook,
    _webhook_body_signature,
)


def _make_order_and_item(employer, razorpay_order_id, total_paise=50000):
    employee = _discoverable_employee(price_paise=total_paise)
    profile = employee.employee_profile
    order = _make_order(
        employer,
        total_paise=total_paise,
        razorpay_order_id=razorpay_order_id,
    )
    _add_order_item(order, profile, unit_price_paise=total_paise)
    return employer, employee, profile, order


@pytest.mark.django_db
def test_webhook_captured_then_failed_late_does_not_regress_paid_order():
    """captured → failed (late, different event_id, same payment): order stays PAID."""
    employer, employee, profile, order = _make_order_and_item(
        employer=_make_employer(), razorpay_order_id="order_cap_then_fail"
    )

    # 1. payment.captured → order becomes PAID, payment + entitlement created.
    _, body_cap, sig_cap = _webhook_body_signature(
        "payment.captured", "order_cap_then_fail", "pay_cap_then_fail"
    )
    resp1 = _post_webhook(APIClient(), body_cap, sig_cap)
    assert resp1.status_code == status.HTTP_200_OK, resp1.data

    order.refresh_from_db()
    assert order.status == Order.Status.PAID
    assert Payment.objects.filter(order=order).count() == 1
    assert (
        PurchaseEntitlement.objects.filter(
            employer=employer,
            employee=profile,
            status="active",
        ).count()
        == 1
    )

    # 2. Late payment.failed for the same order/payment, different event_id.
    _, body_fail, sig_fail = _webhook_body_signature(
        "payment.failed", "order_cap_then_fail", "pay_cap_then_fail"
    )
    resp2 = _post_webhook(APIClient(), body_fail, sig_fail)
    assert resp2.status_code == status.HTTP_200_OK, resp2.data

    # The PAID order must not regress; no duplicate payment or entitlement.
    order.refresh_from_db()
    assert order.status == Order.Status.PAID, f"Expected PAID, got {order.status}"
    assert Payment.objects.filter(order=order).count() == 1
    assert (
        PurchaseEntitlement.objects.filter(
            employer=employer,
            employee=profile,
            status="active",
        ).count()
        == 1
    )


@pytest.mark.django_db
def test_webhook_replay_different_event_id_same_payment_is_idempotent():
    """Replay with different event_id but same payment → no duplicate
    fulfillment/payment (order stays PAID, single Payment, single entitlement)."""
    employer, employee, profile, order = _make_order_and_item(
        employer=_make_employer(), razorpay_order_id="order_replay_different_event"
    )

    # 1. First capture with event_id A.
    _, body_a, sig_a = _webhook_body_signature(
        "payment.captured", "order_replay_different_event", "pay_replay_diff_evt"
    )
    resp1 = _post_webhook(APIClient(), body_a, sig_a)
    assert resp1.status_code == status.HTTP_200_OK, resp1.data

    # 2. Replay with a different event_id (B) but the same payment_id.
    _, body_b, sig_b = _webhook_body_signature(
        "payment.captured", "order_replay_different_event", "pay_replay_diff_evt"
    )
    resp2 = _post_webhook(APIClient(), body_b, sig_b)
    assert resp2.status_code == status.HTTP_200_OK, resp2.data

    order.refresh_from_db()
    assert order.status == Order.Status.PAID
    # No duplicate payment or entitlement despite the second (new event_id) event.
    assert Payment.objects.filter(order=order).count() == 1
    assert (
        PurchaseEntitlement.objects.filter(
            employer=employer,
            employee=profile,
            status="active",
        ).count()
        == 1
    )
    # Both webhook events recorded (different event_ids) but each processed once.
    assert WebhookEvent.objects.count() == 2
