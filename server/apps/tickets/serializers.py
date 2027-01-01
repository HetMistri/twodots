"""Serializers for the support ticket API.

Explicit field lists with input validation; internal model fields (user,
uploaded_by, timestamps) are set server-side and never accepted from the
client.
"""

from rest_framework import serializers

from apps.tickets.models import Ticket, TicketAttachment, TicketEvent, TicketMessage


class TicketSerializer(serializers.ModelSerializer):
    """Read representation of a ticket."""

    user_email = serializers.CharField(source="user.email", read_only=True)
    assigned_to_email = serializers.CharField(
        source="assigned_to.email", read_only=True, allow_null=True
    )

    class Meta:
        model = Ticket
        fields = [
            "id",
            "user",
            "user_email",
            "subject",
            "description",
            "category",
            "status",
            "priority",
            "assigned_to",
            "assigned_to_email",
            "resolved_at",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "user",
            "user_email",
            "assigned_to_email",
            "resolved_at",
            "created_at",
            "updated_at",
        ]


class TicketCreateSerializer(serializers.Serializer):
    subject = serializers.CharField(max_length=200)
    description = serializers.CharField()
    category = serializers.CharField(max_length=50, required=False, default="")
    priority = serializers.ChoiceField(
        choices=Ticket.Priority.choices, required=False, default="medium"
    )

    def validate_subject(self, value):
        if not value or not value.strip():
            raise serializers.ValidationError("Subject cannot be blank.")
        return value.strip()

    def validate_description(self, value):
        if not value or not value.strip():
            raise serializers.ValidationError("Description cannot be blank.")
        return value.strip()


class TicketUpdateSerializer(serializers.Serializer):
    status = serializers.ChoiceField(choices=Ticket.Status.choices, required=False)
    priority = serializers.ChoiceField(choices=Ticket.Priority.choices, required=False)

    def validate(self, attrs):
        if not attrs:
            raise serializers.ValidationError("At least one field must be provided.")
        return attrs


class TicketMessageSerializer(serializers.ModelSerializer):
    """Read representation of a ticket message."""

    author_email = serializers.CharField(source="author.email", read_only=True)

    class Meta:
        model = TicketMessage
        fields = [
            "id",
            "ticket",
            "author",
            "author_email",
            "body",
            "is_internal",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "ticket",
            "author",
            "author_email",
            "created_at",
            "updated_at",
        ]


class TicketMessageCreateSerializer(serializers.Serializer):
    body = serializers.CharField()
    is_internal = serializers.BooleanField(required=False, default=False)

    def validate_body(self, value):
        if not value or not value.strip():
            raise serializers.ValidationError("Body cannot be blank.")
        return value.strip()


class TicketAttachmentSerializer(serializers.ModelSerializer):
    """Read representation of a ticket attachment (file reference only)."""

    uploaded_by_email = serializers.CharField(
        source="uploaded_by.email", read_only=True
    )

    class Meta:
        model = TicketAttachment
        fields = [
            "id",
            "ticket",
            "message",
            "file_name",
            "file_key",
            "file_size",
            "content_type",
            "uploaded_by",
            "uploaded_by_email",
            "created_at",
        ]
        read_only_fields = [
            "id",
            "ticket",
            "uploaded_by",
            "uploaded_by_email",
            "created_at",
        ]


class TicketAttachmentCreateSerializer(serializers.Serializer):
    file_name = serializers.CharField(max_length=255)
    file_key = serializers.CharField(max_length=500)
    file_size = serializers.IntegerField(min_value=0)
    content_type = serializers.CharField(max_length=150, required=False, default="")
    message = serializers.PrimaryKeyRelatedField(
        queryset=TicketMessage.objects.all(), required=False, allow_null=True
    )

    def validate_file_name(self, value):
        if not value or not value.strip():
            raise serializers.ValidationError("File name cannot be blank.")
        return value.strip()


class TicketEventSerializer(serializers.ModelSerializer):
    """Read representation of a ticket state-change event."""

    actor_email = serializers.CharField(
        source="actor.email", read_only=True, allow_null=True
    )

    class Meta:
        model = TicketEvent
        fields = [
            "id",
            "ticket",
            "actor",
            "actor_email",
            "event_type",
            "description",
            "metadata",
            "created_at",
        ]
        read_only_fields = fields
