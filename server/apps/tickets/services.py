"""Business logic for the support ticket app.

Views remain thin; all state-changing ticket operations live here and run in
explicit transactions with audit entries.
"""

from django.db import transaction
from django.utils import timezone

from apps.core.audit import record_audit
from apps.core.exceptions import NotFoundError, PermissionDeniedError, ValidationError
from apps.core.models import PlatformSetting
from apps.tickets.models import Ticket, TicketAttachment, TicketEvent, TicketMessage


def is_ticket_staff(user):
    """True when the user may act on any ticket (superadmin or ticket staff perm)."""
    if not user or not user.is_authenticated:
        return False
    if getattr(user, "is_superadmin", False):
        return True
    codenames = ["view_tickets", "manage_tickets", "assign_tickets"]
    return (
        user.user_permissions.filter(codename__in=codenames).exists()
        or user.groups.filter(permissions__codename__in=codenames).exists()
    )


def can_view_internal_notes(user):
    """True when the user may view/add internal staff notes on tickets."""
    if getattr(user, "is_superadmin", False):
        return True
    if not user or not user.is_authenticated:
        return False
    return (
        user.user_permissions.filter(codename="view_ticket_internal_notes").exists()
        or user.groups.filter(
            permissions__codename="view_ticket_internal_notes"
        ).exists()
    )


def may_view_ticket(user, ticket):
    """Object-level read permission: staff may view any ticket, owners their own."""
    if getattr(user, "is_superadmin", False):
        return True
    if (
        user.user_permissions.filter(codename="view_tickets").exists()
        or user.groups.filter(permissions__codename="view_tickets").exists()
    ):
        return True
    return ticket.user_id == getattr(user, "id", None)


def create_ticket(user, subject, description, category="", priority="medium"):
    """Open a new ticket with an initial message and CREATED event."""
    with transaction.atomic():
        ticket = Ticket.objects.create(
            user=user,
            subject=subject,
            description=description,
            category=category,
            priority=priority,
        )
        TicketMessage.objects.create(
            ticket=ticket,
            author=user,
            body=description,
            is_internal=False,
        )
        TicketEvent.objects.create(
            ticket=ticket,
            actor=user,
            event_type=TicketEvent.EventType.CREATED,
            description="Ticket opened.",
        )
        record_audit(
            actor=user,
            action="tickets.ticket.created",
            target_type="ticket",
            target_id=ticket.id,
            metadata={"subject": subject, "category": category, "priority": priority},
            fail_closed=True,
        )
    return ticket


def add_message(ticket, author, body, is_internal=False):
    """Add a message to a ticket. Internal notes require the notes permission."""
    if is_internal and not can_view_internal_notes(author):
        raise PermissionDeniedError(
            "Internal notes require the view_ticket_internal_notes permission."
        )
    with transaction.atomic():
        message = TicketMessage.objects.create(
            ticket=ticket,
            author=author,
            body=body,
            is_internal=is_internal,
        )
        TicketEvent.objects.create(
            ticket=ticket,
            actor=author,
            event_type=TicketEvent.EventType.REPLIED,
            description="Message added.",
            metadata={"message_id": message.id, "is_internal": is_internal},
        )
        record_audit(
            actor=author,
            action="tickets.ticketmessage.created",
            target_type="ticketmessage",
            target_id=message.id,
            metadata={"ticket_id": ticket.id, "is_internal": is_internal},
            fail_closed=True,
        )
    return message


def assign_ticket(ticket, staff_user, actor):
    """Assign a ticket to a staff member."""
    with transaction.atomic():
        ticket.assigned_to = staff_user
        ticket.save(update_fields=["assigned_to"])
        TicketEvent.objects.create(
            ticket=ticket,
            actor=actor,
            event_type=TicketEvent.EventType.ASSIGNED,
            description=f"Assigned to {staff_user.email}.",
            metadata={"assigned_to_id": staff_user.id},
        )
        record_audit(
            actor=actor,
            action="tickets.ticket.assigned",
            target_type="ticket",
            target_id=ticket.id,
            metadata={"assigned_to_id": staff_user.id},
            fail_closed=True,
        )
    return ticket


def update_ticket(ticket, actor, **fields):
    """Update ticket fields (status/priority) and record an event."""
    allowed = {"status", "priority"}
    updated = []
    for key, value in fields.items():
        if key not in allowed:
            continue
        if getattr(ticket, key) != value:
            setattr(ticket, key, value)
            updated.append(key)
    if "status" in updated:
        if ticket.status == Ticket.Status.RESOLVED:
            ticket.resolved_at = timezone.now()
        else:
            ticket.resolved_at = None
    if updated:
        ticket.save(update_fields=updated)
        event_type = (
            TicketEvent.EventType.STATUS_CHANGED
            if "status" in updated
            else TicketEvent.EventType.UPDATED
        )
        TicketEvent.objects.create(
            ticket=ticket,
            actor=actor,
            event_type=event_type,
            description=f"Updated: {', '.join(updated)}.",
            metadata={"updated_fields": updated},
        )
        record_audit(
            actor=actor,
            action="tickets.ticket.updated",
            target_type="ticket",
            target_id=ticket.id,
            metadata={"updated_fields": updated},
            fail_closed=True,
        )
    return ticket


def add_attachment(
    ticket, message, file_name, file_key, file_size, content_type, uploaded_by
):
    """Record a file-reference attachment (private storage; size limit enforced)."""
    try:
        setting = PlatformSetting.objects.get(pk=1)
        limit = setting.ticket_attachment_max_size_bytes
    except PlatformSetting.DoesNotExist:
        limit = None
    if limit is not None and file_size > limit:
        raise ValidationError(
            "File exceeds the ticket attachment size limit.",
            fields={"file_size": f"Maximum {limit} bytes."},
        )
    attachment = TicketAttachment.objects.create(
        ticket=ticket,
        message=message,
        file_name=file_name,
        file_key=file_key,
        file_size=file_size,
        content_type=content_type,
        uploaded_by=uploaded_by,
    )
    record_audit(
        actor=uploaded_by,
        action="tickets.ticketattachment.created",
        target_type="ticketattachment",
        target_id=attachment.id,
        metadata={
            "ticket_id": ticket.id,
            "file_name": file_name,
            "file_size": file_size,
        },
        fail_closed=True,
    )
    return attachment


def get_ticket_or_404(pk):
    try:
        return Ticket.objects.get(pk=pk)
    except Ticket.DoesNotExist:
        raise NotFoundError("Ticket not found")
