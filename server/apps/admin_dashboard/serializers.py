"""Read-only serializers for admin dashboard and commerce APIs.

The summary is aggregate. Commerce list serializers intentionally limit
candidate data to profile IDs and immutable category/download snapshots.
"""

from rest_framework import serializers

from apps.discovery.models import CVDownload, PurchaseEntitlement
from apps.payments.models import Order, OrderItem, Payment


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
    recent_activity = serializers.ListField(
        child=serializers.DictField(), read_only=True
    )


class AdminOrderItemSerializer(serializers.ModelSerializer):
    """Order-time candidate/category identifiers without profile data."""

    employee_id = serializers.IntegerField(read_only=True)

    class Meta:
        model = OrderItem
        fields = [
            "employee_id",
            "category_label",
            "subcategory_label",
            "price_version",
            "unit_price_paise",
            "currency",
        ]
        read_only_fields = fields


class AdminOrderSerializer(serializers.ModelSerializer):
    employer_name = serializers.CharField(source="employer.full_name", read_only=True)
    employer_company = serializers.SerializerMethodField()
    payment_status = serializers.SerializerMethodField()
    items = AdminOrderItemSerializer(many=True, read_only=True)
    item_count = serializers.IntegerField(source="items.count", read_only=True)

    class Meta:
        model = Order
        fields = [
            "id",
            "employer_id",
            "employer_name",
            "employer_company",
            "items",
            "item_count",
            "total_paise",
            "currency",
            "status",
            "payment_status",
            "razorpay_order_id",
            "razorpay_payment_id",
            "created_at",
        ]
        read_only_fields = fields

    def get_employer_company(self, obj):
        profile = getattr(obj.employer, "employer_profile", None)
        return profile.company_name if profile else ""

    def get_payment_status(self, obj):
        try:
            return obj.payment.status
        except Payment.DoesNotExist:
            return None


class AdminPaymentSerializer(serializers.ModelSerializer):
    order_id = serializers.IntegerField(read_only=True)
    employer_name = serializers.CharField(
        source="order.employer.full_name", read_only=True
    )
    employer_company = serializers.SerializerMethodField()

    class Meta:
        model = Payment
        fields = [
            "id",
            "order_id",
            "employer_name",
            "employer_company",
            "razorpay_payment_id",
            "amount_paise",
            "currency",
            "status",
            "verified_at",
            "created_at",
        ]
        read_only_fields = fields

    def get_employer_company(self, obj):
        profile = getattr(obj.order.employer, "employer_profile", None)
        return profile.company_name if profile else ""


class AdminPurchaseSerializer(serializers.ModelSerializer):
    employee_id = serializers.IntegerField(read_only=True)
    employer_name = serializers.CharField(source="employer.full_name", read_only=True)
    employer_company = serializers.SerializerMethodField()
    order_id = serializers.IntegerField(read_only=True)
    category_label = serializers.CharField(
        source="order_item.category_label", read_only=True
    )
    subcategory_label = serializers.CharField(
        source="order_item.subcategory_label", read_only=True
    )
    download_count = serializers.SerializerMethodField()
    latest_downloaded_cv_version = serializers.SerializerMethodField()

    class Meta:
        model = PurchaseEntitlement
        fields = [
            "id",
            "employee_id",
            "employer_name",
            "employer_company",
            "order_id",
            "category_label",
            "subcategory_label",
            "price_paise",
            "status",
            "created_at",
            "download_count",
            "latest_downloaded_cv_version",
        ]
        read_only_fields = fields

    def get_employer_company(self, obj):
        profile = getattr(obj.employer, "employer_profile", None)
        return profile.company_name if profile else ""

    def get_download_count(self, obj):
        return len(getattr(obj, "admin_download_records", []))

    def get_latest_downloaded_cv_version(self, obj):
        downloads = getattr(obj, "admin_download_records", [])
        return downloads[0].cv_version if downloads else None


class AdminDownloadSerializer(serializers.ModelSerializer):
    employee_id = serializers.IntegerField(read_only=True)
    employer_name = serializers.CharField(source="employer.full_name", read_only=True)
    employer_company = serializers.SerializerMethodField()
    order_id = serializers.IntegerField(source="entitlement.order_id", read_only=True)

    class Meta:
        model = CVDownload
        fields = [
            "id",
            "employee_id",
            "employer_name",
            "employer_company",
            "order_id",
            "entitlement_id",
            "cv_version",
            "created_at",
        ]
        read_only_fields = fields

    def get_employer_company(self, obj):
        profile = getattr(obj.employer, "employer_profile", None)
        return profile.company_name if profile else ""
