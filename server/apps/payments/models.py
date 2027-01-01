from django.conf import settings
from django.db import models

from apps.core.models import TimeStampedModel


class OrderItem(TimeStampedModel):
    """A snapshot line item within an employer's Razorpay order."""

    order = models.ForeignKey(
        "payments.Order",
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

    class Status(models.TextChoices):
        CREATED = "created", "Created"
        AUTHORIZED = "authorized", "Authorized"
        CAPTURED = "captured", "Captured"
        CONFIRMED = "confirmed", "Confirmed"
        FAILED = "failed", "Failed"

    order = models.OneToOneField(
        "payments.Order",
        on_delete=models.PROTECT,
        related_name="payment",
    )
    razorpay_payment_id = models.CharField(
        max_length=100, unique=True, null=True, blank=True
    )
    razorpay_signature = models.CharField(max_length=255, blank=True)
    amount_paise = models.PositiveBigIntegerField()
    currency = models.CharField(max_length=3, default="INR")
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.CREATED,
    )
    verified_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "payments_payment"
        permissions = [
            ("view_payments", "Can view platform payment records"),
        ]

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


class RefundRecord(TimeStampedModel):
    """Record of a refund initiated against a payment (record only, no money movement).

    Refund eligibility policy (OBR-024) remains open; this model only records
    refund intent and outcome.
    """

    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        SUCCEEDED = "succeeded", "Succeeded"
        FAILED = "failed", "Failed"

    payment = models.ForeignKey(
        "payments.Payment",
        on_delete=models.PROTECT,
        related_name="refund_records",
    )
    order = models.ForeignKey(
        "payments.Order",
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="refund_records_order",
    )
    ticket = models.ForeignKey(
        "tickets.Ticket",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="refund_records",
    )
    razorpay_refund_id = models.CharField(max_length=100, unique=True)
    amount_paise = models.PositiveBigIntegerField()
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.PENDING,
    )
    reason = models.TextField(blank=True)
    initiated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="initiated_refunds",
    )

    class Meta:
        db_table = "payments_refundrecord"
        indexes = [
            models.Index(
                fields=["payment"],
                name="pay_refrec_payment_idx",
            ),
            models.Index(
                fields=["order"],
                name="pay_refrec_order_idx",
            ),
            models.Index(
                fields=["ticket"],
                name="pay_refrec_ticket_idx",
            ),
        ]

    def __str__(self):
        return f"RefundRecord {self.razorpay_refund_id} status={self.status}"


class Order(TimeStampedModel):
    """A Razorpay-backed order for an employer's candidate-profile cart.

    One cart (employer + cart contents) maps to exactly one order, enforced
    by the composite unique constraint on (employer, idempotency_key).
    Monetary values are integer paise (INR only).

    Relocated from the employees app to the payments app. The database table
    remains ``employees_order`` so existing rows and FK references are
    unaffected; no data migration is required.
    """

    class Status(models.TextChoices):
        PENDING_PAYMENT = "pending_payment", "Pending Payment"
        PAID = "paid", "Paid"
        FAILED = "failed", "Failed"
        CANCELLED = "cancelled", "Cancelled"
        REFUNDED = "refunded", "Refunded"

    employer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="orders",
        limit_choices_to={"role": "employer"},
    )
    idempotency_key = models.CharField(max_length=255)
    cart_contents_hash = models.CharField(max_length=64)
    total_paise = models.PositiveBigIntegerField()
    currency = models.CharField(max_length=3, default="INR")
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.PENDING_PAYMENT,
    )
    razorpay_order_id = models.CharField(max_length=100, blank=True, null=True)
    razorpay_payment_id = models.CharField(max_length=100, blank=True, null=True)

    class Meta:
        db_table = "employees_order"
        permissions = [
            ("view_orders", "Can view platform order records and items"),
        ]
        indexes = [
            models.Index(
                fields=["employer", "-created_at"],
                name="employees_order_employer_idx",
            ),
        ]
        constraints = [
            models.UniqueConstraint(
                fields=["employer", "idempotency_key"],
                name="uniq_employer_idempotency_key",
            ),
        ]

    def __str__(self):
        return f"Order {self.id} ({self.status}) for employer {self.employer_id}"
