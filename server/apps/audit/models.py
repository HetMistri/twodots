from django.conf import settings
from django.db import models


class AuditLog(models.Model):
    """Append-only audit record for financial, auth, and permission changes.

    Rows are never hard-deleted or updated through the API. The production DB
    role is expected to lack UPDATE/DELETE privileges on this table (see
    docs/ARCHITECTURE.md §11.4).
    """

    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="audit_logs",
    )
    action_code = models.CharField(max_length=100)
    target_type = models.CharField(max_length=100, blank=True)
    target_id = models.CharField(max_length=100, blank=True)
    metadata = models.JSONField(default=dict)
    ip_hash = models.CharField(max_length=64, blank=True)
    user_agent = models.CharField(max_length=255, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "audit_auditlog"
        permissions = [
            ("view_audit_logs", "Can view audit history"),
        ]
        ordering = ["-created_at"]
        indexes = [
            models.Index(
                fields=["action_code", "-created_at"], name="audit_action_time_idx"
            ),
            models.Index(fields=["target_type", "target_id"], name="audit_target_idx"),
            models.Index(fields=["actor", "-created_at"], name="audit_actor_time_idx"),
        ]

    def __str__(self):
        return f"{self.action_code}@{self.created_at:%Y-%m-%dT%H:%M:%SZ}"
