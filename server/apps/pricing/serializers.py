"""Serializers for the profile price API (P1-P5).

Follows the conventions in ``apps.accounts.serializers`` and
``apps.catalog.serializers``: explicit field lists and explicit validation.
Money is integer paise (INR); prices are never hardcoded or defaulted.
"""

from rest_framework import serializers

from apps.catalog.models import Category, Subcategory
from apps.pricing.models import ProfilePrice


class ProfilePriceSerializer(serializers.ModelSerializer):
    """Read representation of a profile price (all versions visible)."""

    category_name = serializers.SerializerMethodField(read_only=True)
    subcategory_name = serializers.SerializerMethodField(read_only=True)

    class Meta:
        model = ProfilePrice
        fields = [
            "id",
            "scope_type",
            "category",
            "subcategory",
            "category_name",
            "subcategory_name",
            "price_paise",
            "currency",
            "effective_from",
            "is_active",
            "version",
            "changed_by",
            "created_at",
            "updated_at",
        ]
        read_only_fields = fields

    def get_category_name(self, obj):
        # Mirror ProfilePriceResolveSerializer._parent_category: subcategory
        # rows have category=NULL by design, so resolve through the parent.
        if obj.category_id is not None:
            return obj.category.name if obj.category else None
        if obj.subcategory_id is not None:
            category = obj.subcategory.category
            return category.name if category else None
        return None

    def get_subcategory_name(self, obj):
        return obj.subcategory.name if obj.subcategory else None


class ProfilePriceCreateSerializer(serializers.Serializer):
    scope_type = serializers.ChoiceField(
        choices=ProfilePrice._meta.get_field("scope_type").choices
    )
    category = serializers.PrimaryKeyRelatedField(
        queryset=Category.objects.all(), required=False, allow_null=True
    )
    subcategory = serializers.PrimaryKeyRelatedField(
        queryset=Subcategory.objects.all(), required=False, allow_null=True
    )
    price_paise = serializers.IntegerField(min_value=1)
    effective_from = serializers.DateTimeField()

    def validate(self, attrs):
        scope_type = attrs["scope_type"]
        category = attrs.get("category")
        subcategory = attrs.get("subcategory")
        if scope_type == "category":
            if not category or subcategory is not None:
                raise serializers.ValidationError(
                    "A category scope requires a category and no subcategory."
                )
        else:
            if not subcategory or category is not None:
                raise serializers.ValidationError(
                    "A subcategory scope requires a subcategory and no category."
                )
        return attrs


class ProfilePriceUpdateSerializer(serializers.Serializer):
    """Retire-only update: only ``is_active`` may be sent."""

    is_active = serializers.BooleanField(required=True)

    def validate(self, attrs):
        unknown = set(self.initial_data.keys()) - set(self.fields.keys())
        if unknown:
            raise serializers.ValidationError(
                {
                    field: "Immutable field; only is_active may be changed."
                    for field in sorted(unknown)
                }
            )
        return attrs


class ProfilePriceResolveQuerySerializer(serializers.Serializer):
    category = serializers.PrimaryKeyRelatedField(
        queryset=Category.objects.all(), required=False
    )
    subcategory = serializers.PrimaryKeyRelatedField(
        queryset=Subcategory.objects.all(), required=False
    )
    at = serializers.DateTimeField(required=False)

    def validate(self, attrs):
        if not attrs.get("category") and not attrs.get("subcategory"):
            raise serializers.ValidationError(
                "Provide category or subcategory to resolve a price."
            )
        return attrs


class ProfilePriceResolveSerializer(serializers.ModelSerializer):
    """Resolve preview response: price plus scope labels.

    A subcategory-scoped price has no ``category`` FK by design (the scope
    identity lives on the subcategory), so the parent category is resolved
    through ``subcategory.category`` and exposed as the category id/name.
    """

    category = serializers.SerializerMethodField()
    category_name = serializers.SerializerMethodField(read_only=True)
    subcategory_name = serializers.SerializerMethodField(read_only=True)

    class Meta:
        model = ProfilePrice
        fields = [
            "scope_type",
            "price_paise",
            "currency",
            "version",
            "category",
            "subcategory",
            "category_name",
            "subcategory_name",
            "effective_from",
        ]

    def _parent_category(self, obj):
        if obj.category_id is not None:
            return obj.category
        if obj.subcategory_id is not None:
            return obj.subcategory.category
        return None

    def get_category(self, obj):
        category = self._parent_category(obj)
        return category.pk if category is not None else None

    def get_category_name(self, obj):
        category = self._parent_category(obj)
        return category.name if category is not None else None

    def get_subcategory_name(self, obj):
        return obj.subcategory.name if obj.subcategory else None
