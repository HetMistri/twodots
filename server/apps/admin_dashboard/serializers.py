"""Serializers for the admin dashboard summary API.

Read-only aggregate representation. No candidate PII is exposed.
"""

from rest_framework import serializers


class AdminSummarySerializer(serializers.Serializer):
    """Read-only representation of the admin summary payload."""

    generated_at = serializers.DateTimeField(read_only=True)
    counts = serializers.DictField(child=serializers.IntegerField(), read_only=True)
    order_status_counts = serializers.DictField(
        child=serializers.IntegerField(), read_only=True
    )
    payment_status_counts = serializers.DictField(
        child=serializers.IntegerField(), read_only=True
    )
    refund_status_counts = serializers.DictField(
        child=serializers.IntegerField(), read_only=True
    )
    refunded_amount_paise = serializers.IntegerField(read_only=True)
    recent_activity = serializers.ListField(child=serializers.DictField(), read_only=True)
