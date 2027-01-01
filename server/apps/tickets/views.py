"""Support ticket views.

Thin HTTP layer over ``apps.tickets.services``. Authorization is enforced on
the backend: staff ticket permissions gate cross-user access, and ticket
owners may only touch their own tickets and non-internal messages.
"""

from django.db import transaction
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.viewsets import GenericViewSet

from apps.accounts.models import User
from apps.core.exceptions import NotFoundError, PermissionDeniedError, ValidationError
from apps.core.pagination import TwodotsPagination
from apps.core.permissions import HasNamedPermission
from apps.tickets import services
from apps.tickets.models import Ticket, TicketAttachment, TicketEvent, TicketMessage
from apps.tickets.serializers import (
    TicketAttachmentCreateSerializer,
    TicketAttachmentSerializer,
    TicketCreateSerializer,
    TicketEventSerializer,
    TicketMessageCreateSerializer,
    TicketMessageSerializer,
    TicketSerializer,
    TicketUpdateSerializer,
)


def _get_object_or_404(model, **filters):
    try:
        return model.objects.get(**filters)
    except model.DoesNotExist:
        raise NotFoundError(f"{model.__name__} not found")


def _named_permission(codename):
    perm = HasNamedPermission()
    perm.perm_codename = codename
    return perm


class TicketViewSet(GenericViewSet):
    pagination_class = TwodotsPagination

    def get_permissions(self):
        if self.action == "create":
            return [IsAuthenticated()]
        if self.action == "partial_update":
            return [IsAuthenticated(), _named_permission("manage_tickets")]
        if self.action == "assign":
            return [IsAuthenticated(), _named_permission("assign_tickets")]
        return [IsAuthenticated()]

    def get_queryset(self):
        user = self.request.user
        if services.is_ticket_staff(user):
            return Ticket.objects.all().select_related("user", "assigned_to")
        # view_own_tickets: callers see only their own tickets.
        return Ticket.objects.filter(user=user).select_related("user", "assigned_to")

    def list(self, request):
        qs = self.get_queryset().order_by("-created_at")
        page = self.paginate_queryset(qs)
        if page is not None:
            ser = TicketSerializer(page, many=True, context={"request": request})
            return self.get_paginated_response(ser.data)
        ser = TicketSerializer(qs, many=True, context={"request": request})
        return Response(ser.data)

    def create(self, request):
        ser = TicketCreateSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        data = ser.validated_data
        with transaction.atomic():
            ticket = services.create_ticket(
                user=request.user,
                subject=data["subject"],
                description=data["description"],
                category=data.get("category", ""),
                priority=data.get("priority", "medium"),
            )
        return Response(
            TicketSerializer(ticket, context={"request": request}).data,
            status=status.HTTP_201_CREATED,
        )

    def retrieve(self, request, pk=None):
        ticket = _get_object_or_404(Ticket, pk=pk)
        if not services.may_view_ticket(request.user, ticket):
            raise PermissionDeniedError(
                "You do not have permission to view this ticket."
            )
        return Response(TicketSerializer(ticket, context={"request": request}).data)

    def partial_update(self, request, pk=None):
        ticket = _get_object_or_404(Ticket, pk=pk)
        if not services.is_ticket_staff(request.user):
            raise PermissionDeniedError("Only staff may update tickets.")
        ser = TicketUpdateSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        services.update_ticket(ticket, actor=request.user, **ser.validated_data)
        ticket.refresh_from_db()
        return Response(TicketSerializer(ticket, context={"request": request}).data)

    def assign(self, request, pk=None):
        ticket = _get_object_or_404(Ticket, pk=pk)
        if not services.is_ticket_staff(request.user):
            raise PermissionDeniedError("Only staff may assign tickets.")
        staff_id = request.data.get("staff_id")
        if not staff_id:
            raise ValidationError(
                "staff_id is required.", fields={"staff_id": "Required."}
            )
        staff_user = _get_object_or_404(User, pk=staff_id)
        services.assign_ticket(ticket, staff_user, actor=request.user)
        ticket.refresh_from_db()
        return Response(TicketSerializer(ticket, context={"request": request}).data)


class TicketMessageViewSet(GenericViewSet):
    pagination_class = TwodotsPagination

    def get_permissions(self):
        return [IsAuthenticated()]

    def _ticket(self):
        return _get_object_or_404(Ticket, pk=self.kwargs["ticket_pk"])

    def list(self, request, ticket_pk=None):
        ticket = self._ticket()
        if not services.may_view_ticket(request.user, ticket):
            raise PermissionDeniedError(
                "You do not have permission to view this ticket."
            )
        qs = (
            TicketMessage.objects.filter(ticket=ticket)
            .select_related("author")
            .order_by("created_at")
        )
        if not services.can_view_internal_notes(request.user):
            qs = qs.filter(is_internal=False)
        page = self.paginate_queryset(qs)
        if page is not None:
            ser = TicketMessageSerializer(page, many=True, context={"request": request})
            return self.get_paginated_response(ser.data)
        ser = TicketMessageSerializer(qs, many=True, context={"request": request})
        return Response(ser.data)

    def retrieve(self, request, ticket_pk=None, pk=None):
        ticket = self._ticket()
        if not services.may_view_ticket(request.user, ticket):
            raise PermissionDeniedError(
                "You do not have permission to view this ticket."
            )
        message = _get_object_or_404(TicketMessage, pk=pk, ticket=ticket)
        if message.is_internal and not services.can_view_internal_notes(request.user):
            raise PermissionDeniedError("Internal notes are not visible to you.")
        return Response(
            TicketMessageSerializer(message, context={"request": request}).data
        )

    def create(self, request, ticket_pk=None):
        ticket = self._ticket()
        if not services.may_view_ticket(request.user, ticket):
            raise PermissionDeniedError(
                "You do not have permission to view this ticket."
            )
        ser = TicketMessageCreateSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        data = ser.validated_data
        message = services.add_message(
            ticket=ticket,
            author=request.user,
            body=data["body"],
            is_internal=bool(data.get("is_internal", False)),
        )
        return Response(
            TicketMessageSerializer(message, context={"request": request}).data,
            status=status.HTTP_201_CREATED,
        )


class TicketAttachmentViewSet(GenericViewSet):
    pagination_class = TwodotsPagination

    def get_permissions(self):
        return [IsAuthenticated()]

    def _ticket(self):
        return _get_object_or_404(Ticket, pk=self.kwargs["ticket_pk"])

    def list(self, request, ticket_pk=None):
        ticket = self._ticket()
        if not services.may_view_ticket(request.user, ticket):
            raise PermissionDeniedError(
                "You do not have permission to view this ticket."
            )
        qs = (
            TicketAttachment.objects.filter(ticket=ticket)
            .select_related("uploaded_by")
            .order_by("-created_at")
        )
        page = self.paginate_queryset(qs)
        if page is not None:
            ser = TicketAttachmentSerializer(
                page, many=True, context={"request": request}
            )
            return self.get_paginated_response(ser.data)
        ser = TicketAttachmentSerializer(qs, many=True, context={"request": request})
        return Response(ser.data)

    def retrieve(self, request, ticket_pk=None, pk=None):
        ticket = self._ticket()
        if not services.may_view_ticket(request.user, ticket):
            raise PermissionDeniedError(
                "You do not have permission to view this ticket."
            )
        attachment = _get_object_or_404(TicketAttachment, pk=pk, ticket=ticket)
        return Response(
            TicketAttachmentSerializer(attachment, context={"request": request}).data
        )

    def create(self, request, ticket_pk=None):
        ticket = self._ticket()
        if not services.may_view_ticket(request.user, ticket):
            raise PermissionDeniedError(
                "You do not have permission to view this ticket."
            )
        ser = TicketAttachmentCreateSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        data = ser.validated_data
        message = data.get("message")
        if message is not None and message.ticket_id != ticket.id:
            raise ValidationError(
                "Message does not belong to this ticket.",
                fields={"message": "Invalid message."},
            )
        attachment = services.add_attachment(
            ticket=ticket,
            message=message,
            file_name=data["file_name"],
            file_key=data["file_key"],
            file_size=data["file_size"],
            content_type=data.get("content_type", ""),
            uploaded_by=request.user,
        )
        return Response(
            TicketAttachmentSerializer(attachment, context={"request": request}).data,
            status=status.HTTP_201_CREATED,
        )


class TicketEventViewSet(GenericViewSet):
    pagination_class = TwodotsPagination

    def get_permissions(self):
        return [IsAuthenticated()]

    def _ticket(self):
        return _get_object_or_404(Ticket, pk=self.kwargs["ticket_pk"])

    def list(self, request, ticket_pk=None):
        ticket = self._ticket()
        if not services.may_view_ticket(request.user, ticket):
            raise PermissionDeniedError(
                "You do not have permission to view this ticket."
            )
        qs = (
            TicketEvent.objects.filter(ticket=ticket)
            .select_related("actor")
            .order_by("-created_at")
        )
        page = self.paginate_queryset(qs)
        if page is not None:
            ser = TicketEventSerializer(page, many=True, context={"request": request})
            return self.get_paginated_response(ser.data)
        ser = TicketEventSerializer(qs, many=True, context={"request": request})
        return Response(ser.data)
