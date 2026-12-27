from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.db.models import Q

# Interim OQ-014 defaults: 5 MB CV and ticket-attachment limits, configurable
# within 1 MB - 20 MB. Allowed CV types restricted to pdf/docx.
ONE_MB = 1_048_576
TWENTY_MB = 20_971_520
FIVE_MB = 5 * ONE_MB


def _default_allowed_cv_types():
    return ["pdf", "docx"]


def _default_empty_list():
    return []


class TimeStampedModel(models.Model):
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True


class PlatformSetting(TimeStampedModel):
    """Singleton platform-wide configuration (exactly one row, ``pk=1``).

    Stores only non-secret operational settings: file limits, allowed CV
    types, support email, and feature flags. Never Razorpay keys, secrets,
    CV contents, or candidate contact data.
    """

    cv_max_size_bytes = models.PositiveBigIntegerField(
        default=FIVE_MB,
        validators=[MinValueValidator(ONE_MB), MaxValueValidator(TWENTY_MB)],
        help_text="Maximum CV upload size in bytes (1-20 MB).",
    )
    ticket_attachment_max_size_bytes = models.PositiveBigIntegerField(
        default=FIVE_MB,
        validators=[MinValueValidator(ONE_MB), MaxValueValidator(TWENTY_MB)],
        help_text="Maximum ticket attachment size in bytes (1-20 MB).",
    )
    allowed_cv_types = models.JSONField(
        default=_default_allowed_cv_types,
        help_text="Allowed CV file extensions, e.g. [\"pdf\", \"docx\"].",
    )
    support_email = models.EmailField(
        default="support@twodots.com",
        max_length=254,
        help_text="Support email address displayed to users.",
    )
    ticket_attachments_enabled = models.BooleanField(
        default=True,
        help_text="Whether ticket attachments are accepted.",
    )
    ticket_sla_note = models.CharField(
        max_length=300,
        blank=True,
        help_text="Informational SLA note shown alongside tickets.",
    )
    updated_by = models.ForeignKey(
        "accounts.User",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="platform_setting_updates",
        help_text="Actor who last updated the singleton row.",
    )

    class Meta:
        db_table = "core_platformsetting"
        permissions = [
            ("manage_platform_settings", "Can manage platform settings"),
        ]
        constraints = [
            models.CheckConstraint(
                condition=Q(id=1),
                name="core_platformsetting_singleton_row",
            ),
            models.CheckConstraint(
                condition=Q(cv_max_size_bytes__gte=ONE_MB)
                & Q(cv_max_size_bytes__lte=TWENTY_MB),
                name="core_platformsetting_cv_max_size_bytes_range",
            ),
            models.CheckConstraint(
                condition=Q(ticket_attachment_max_size_bytes__gte=ONE_MB)
                & Q(ticket_attachment_max_size_bytes__lte=TWENTY_MB),
                name="core_platformsetting_ticket_attachment_max_size_bytes_range",
            ),
        ]

    def clean(self):
        super().clean()
        types = self.allowed_cv_types
        if not isinstance(types, list) or len(types) == 0:
            raise ValidationError(
                {"allowed_cv_types": "Provide a non-empty list of allowed CV types."}
            )
        for item in types:
            if not isinstance(item, str) or not item.strip():
                raise ValidationError(
                    {"allowed_cv_types": "Allowed CV types must be non-empty strings."}
                )

    def save(self, *args, **kwargs):
        # Singleton: always persist as the single row.
        self.pk = 1
        super().save(*args, **kwargs)


class SettingRevision(models.Model):
    """Append-only snapshot of a PlatformSetting change.

    Each revision stores a full JSON snapshot of the PlatformSetting row, the
    keys that changed, the actor, and a reason. Rows are created only: they
    are never updated or deleted (append-only intent, enforced at the model
    layer because no destructive data operations are permitted).
    """

    revision = models.PositiveIntegerField(unique=True)
    values = models.JSONField(
        help_text="JSON snapshot of the PlatformSetting values at this revision."
    )
    changed_keys = models.JSONField(
        default=_default_empty_list,
        help_text="PlatformSetting field keys changed in this revision.",
    )
    changed_by = models.ForeignKey(
        "accounts.User",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="setting_revisions",
        help_text="Actor who made the change (SET_NULL if the actor is gone).",
    )
    change_reason = models.TextField(
        blank=True,
        default="",
        help_text="Human-readable reason for the change.",
    )
    changed_at = models.DateTimeField(
        auto_now_add=True,
        help_text="When the revision was created (immutable).",
    )
    created_at = models.DateTimeField(
        auto_now_add=True,
        help_text="Row creation timestamp (immutable).",
    )

    class Meta:
        db_table = "core_settingrevision"
        ordering = ["-revision"]
        constraints = [
            models.CheckConstraint(
                condition=Q(revision__gte=1),
                name="core_settingrevision_revision_positive",
            ),
        ]

    def save(self, *args, **kwargs):
        if self.pk is not None:
            raise ValueError(
                "SettingRevision rows are append-only; they cannot be updated. "
                "Create a new revision instead."
            )
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise ValueError(
            "SettingRevision rows are append-only; they cannot be deleted."
        )


class UploadIntent(TimeStampedModel):
    """Records an intent to upload a file (e.g. CV) to object storage.

    Validated metadata (key, hash, size, mime) is populated after the upload
    completes. The intent expires after ``expires_at``.
    """

    class Status(models.TextChoices):
        INITIATED = "initiated", "Initiated"
        VALIDATED = "validated", "Validated"
        FAILED = "failed", "Failed"
        EXPIRED = "expired", "Expired"

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="upload_intents",
    )
    purpose = models.CharField(max_length=100)
    object_key = models.CharField(max_length=500)
    expected_mime = models.CharField(max_length=100)
    max_size = models.PositiveBigIntegerField()
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.INITIATED,
    )
    validated_key = models.CharField(max_length=500, blank=True)
    validated_hash = models.CharField(max_length=64, blank=True)
    validated_size = models.PositiveBigIntegerField(null=True, blank=True)
    validated_mime = models.CharField(max_length=100, blank=True)
    expires_at = models.DateTimeField()

    class Meta:
        db_table = "core_uploadintent"
        indexes = [
            models.Index(fields=["user"], name="core_uploadintent_user_idx"),
            models.Index(fields=["status"], name="core_uploadintent_status_idx"),
            models.Index(fields=["expires_at"], name="core_uploadintent_expires_idx"),
        ]

    def __str__(self):
        return f"UploadIntent {self.object_key} ({self.status}) for user {self.user_id}"
