"""Serializers for the discovery API.

Exposes privacy-safe candidate previews, employer carts, purchase entitlements
and CV download records. All fields are read-only: carts and entitlements are
managed through their services, never by direct serializer updates.
"""

from rest_framework import serializers

from apps.discovery.models import Cart, CartItem, CVDownload, PurchaseEntitlement
from apps.pricing.services import PriceUnavailable, resolve_price


class EmployeePreviewSerializer(serializers.Serializer):
    """Privacy-safe preview of an employee profile for employer discovery.

    Whitelist (OQ-004/OQ-016 interim): anonymous label + headline + top skills
    + total experience + city + category + backend-resolved price.
    Explicitly excludes candidate name, contact info, CV, salary, full
    employment/education history.
    """

    id = serializers.IntegerField(read_only=True)
    anonymous_label = serializers.SerializerMethodField(read_only=True)
    headline = serializers.CharField(read_only=True)
    city = serializers.CharField(read_only=True)
    experience_months = serializers.IntegerField(read_only=True, allow_null=True)
    category = serializers.CharField(read_only=True, source="category.name")
    skills = serializers.SerializerMethodField(read_only=True)
    price_paise = serializers.SerializerMethodField()

    def get_anonymous_label(self, obj):
        """Anonymous candidate label instead of the real name (OQ-016 interim)."""
        return f"Candidate {obj.id}"

    def get_skills(self, obj):
        """Top skill names for the preview whitelist.

        Relies on the caller prefetching ``skills`` to avoid per-row queries.
        """
        return [skill.name for skill in obj.skills.all()]

    def get_price_paise(self, obj):
        """Resolve the current price for the employee's confirmed category.

        Returns ``None`` when no price is resolvable rather than raising, so a
        preview can still be rendered for profiles between price versions.
        """
        try:
            price = resolve_price(
                category_id=obj.category_id, subcategory_id=obj.subcategory_id
            )
        except PriceUnavailable:
            return None
        return price.price_paise


class CartItemSerializer(serializers.ModelSerializer):
    """Read representation of a cart item."""

    employee = EmployeePreviewSerializer(read_only=True)
    profile_price_id = serializers.IntegerField(read_only=True)
    added_at = serializers.DateTimeField(read_only=True, source="created_at")

    class Meta:
        model = CartItem
        fields = [
            "id",
            "employee",
            "profile_price_id",
            "price_version",
            "unit_price_paise",
            "currency",
            "added_at",
        ]
        read_only_fields = fields


class CartSerializer(serializers.ModelSerializer):
    """Read representation of an employer's cart, with items and total."""

    items = CartItemSerializer(many=True, read_only=True)
    total_paise = serializers.SerializerMethodField()
    currency = serializers.CharField(read_only=True)

    class Meta:
        model = Cart
        fields = ["id", "items", "total_paise", "currency"]
        read_only_fields = fields

    def get_total_paise(self, obj):
        from apps.discovery.services import cart_total

        return cart_total(employer=obj.employer)


class PurchaseEntitlementSerializer(serializers.ModelSerializer):
    """Read representation of a purchase entitlement."""

    employee_id = serializers.IntegerField(read_only=True, source="employee_id")
    employee_name = serializers.CharField(
        read_only=True, source="employee.user.full_name"
    )
    order_item_id = serializers.IntegerField(read_only=True, source="order_item_id")

    class Meta:
        model = PurchaseEntitlement
        fields = [
            "id",
            "employee_id",
            "employee_name",
            "order_item_id",
            "price_paise",
            "status",
            "created_at",
        ]
        read_only_fields = fields


class CVDownloadSerializer(serializers.ModelSerializer):
    """Read representation of a recorded CV download."""

    employee_id = serializers.IntegerField(read_only=True, source="employee_id")
    entitlement_id = serializers.IntegerField(read_only=True, source="entitlement_id")
    downloaded_at = serializers.DateTimeField(read_only=True, source="created_at")

    class Meta:
        model = CVDownload
        fields = [
            "id",
            "employee_id",
            "cv_version",
            "downloaded_at",
            "entitlement_id",
        ]
        read_only_fields = fields
