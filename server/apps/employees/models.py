from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import Q

from apps.core.models import TimeStampedModel


class EmployeeProfile(TimeStampedModel):
    """Employee (candidate) profile shell (Phase 1).

    This is the Phase 1 registration shell only. The full Phase 3 schema
    (category/ML fields, skills M2M, Experience/Education/EmployeeCV per
    docs/ARCHITECTURE.md section 6.2) is added incrementally in Phase 3.
    """

    class JobStatus(models.TextChoices):
        LOOKING = "looking", "Looking"
        OPEN_TO_BETTER = "open_to_better", "Open to better opportunities"
        NOT_LOOKING = "not_looking", "Not looking"

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="employee_profile",
    )
    headline = models.CharField(max_length=255, blank=True)
    summary = models.TextField(blank=True)
    city = models.CharField(max_length=100, blank=True)
    country = models.CharField(max_length=100, blank=True)
    experience_months = models.PositiveIntegerField(null=True, blank=True)
    expected_salary_paise = models.PositiveBigIntegerField(null=True, blank=True)
    job_status = models.CharField(
        max_length=20,
        choices=JobStatus.choices,
        default=JobStatus.LOOKING,
    )

    class Meta:
        db_table = "employees_employee_profile"
        permissions = [
            ("view_employees", "Can view employee records"),
            ("manage_employees", "Can edit/deactivate employee accounts"),
        ]
        constraints = [
            models.CheckConstraint(
                condition=(Q(expected_salary_paise__isnull=True) | Q(expected_salary_paise__gt=0)),
                name="employees_employeeprofile_salary_valid",
            ),
        ]

    def clean(self):
        if self.user_id and self.user.role != self.user.Role.EMPLOYEE:
            raise ValidationError("EmployeeProfile can only be attached to an employee user.")

    def __str__(self):
        return f"Employee: {self.user.full_name} ({self.user.email})"
