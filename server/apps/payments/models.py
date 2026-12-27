from django.conf import settings
from django.db import models

from apps.core.models import TimeStampedModel


class OrderItem(TimeStampedModel):
    """A snapshot line item within an employer's Razorpay order."""

    order = models.ForeignKey(
        "employees.Order",
        on_delete=models.PROTECT,
        related_name="items",
    )
    employee = models.ForeignKey(
        "employees.EmployeeProfile",
        on_delete=models.PROTECT,
    )
    profile_price = models.ForeignKey(
        "pricing.ProfilePrice",
        on_delete=models.PROTECT,
        null=True,
    )
    category_label = models.CharField(max_length=150)
    subcategory_label = models.CharField(max_length=150, blank=True)
    price_version = models.PositiveIntegerField()
    unit_price_paise = models.PositiveBigIntegerField()
    currency = models.CharField(max_length=3, default="INR")

    class Meta:
        db_table = "payments_orderitem"

    def __str__(self):
        return f"OrderItem order={self.order_id} employee={self.employee_id}"


class Payment(TimeStampedModel):
    """Razorpay payment record for an order."""

    order = models.OneToOneField(
        "employees.Order",
        on_delete=models.PROTECT,
        related_name="payment",
    )
    razorpay_payment_id = models.CharField(max_length=100, unique=True, null=True, blank=True)
    razorpay_signature = models.CharField(max_length=255, blank=True)
    amount_paise = models.PositiveBigIntegerField()
    currency = models.CharField(max_length=3, default="INR")
    status = models.CharField(max_length=20, default="created")
    verified_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "payments_payment"

    def __str__(self):
        return f"Payment order={self.order_id} status={self.status}"


class WebhookEvent(TimeStampedModel):
    """Idempotency record for processed Razorpay webhook events."""

    event_id = models.CharField(max_length=255, unique=True)
    event_type = models.CharField(max_length=100)
    payload_hash = models.CharField(max_length=64)
    signature_verified_at = models.DateTimeField(null=True, blank=True)
    processing_status = models.CharField(max_length=20, default="processed")
    error_code = models.CharField(max_length=50, blank=True)

    class Meta:
        db_table = "payments_webhookevent"

    def __str__(self):
        return f"WebhookEvent {self.event_id} ({self.event_type})"
