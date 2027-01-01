from django.contrib import admin

from .models import Ticket, TicketAttachment, TicketEvent, TicketMessage


@admin.register(Ticket)
class TicketAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "subject",
        "user",
        "status",
        "priority",
        "assigned_to",
        "created_at",
    )
    list_filter = ("status", "priority", "created_at")
    search_fields = ("subject", "description", "user__email")
    raw_id_fields = ("user", "assigned_to")
    ordering = ("-created_at",)


@admin.register(TicketMessage)
class TicketMessageAdmin(admin.ModelAdmin):
    list_display = ("id", "ticket", "author", "is_internal", "created_at")
    list_filter = ("is_internal", "created_at")
    search_fields = ("body", "ticket__subject", "author__email")
    raw_id_fields = ("ticket", "author")
    ordering = ("-created_at",)


@admin.register(TicketAttachment)
class TicketAttachmentAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "ticket",
        "file_name",
        "file_size",
        "uploaded_by",
        "created_at",
    )
    search_fields = ("file_name", "ticket__subject", "uploaded_by__email")
    raw_id_fields = ("ticket", "message", "uploaded_by")
    ordering = ("-created_at",)


@admin.register(TicketEvent)
class TicketEventAdmin(admin.ModelAdmin):
    list_display = ("id", "ticket", "actor", "event_type", "created_at")
    list_filter = ("event_type", "created_at")
    search_fields = ("ticket__subject", "actor__email", "description")
    raw_id_fields = ("ticket", "actor")
    ordering = ("-created_at",)
