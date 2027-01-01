"""Support ticket models.

Models the support ticket lifecycle: Ticket, TicketMessage, TicketAttachment
and TicketEvent. Attachments are references to private (S3/MinIO) storage
only; file contents are never persisted in these models.
"""

from django.conf import settings
from django.db import models

from apps.core.models import TimeStampedModel


class Ticket(TimeStampedModel):
    """A support ticket opened by a user and handled by staff."""

    class Status(models.TextChoices):
        OPEN = "open", "Open"
        IN_PROGRESS = "in_progress", "In Progress"
        RESOLVED = "resolved", "Resolved"
        CLOSED = "closed", "Closed"
        REJECTED = "rejected", "Rejected"

    class Priority(models.TextChoices):
        LOW = "low", "Low"
        MEDIUM = "medium", "Medium"
        HIGH = "high", "High"
        URGENT = "urgent", "Urgent"

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="tickets",
        help_text="User who opened the ticket.",
    )
    subject = models.CharField(max_length=200)
    description = models.TextField(
        help_text="Initial ticket description / first message."
    )
    category = models.CharField(max_length=50, blank=True, default="")
    status = models.CharField(
        max_length=20, choices=Status.choices, default=Status.OPEN
    )
    priority = models.CharField(
        max_length=20, choices=Priority.choices, default=Priority.MEDIUM
    )
    assigned_to = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="assigned_tickets",
        help_text="Staff member the ticket is assigned to.",
    )
    resolved_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "tickets_ticket"
        ordering = ["-created_at"]
        permissions = [
            ("view_tickets", "View all tickets (staff)"),
            ("manage_tickets", "Reply/update/assign/resolve tickets"),
            ("assign_tickets", "Assign tickets to staff"),
            ("view_ticket_internal_notes", "View/add internal staff notes"),
        ]
        indexes = [
            models.Index(fields=["user", "-created_at"], name="ticket_user_time_idx"),
            models.Index(
                fields=["status", "-created_at"], name="ticket_status_time_idx"
            ),
            models.Index(
                fields=["assigned_to", "-created_at"], name="ticket_assignee_time_idx"
            ),
        ]

    def __str__(self):
        return f"#{self.pk} {self.subject} ({self.user.email})"


class TicketMessage(TimeStampedModel):
    """A message on a ticket; may be a public comment or an internal staff note."""

    class MessageType(models.TextChoices):
        COMMENT = "comment", "Comment"
        INTERNAL_NOTE = "internal_note", "Internal staff note"

    ticket = models.ForeignKey(
        Ticket, on_delete=models.CASCADE, related_name="messages"
    )
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="ticket_messages",
    )
    body = models.TextField()
    is_internal = models.BooleanField(
        default=False,
        help_text="Internal staff note; not visible to the ticket owner.",
    )

    class Meta:
        db_table = "tickets_ticketmessage"
        ordering = ["created_at"]
        indexes = [
            models.Index(
                fields=["ticket", "created_at"], name="ticketmessage_ticket_time_idx"
            ),
        ]

    def __str__(self):
        return f"Message {self.pk} on ticket {self.ticket_id}"


class TicketAttachment(TimeStampedModel):
    """Reference to a file stored in private storage.

    Only the object key and metadata are stored; file contents are never
    persisted in this model. Access is controlled by the ticket entitlement
    layer in views/services.
    """

    ticket = models.ForeignKey(
        Ticket, on_delete=models.CASCADE, related_name="attachments"
    )
    message = models.ForeignKey(
        TicketMessage,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="attachments",
        help_text="Message the attachment belongs to, if any.",
    )
    file_name = models.CharField(max_length=255, help_text="Original file name.")
    file_key = models.CharField(
        max_length=500, help_text="Object key in private storage."
    )
    file_size = models.PositiveBigIntegerField(help_text="File size in bytes.")
    content_type = models.CharField(max_length=150, blank=True, default="")
    uploaded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="ticket_attachments",
    )

    class Meta:
        db_table = "tickets_ticketattachment"
        ordering = ["-created_at"]
        indexes = [
            models.Index(
                fields=["ticket", "-created_at"],
                name="ticketattach_time_idx",
            ),
        ]

    def __str__(self):
        return self.file_name


class TicketEvent(TimeStampedModel):
    """Append-only state-change event on a ticket (audit trail)."""

    class EventType(models.TextChoices):
        CREATED = "created", "Created"
        UPDATED = "updated", "Updated"
        ASSIGNED = "assigned", "Assigned"
        STATUS_CHANGED = "status_changed", "Status changed"
        REPLIED = "replied", "Replied"
        CLOSED = "closed", "Closed"
        REOPENED = "reopened", "Reopened"

    ticket = models.ForeignKey(Ticket, on_delete=models.CASCADE, related_name="events")
    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="ticket_events",
    )
    event_type = models.CharField(max_length=30, choices=EventType.choices)
    description = models.CharField(max_length=255, blank=True, default="")
    metadata = models.JSONField(default=dict, blank=True)

    class Meta:
        db_table = "tickets_tickevent"
        ordering = ["-created_at"]
        indexes = [
            models.Index(
                fields=["ticket", "-created_at"], name="tickevent_ticket_time_idx"
            ),
        ]

    def __str__(self):
        return f"{self.event_type} on ticket {self.ticket_id}"
