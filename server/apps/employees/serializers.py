"""Serializers for employee profile, experience, education, CV."""

from rest_framework import serializers

from apps.catalog.models import Skill, Subcategory
from apps.employees.models import (
    Education,
    EmployeeCV,
    EmployeeProfile,
    Experience,
    Order,
)


class EmployeeProfileSerializer(serializers.ModelSerializer):
    skills = serializers.PrimaryKeyRelatedField(
        queryset=Skill.objects.filter(is_active=True), many=True, required=False
    )
    expected_salary_paise = serializers.IntegerField(
        min_value=1, required=False, allow_null=True
    )

    class Meta:
        model = EmployeeProfile
        fields = [
            "id",
            "headline",
            "summary",
            "city",
            "country",
            "experience_months",
            "expected_salary_paise",
            "job_status",
            "category",
            "subcategory",
            "category_source",
            "category_confidence",
            "ml_model_version",
            "skills",
            "visibility",
            "completion_percent",
            "confirmed_at",
        ]
        read_only_fields = [
            "id",
            "category",
            "subcategory",
            "category_source",
            "category_confidence",
            "ml_model_version",
            "completion_percent",
            "confirmed_at",
        ]


class ExperienceSerializer(serializers.ModelSerializer):
    class Meta:
        model = Experience
        fields = [
            "id",
            "title",
            "company",
            "start_date",
            "end_date",
            "is_current",
            "description",
        ]
        read_only_fields = ["id"]


class EducationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Education
        fields = [
            "id",
            "institution",
            "degree",
            "field_of_study",
            "start_date",
            "end_date",
            "grade",
        ]
        read_only_fields = ["id"]


class EmployeeCVSerializer(serializers.ModelSerializer):
    class Meta:
        model = EmployeeCV
        fields = [
            "id",
            "version",
            "original_filename",
            "mime_type",
            "size_bytes",
            "is_current",
            "extraction_status",
            "uploaded_at",
        ]
        read_only_fields = fields


class CVUploadIntentSerializer(serializers.Serializer):
    filename = serializers.CharField()
    content_type = serializers.CharField()
    size_bytes = serializers.IntegerField(min_value=1)


class CVExtractionSerializer(serializers.Serializer):
    extracted_fields = serializers.JSONField(required=False)
    suggested_category = serializers.PrimaryKeyRelatedField(
        queryset=Subcategory.objects.filter(is_active=True),
        required=False,
        allow_null=True,
    )


class ProfileConfirmSerializer(serializers.Serializer):
    category_id = serializers.PrimaryKeyRelatedField(
        queryset=Subcategory.objects.filter(is_active=True),
        required=False,
        allow_null=True,
    )


class EmployeeDashboardSerializer(serializers.Serializer):
    completion_percent = serializers.IntegerField()
    profile_status = serializers.CharField()
    next_step = serializers.CharField()
    cv_status = serializers.CharField(allow_null=True)
    cv_version = serializers.IntegerField(allow_null=True)
    cv_extraction_status = serializers.CharField(allow_null=True)


class VisibilitySerializer(serializers.Serializer):
    visibility = serializers.ChoiceField(choices=EmployeeProfile.Visibility.choices)


class OrderCheckoutSerializer(serializers.Serializer):
    """Request serializer for idempotent Razorpay order creation.

    The idempotency key is scoped to employer + cart contents hash by the
    caller, so one cart maps to exactly one order. Items come from the
    employer's cart, not the request body.
    """

    idempotency_key = serializers.CharField(max_length=40, required=True)

    def validate_idempotency_key(self, value):
        if not value or not value.strip():
            raise serializers.ValidationError("Idempotency key is required.")
        return value.strip()


class OrderSerializer(serializers.ModelSerializer):
    """Read representation of an order (all fields read-only)."""

    class Meta:
        model = Order
        fields = [
            "id",
            "employer",
            "idempotency_key",
            "cart_contents_hash",
            "total_paise",
            "currency",
            "status",
            "razorpay_order_id",
            "razorpay_payment_id",
            "created_at",
            "updated_at",
        ]
        read_only_fields = fields
