"""Serializers for the platform settings API (ST1-ST3).

Read serializers expose only non-secret ``PlatformSetting`` fields and
``SettingRevision`` snapshots. The update serializer validates bounds, types,
email, and allowed CV types for partial updates of the singleton.
"""

from rest_framework import serializers

from apps.core.models import (
    ONE_MB,
    TWENTY_MB,
    PlatformSetting,
    SettingRevision,
)


class PlatformSettingSerializer(serializers.ModelSerializer):
    """Read representation of the PlatformSetting singleton (non-secret fields only)."""

    class Meta:
        model = PlatformSetting
        fields = [
            "id",
            "cv_max_size_bytes",
            "ticket_attachment_max_size_bytes",
            "allowed_cv_types",
            "support_email",
            "ticket_attachments_enabled",
            "ticket_sla_note",
            "updated_at",
        ]
        read_only_fields = fields


class PlatformSettingUpdateSerializer(serializers.Serializer):
    """Partial update of the PlatformSetting singleton (at least one field required).

    Only the documented operational settings may be changed; Razorpay keys and
    secrets are never stored or exposed here.
    """

    cv_max_size_bytes = serializers.IntegerField(
        required=False,
        min_value=ONE_MB,
        max_value=TWENTY_MB,
    )
    ticket_attachment_max_size_bytes = serializers.IntegerField(
        required=False,
        min_value=ONE_MB,
        max_value=TWENTY_MB,
    )
    allowed_cv_types = serializers.ListField(
        required=False,
        child=serializers.CharField(),
        min_length=1,
        allow_empty=False,
    )
    support_email = serializers.EmailField(required=False)
    ticket_attachments_enabled = serializers.BooleanField(required=False)
    ticket_sla_note = serializers.CharField(
        required=False, max_length=300, allow_blank=True
    )

    def validate_allowed_cv_types(self, value):
        if not isinstance(value, list) or len(value) == 0:
            raise serializers.ValidationError(
                "Provide a non-empty list of allowed CV types."
            )
        for item in value:
            if not isinstance(item, str) or not item.strip():
                raise serializers.ValidationError(
                    "Allowed CV types must be non-empty strings."
                )
        return value

    def validate(self, attrs):
        unknown = set(self.initial_data.keys()) - set(self.fields.keys())
        if unknown:
            raise serializers.ValidationError(
                {field: "Not an updatable setting." for field in sorted(unknown)}
            )
        if not attrs:
            raise serializers.ValidationError(
                "At least one field must be provided for a partial update."
            )
        return attrs


class SettingRevisionSerializer(serializers.ModelSerializer):
    """Read representation of an append-only setting revision snapshot."""

    class Meta:
        model = SettingRevision
        fields = [
            "revision",
            "values",
            "changed_keys",
            "changed_by",
            "change_reason",
            "changed_at",
        ]
        read_only_fields = fields
