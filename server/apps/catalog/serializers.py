"""Serializers for the catalog master-data API (Category, Subcategory, Skill).

Follows the conventions in ``apps.accounts.serializers``: explicit field lists
and non-blank validation for name/slug. Category slugs are updatable on PATCH
(Phase 2 spec C3); subcategory/skill slugs remain immutable.
"""

from rest_framework import serializers

from apps.catalog.models import Category, Skill, Subcategory


class SubcategorySerializer(serializers.ModelSerializer):
    """Read representation of a subcategory (includes its category id)."""

    class Meta:
        model = Subcategory
        fields = ["id", "name", "slug", "category", "is_active"]


class CategorySerializer(serializers.ModelSerializer):
    """Read representation of a category, including its active subcategories."""

    subcategories = SubcategorySerializer(many=True, read_only=True)

    class Meta:
        model = Category
        fields = ["id", "name", "slug", "is_active", "subcategories"]


class SkillSerializer(serializers.ModelSerializer):
    """Read representation of a skill."""

    class Meta:
        model = Skill
        fields = ["id", "name", "slug", "is_active"]


class CategoryCreateSerializer(serializers.Serializer):
    name = serializers.CharField(max_length=150)
    slug = serializers.SlugField(max_length=150)
    is_active = serializers.BooleanField(required=False, default=True)

    def validate_name(self, value):
        if not value or not value.strip():
            raise serializers.ValidationError("Name cannot be blank.")
        return value.strip()

    def validate_slug(self, value):
        if not value or not value.strip():
            raise serializers.ValidationError("Slug cannot be blank.")
        return value


class CategoryUpdateSerializer(serializers.Serializer):
    name = serializers.CharField(max_length=150, required=False)
    slug = serializers.SlugField(max_length=150, required=False)
    is_active = serializers.BooleanField(required=False)

    def validate_name(self, value):
        if not value or not value.strip():
            raise serializers.ValidationError("Name cannot be blank.")
        return value.strip()

    def validate_slug(self, value):
        if not value or not value.strip():
            raise serializers.ValidationError("Slug cannot be blank.")
        return value


class SubcategoryCreateSerializer(serializers.Serializer):
    name = serializers.CharField(max_length=150)
    slug = serializers.SlugField(max_length=150)
    category = serializers.PrimaryKeyRelatedField(queryset=Category.objects.all())
    is_active = serializers.BooleanField(required=False, default=True)

    def validate_name(self, value):
        if not value or not value.strip():
            raise serializers.ValidationError("Name cannot be blank.")
        return value.strip()

    def validate_slug(self, value):
        if not value or not value.strip():
            raise serializers.ValidationError("Slug cannot be blank.")
        return value


class SubcategoryUpdateSerializer(serializers.Serializer):
    name = serializers.CharField(max_length=150, required=False)
    slug = serializers.SlugField(max_length=150, required=False)
    category = serializers.PrimaryKeyRelatedField(
        queryset=Category.objects.all(), required=False
    )
    is_active = serializers.BooleanField(required=False)

    def validate_name(self, value):
        if not value or not value.strip():
            raise serializers.ValidationError("Name cannot be blank.")
        return value.strip()

    def validate_slug(self, value):
        if not value or not value.strip():
            raise serializers.ValidationError("Slug cannot be blank.")
        return value

    def validate(self, attrs):
        # Slug is immutable after creation.
        if (
            "slug" in attrs
            and self.instance is not None
            and attrs["slug"] != self.instance.slug
        ):
            raise serializers.ValidationError(
                {"slug": "Slug is immutable after creation."}
            )
        return attrs


class SkillCreateSerializer(serializers.Serializer):
    name = serializers.CharField(max_length=150)
    slug = serializers.SlugField(max_length=150)
    is_active = serializers.BooleanField(required=False, default=True)

    def validate_name(self, value):
        if not value or not value.strip():
            raise serializers.ValidationError("Name cannot be blank.")
        return value.strip()

    def validate_slug(self, value):
        if not value or not value.strip():
            raise serializers.ValidationError("Slug cannot be blank.")
        return value


class SkillUpdateSerializer(serializers.Serializer):
    name = serializers.CharField(max_length=150, required=False)
    slug = serializers.SlugField(max_length=150, required=False)
    is_active = serializers.BooleanField(required=False)

    def validate_name(self, value):
        if not value or not value.strip():
            raise serializers.ValidationError("Name cannot be blank.")
        return value.strip()

    def validate_slug(self, value):
        if not value or not value.strip():
            raise serializers.ValidationError("Slug cannot be blank.")
        return value

    def validate(self, attrs):
        # Slug is immutable after creation.
        if (
            "slug" in attrs
            and self.instance is not None
            and attrs["slug"] != self.instance.slug
        ):
            raise serializers.ValidationError(
                {"slug": "Slug is immutable after creation."}
            )
        return attrs
