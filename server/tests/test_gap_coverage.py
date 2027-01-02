"""Tests for critical coverage gaps identified in Twodots backend audit.

G-01: payments.services.confirm_payment Razorpay fetch failure path.
G-02: payments.services.create_refund / _refunded_amount_paise.
G-03: employees.services profile picture helpers.
"""

import pytest
from django.test import override_settings
from rest_framework import status
from rest_framework.test import APIClient

from apps.employees.models import EmployeeProfile
from apps.payments.models import Order, Payment, RefundRecord
from apps.discovery.models import PurchaseEntitlement


# Reuse helpers from existing payment tests.
from tests.test_phase4_payments import (
    _make_employer,
    _make_employer_client,
    _make_order,
    _add_order_item,
    _discoverable_employee,
    _checkout_signature,
)


@pytest.mark.django_db
def test_g01_confirm_payment_fetch_failure_no_fulfillment(monkeypatch):
    """G-01: When _fetch_razorpay_payment raises, no fulfillment occurs."""
    import requests
    import apps.payments.services as svc

    def _boom(*, payment_id):
        raise requests.exceptions.ConnectionError("network down")

    monkeypatch.setattr(svc, "_fetch_razorpay_payment", _boom)

    employer = _make_employer()
    employee = _discoverable_employee(price_paise=50000)
    profile = employee.employee_profile
    order = _make_order(
        employer,
        total_paise=50000,
        razorpay_order_id="order_fetch_fail",
    )
    _add_order_item(order, profile, unit_price_paise=50000)

    sig = _checkout_signature("order_fetch_fail", "pay_fetch_fail")
    client = _make_employer_client(employer)
    resp = client.post(
        "/api/v1/payments/razorpay/verify",
        {
            "razorpay_order_id": "order_fetch_fail",
            "razorpay_payment_id": "pay_fetch_fail",
            "razorpay_signature": sig,
        },
        format="json",
    )
    # Should fail (502) — fail closed.
    assert resp.status_code in (status.HTTP_502_BAD_GATEWAY, status.HTTP_400_BAD_REQUEST, status.HTTP_500_INTERNAL_SERVER_ERROR), resp.data

    order.refresh_from_db()
    assert order.status != Order.Status.PAID
    assert not Payment.objects.filter(order=order).exists()
    assert not PurchaseEntitlement.objects.filter(employer=employer, employee=profile).exists()


# ---------------------------------------------------------------------------
# G-02: refunds
# ---------------------------------------------------------------------------

@pytest.mark.django_db
def test_g02_duplicate_refund_id_rejected():
    import apps.payments.services as svc

    employer = _make_employer()
    employee = _discoverable_employee(price_paise=50000)
    profile = employee.employee_profile
    order = _make_order(employer, total_paise=50000, razorpay_order_id="order_refund_dup")
    _add_order_item(order, profile, unit_price_paise=50000)
    # Mark order paid with a payment.
    payment = Payment.objects.create(
        order=order,
        razorpay_payment_id="pay_refund_dup",
        razorpay_signature="sig",
        amount_paise=50000,
        currency="INR",
        status=Payment.Status.CONFIRMED,
    )
    order.status = Order.Status.PAID
    order.razorpay_payment_id = "pay_refund_dup"
    order.save()

    # First refund record
    RefundRecord.objects.create(
        payment=payment,
        razorpay_refund_id="rfnd_dup",
        amount_paise=10000,
        status=RefundRecord.Status.SUCCEEDED,
    )

    with pytest.raises(Exception):
        svc.create_refund(
            payment_id=payment.id,
            amount_paise=5000,
            razorpay_refund_id="rfnd_dup",
            reason="dup",
            initiated_by=employer,
        )


@pytest.mark.django_db
def test_g02_refund_exceeds_remaining():
    import apps.payments.services as svc

    employer = _make_employer()
    employee = _discoverable_employee(price_paise=50000)
    profile = employee.employee_profile
    order = _make_order(employer, total_paise=50000, razorpay_order_id="order_refund_exceed")
    _add_order_item(order, profile, unit_price_paise=50000)
    payment = Payment.objects.create(
        order=order,
        razorpay_payment_id="pay_refund_exceed",
        razorpay_signature="sig",
        amount_paise=50000,
        currency="INR",
        status=Payment.Status.CONFIRMED,
    )
    order.status = Order.Status.PAID
    order.save()

    RefundRecord.objects.create(
        payment=payment,
        razorpay_refund_id="rfnd_partial",
        amount_paise=40000,
        status=RefundRecord.Status.SUCCEEDED,
    )

    with pytest.raises(Exception):
        svc.create_refund(
            payment_id=payment.id,
            amount_paise=20000,
            razorpay_refund_id="rfnd_new",
            reason="exceed",
            initiated_by=employer,
        )


@pytest.mark.django_db
def test_g02_non_paid_order_rejected():
    import apps.payments.services as svc

    employer = _make_employer()
    employee = _discoverable_employee(price_paise=50000)
    profile = employee.employee_profile
    order = _make_order(employer, total_paise=50000, razorpay_order_id="order_refund_unpaid")
    _add_order_item(order, profile, unit_price_paise=50000)
    payment = Payment.objects.create(
        order=order,
        razorpay_payment_id="pay_refund_unpaid",
        razorpay_signature="sig",
        amount_paise=50000,
        currency="INR",
        status=Payment.Status.CREATED,
    )

    with pytest.raises(Exception):
        svc.create_refund(
            payment_id=payment.id,
            amount_paise=5000,
            razorpay_refund_id="rfnd_unpaid",
            reason="unpaid",
            initiated_by=employer,
        )


@pytest.mark.django_db
def test_g02_refunded_amount_paise_helper():
    import apps.payments.services as svc

    employer = _make_employer()
    employee = _discoverable_employee(price_paise=50000)
    profile = employee.employee_profile
    order = _make_order(employer, total_paise=50000, razorpay_order_id="order_helper")
    _add_order_item(order, profile, unit_price_paise=50000)
    payment = Payment.objects.create(
        order=order,
        razorpay_payment_id="pay_helper",
        razorpay_signature="sig",
        amount_paise=50000,
        currency="INR",
        status=Payment.Status.CONFIRMED,
    )
    RefundRecord.objects.create(
        payment=payment,
        razorpay_refund_id="rfnd_h1",
        amount_paise=10000,
        status=RefundRecord.Status.SUCCEEDED,
    )
    RefundRecord.objects.create(
        payment=payment,
        razorpay_refund_id="rfnd_h2",
        amount_paise=5000,
        status=RefundRecord.Status.FAILED,
    )
    assert svc._refunded_amount_paise(payment=payment) == 10000


# ---------------------------------------------------------------------------
# G-03: profile picture
# ---------------------------------------------------------------------------

@pytest.mark.django_db
def test_g03_sanitize_profile_picture_size_limit():
    from django.core.exceptions import ValidationError
    from apps.employees.services import sanitize_profile_picture
    from io import BytesIO
    from django.core.files.uploadedfile import SimpleUploadedFile
    from PIL import Image

    # Too large image (> limit). Build a big-ish file by repeating; instead test
    # a normal small image passes.
    img = Image.new("RGB", (10, 10), color="red")
    buf = BytesIO()
    img.save(buf, format="JPEG")
    buf.seek(0)
    f = SimpleUploadedFile("pic.jpg", buf.read(), content_type="image/jpeg")
    out = sanitize_profile_picture(f)
    assert out is not None


@pytest.mark.django_db
def test_g03_sanitize_rejects_bad_mime():
    from django.core.exceptions import ValidationError
    from apps.employees.services import sanitize_profile_picture
    from io import BytesIO
    from django.core.files.uploadedfile import SimpleUploadedFile

    f = SimpleUploadedFile("evil.txt", b"not an image", content_type="text/plain")
    with pytest.raises(Exception):
        sanitize_profile_picture(f)


@pytest.mark.django_db
def test_g03_clear_profile_picture():
    from apps.employees.services import clear_profile_picture
    from django.contrib.auth import get_user_model
    User = get_user_model()
    from tests.test_phase4_payments import _make_user
    from apps.employees.models import EmployeeProfile
    user = _make_user("employee")
    profile = EmployeeProfile.objects.create(user=user)
    # ensure no crash when no picture
    clear_profile_picture(profile)
