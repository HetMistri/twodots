"""Serializers for payments, checkout, and order/purchase/download history.

All serializers are read-only: they represent persisted records and never
accept mutable input. Sensitive fields (payload_hash, signature, etc.) are
never exposed.
"""

from rest_framework import serializers

from apps.payments.models import OrderItem, Payment, WebhookEvent


class OrderItemSerializer(serializers.ModelSerializer):
    """Read-only snapshot line item within an employer's Razorpay order."""

    employee_id = serializers.IntegerField(source="employee.id", read_only=True)
    employee_name = serializers.CharField(
        source="employee.user.full_name", read_only=True
    )

    class Meta:
        model = OrderItem
        fields = [
            "id",
            "employee_id",
            "employee_name",
            "category_label",
            "subcategory_label",
            "price_version",
            "unit_price_paise",
            "currency",
        ]
        read_only_fields = fields


class OrderDetailSerializer(serializers.Serializer):
    """Read-only order detail with nested items."""

    id = serializers.IntegerField(read_only=True)
    idempotency_key = serializers.CharField(read_only=True)
    cart_contents_hash = serializers.CharField(read_only=True)
    total_paise = serializers.IntegerField(read_only=True)
    currency = serializers.CharField(read_only=True)
    status = serializers.CharField(read_only=True)
    razorpay_order_id = serializers.CharField(read_only=True)
    razorpay_payment_id = serializers.CharField(read_only=True)
    items = OrderItemSerializer(many=True, read_only=True)
    created_at = serializers.DateTimeField(read_only=True)
    updated_at = serializers.DateTimeField(read_only=True)


class PaymentSerializer(serializers.ModelSerializer):
    """Read-only Razorpay payment record for an order."""

    order_id = serializers.IntegerField(source="order.id", read_only=True)

    class Meta:
        model = Payment
        fields = [
            "id",
            "order_id",
            "razorpay_payment_id",
            "amount_paise",
            "currency",
            "status",
            "verified_at",
            "created_at",
            "updated_at",
        ]
        read_only_fields = fields


class WebhookEventSerializer(serializers.ModelSerializer):
    """Read-only webhook event record (payload_hash/signature never exposed)."""

    class Meta:
        model = WebhookEvent
        fields = [
            "id",
            "event_id",
            "event_type",
            "processing_status",
            "error_code",
            "created_at",
        ]
        read_only_fields = fields


class PurchaseSerializer(serializers.Serializer):
    """Read-only purchase entitlement."""

    id = serializers.IntegerField(read_only=True)
    employee_id = serializers.IntegerField(source="employee.id", read_only=True)
    employee_name = serializers.CharField(
        source="employee.user.full_name", read_only=True
    )
    order_id = serializers.IntegerField(source="order.id", read_only=True)
    price_paise = serializers.IntegerField(read_only=True)
    status = serializers.CharField(read_only=True)
    created_at = serializers.DateTimeField(read_only=True)


class CVSerializer(serializers.Serializer):
    """Read-only CV download record."""

    id = serializers.IntegerField(read_only=True)
    employee_id = serializers.IntegerField(source="employee.id", read_only=True)
    cv_version = serializers.IntegerField(read_only=True)
    downloaded_at = serializers.DateTimeField(source="created_at", read_only=True)


class CheckoutRequestSerializer(serializers.Serializer):
    """Request for idempotent Razorpay order creation (items come from cart)."""

    idempotency_key = serializers.CharField(max_length=255, required=True)

    def validate_idempotency_key(self, value):
        if not value or not value.strip():
            raise serializers.ValidationError("Idempotency key is required.")
        return value.strip()


class CheckoutResponseSerializer(OrderDetailSerializer):
    """Response for checkout (order detail fields)."""

    pass


class RazorpayVerifyRequestSerializer(serializers.Serializer):
    """Request to verify a Razorpay checkout signature."""

    razorpay_order_id = serializers.CharField()
    razorpay_payment_id = serializers.CharField()
    razorpay_signature = serializers.CharField()


# ---------------------------------------------------------------------------
# Refund intent serializers (record only; no money movement)
# ---------------------------------------------------------------------------


class RefundCreateSerializer(serializers.Serializer):
    """Validate a refund intent.

    Deliberately does not call Razorpay or move money. It only records intent;
    approval/finalization is governed by the open OBR-024 policy and is not
    implemented here.
    """

    payment_id = serializers.IntegerField(min_value=1)
    razorpay_refund_id = serializers.CharField(max_length=100, trim_whitespace=True)
    amount_paise = serializers.IntegerField(min_value=1)
    reason = serializers.CharField(
        required=False,
        allow_blank=True,
        trim_whitespace=True,
        max_length=1000,
    )

    def validate_razorpay_refund_id(self, value):
        value = (value or "").strip()
        if not value:
            raise serializers.ValidationError("razorpay_refund_id is required.")
        return value

    def validate_reason(self, value):
        return (value or "").strip()


class RefundSerializer(serializers.Serializer):
    """Read-only representation of a recorded refund intent."""

    id = serializers.IntegerField(read_only=True)
    razorpay_refund_id = serializers.CharField(read_only=True)
    amount_paise = serializers.IntegerField(read_only=True)
    status = serializers.CharField(read_only=True)
    reason = serializers.CharField(read_only=True, allow_blank=True)
    order_id = serializers.IntegerField(read_only=True)
    payment_id = serializers.IntegerField(read_only=True)
    initiated_by_id = serializers.IntegerField(read_only=True, allow_null=True)
    created_at = serializers.DateTimeField(read_only=True)
    updated_at = serializers.DateTimeField(read_only=True)
