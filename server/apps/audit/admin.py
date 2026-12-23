from django.contrib import admin

from .models import AuditLog


@admin.register(AuditLog)
class AuditLogAdmin(admin.ModelAdmin):
    list_display = ("created_at", "action_code", "actor", "target_type", "target_id")
    list_filter = ("action_code",)
    search_fields = ("action_code", "target_type", "target_id")
    readonly_fields = (
        "actor",
        "action_code",
        "target_type",
        "target_id",
        "metadata",
        "ip_hash",
        "user_agent",
        "created_at",
    )

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False
