"""Serializers for employee profile, experience, education, CV."""

from rest_framework import serializers

from apps.catalog.models import Skill, Subcategory
from apps.core.storage import generate_presigned_download_url
from apps.employees.models import (
    Education,
    EmployeeCV,
    EmployeeProfile,
    Experience,
)
from apps.payments.models import Order


class EmployeeProfileSerializer(serializers.ModelSerializer):
    skills = serializers.PrimaryKeyRelatedField(
        queryset=Skill.objects.filter(is_active=True), many=True, required=False
    )
    expected_salary_paise = serializers.IntegerField(
        min_value=1, required=False, allow_null=True
    )
    profile_picture_url = serializers.SerializerMethodField()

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
            "profile_picture_url",
            "profile_picture_updated_at",
            "profile_version",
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
            "profile_picture_updated_at",
            "profile_version",
        ]

    def get_profile_picture_url(self, obj):
        key = getattr(obj, "profile_picture_key", "") or ""
        if not key:
            return None
        try:
            return generate_presigned_download_url(key, expires_in=300)
        except Exception:
            return None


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
            "kind",
            "generation_status",
            "template_name",
            "template_version",
            "generated_at",
            "profile_version",
            "source_deleted_at",
            "error_code",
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
    generated_cv_status = serializers.CharField(allow_null=True)
    generated_cv_version = serializers.IntegerField(allow_null=True)
    profile_version = serializers.IntegerField()


class VisibilitySerializer(serializers.Serializer):
    visibility = serializers.ChoiceField(choices=EmployeeProfile.Visibility.choices)


class CartConfirmationSerializer(serializers.Serializer):
    """Request serializer for cart price confirmation.

    cart_id is supplied in the URL path; the body carries the confirmation
    token. No PII is accepted or returned.
    """

    token = serializers.CharField(required=True)

    def validate_token(self, value):
        if not value or not value.strip():
            raise serializers.ValidationError("Confirmation token is required.")
        return value.strip()


class CartConfirmationResponseSerializer(serializers.Serializer):
    """Response serializer for cart price confirmation.

    Contains no PII: only a confirmation status and the confirmed price.
    """

    confirmed = serializers.BooleanField()
    message = serializers.CharField()
    confirmed_price_paise = serializers.IntegerField(allow_null=True)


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
