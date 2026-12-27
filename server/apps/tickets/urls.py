"""URL routes for the support ticket API.

Mounted under ``api/v1/tickets/`` by ``apps.core.api_urls``. Trailing slashes
are not used, matching the convention in ``apps.catalog.api_urls``.
"""

from django.urls import path

from apps.tickets.views import (
    TicketAttachmentViewSet,
    TicketEventViewSet,
    TicketMessageViewSet,
    TicketViewSet,
)

urlpatterns = [
    path(
        "",
        TicketViewSet.as_view({"get": "list", "post": "create"}),
        name="ticket-list",
    ),
    path(
        "<int:pk>",
        TicketViewSet.as_view({"get": "retrieve", "patch": "partial_update"}),
        name="ticket-detail",
    ),
    path(
        "<int:pk>/assign",
        TicketViewSet.as_view({"post": "assign"}),
        name="ticket-assign",
    ),
    path(
        "<int:ticket_pk>/messages",
        TicketMessageViewSet.as_view({"get": "list", "post": "create"}),
        name="ticketmessage-list",
    ),
    path(
        "<int:ticket_pk>/messages/<int:pk>",
        TicketMessageViewSet.as_view(
            {"get": "retrieve"}
        ),
        name="ticketmessage-detail",
    ),
    path(
        "<int:ticket_pk>/attachments",
        TicketAttachmentViewSet.as_view({"get": "list", "post": "create"}),
        name="ticketattachment-list",
    ),
    path(
        "<int:ticket_pk>/attachments/<int:pk>",
        TicketAttachmentViewSet.as_view({"get": "retrieve"}),
        name="ticketattachment-detail",
    ),
    path(
        "<int:ticket_pk>/events",
        TicketEventViewSet.as_view({"get": "list"}),
        name="tickevent-list",
    ),
]
