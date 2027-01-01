from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models

from apps.core.models import TimeStampedModel


class EmployerProfile(TimeStampedModel):
    """Employer company profile, created atomically at registration (Phase 1).

    Field set follows docs/ARCHITECTURE.md section 6.3.
    """

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="employer_profile",
    )
    company_name = models.CharField(max_length=255)
    contact_person = models.CharField(max_length=150, blank=True)
    email = models.EmailField(blank=True)
    phone = models.CharField(max_length=20, blank=True)
    address = models.TextField(blank=True)
    website = models.URLField(blank=True)
    industry = models.CharField(max_length=100, blank=True)
    description = models.TextField(blank=True)

    class Meta:
        db_table = "employers_employer_profile"
        permissions = [
            ("view_employers", "Can view employer records"),
            ("manage_employers", "Can edit/deactivate employer accounts"),
        ]

    def clean(self):
        if self.user_id and self.user.role != self.user.Role.EMPLOYER:
            raise ValidationError(
                "EmployerProfile can only be attached to an employer user."
            )

    def __str__(self):
        return f"Employer: {self.company_name} ({self.user.email})"
