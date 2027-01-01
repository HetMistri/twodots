from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import Q

from apps.core.models import TimeStampedModel


class EmployeeProfile(TimeStampedModel):
    class JobStatus(models.TextChoices):
        LOOKING = "looking", "Looking"
        OPEN_TO_BETTER = "open_to_better", "Open to better opportunities"
        NOT_LOOKING = "not_looking", "Not looking"

    class CategorySource(models.TextChoices):
        ML_SUGGESTED = "ml_suggested", "ML suggested"
        EMPLOYEE_OVERRIDE = "employee_override", "Employee override"
        ADMIN_OVERRIDE = "admin_override", "Admin override"
        UNCLASSIFIED = "unclassified", "Unclassified"

    class Visibility(models.TextChoices):
        PUBLIC = "public", "Public"
        PRIVATE = "private", "Private"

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

    category = models.ForeignKey(
        "catalog.Category",
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="employee_profiles",
    )
    subcategory = models.ForeignKey(
        "catalog.Subcategory",
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="employee_profiles",
    )
    category_source = models.CharField(
        max_length=30,
        choices=CategorySource.choices,
        default=CategorySource.UNCLASSIFIED,
    )
    category_confidence = models.FloatField(null=True, blank=True)
    ml_model_version = models.CharField(max_length=100, null=True, blank=True)
    category_assigned_at = models.DateTimeField(null=True, blank=True)
    skills = models.ManyToManyField(
        "catalog.Skill",
        through="EmployeeSkill",
        related_name="employee_profiles",
        blank=True,
    )
    visibility = models.CharField(
        max_length=10,
        choices=Visibility.choices,
        default=Visibility.PRIVATE,
    )
    completion_percent = models.PositiveSmallIntegerField(default=0)
    confirmed_at = models.DateTimeField(null=True, blank=True)
    confirmed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="confirmed_employee_profiles",
    )
    profile_picture_key = models.CharField(max_length=500, blank=True, default="")
    profile_picture_thumbnail_key = models.CharField(
        max_length=500, blank=True, default=""
    )
    profile_picture_mime_type = models.CharField(max_length=100, blank=True, default="")
    profile_picture_size_bytes = models.PositiveBigIntegerField(null=True, blank=True)
    profile_picture_sha256 = models.CharField(max_length=64, blank=True, default="")
    profile_picture_updated_at = models.DateTimeField(null=True, blank=True)
    profile_version = models.PositiveIntegerField(default=0)

    class Meta:
        db_table = "employees_employee_profile"
        indexes = [
            # Composite: discovery eligibility predicate (visibility + job_status).
            models.Index(
                fields=["visibility", "job_status"],
                name="ep_visibility_job_status",
            ),
            # Composite: discovery category/subcategory filter within a
            # visibility bucket; covers visibility, category_id, subcategory_id.
            models.Index(
                fields=["visibility", "category_id", "subcategory_id"],
                name="ep_visibility_cat_sub",
            ),
            # Single-column discovery filter / ordering columns.
            models.Index(
                fields=["category_id"],
                name="ep_category_id",
            ),
            models.Index(
                fields=["subcategory_id"],
                name="ep_subcategory_id",
            ),
            models.Index(
                fields=["city"],
                name="ep_city",
            ),
            models.Index(
                fields=["user_id"],
                name="ep_user_id",
            ),
            models.Index(
                fields=["created_at"],
                name="ep_created_at",
            ),
        ]
        permissions = [
            ("view_employees", "Can view employee records"),
            ("manage_employees", "Can edit/deactivate employee accounts"),
        ]
        constraints = [
            models.CheckConstraint(
                condition=(
                    Q(expected_salary_paise__isnull=True)
                    | Q(expected_salary_paise__gt=0)
                ),
                name="employees_employeeprofile_salary_valid",
            ),
        ]

    def clean(self):
        if self.user_id and self.user.role != self.user.Role.EMPLOYEE:
            raise ValidationError(
                "EmployeeProfile can only be attached to an employee user."
            )

    def __str__(self):
        return f"Employee: {self.user.full_name} ({self.user.email})"


class EmployeeSkill(TimeStampedModel):
    class Source(models.TextChoices):
        ML = "ml", "ML"
        MANUAL = "manual", "Manual"
        ADMIN = "admin", "Admin"

    employee = models.ForeignKey(
        "EmployeeProfile",
        on_delete=models.CASCADE,
        related_name="employee_skills",
    )
    skill = models.ForeignKey(
        "catalog.Skill",
        on_delete=models.PROTECT,
        related_name="employee_skills",
    )
    source = models.CharField(
        max_length=10,
        choices=Source.choices,
        default=Source.MANUAL,
    )
    confirmed = models.BooleanField(default=False)

    class Meta:
        db_table = "employees_employeeskill"
        constraints = [
            models.UniqueConstraint(
                fields=["employee", "skill"],
                name="employees_employeeskill_employee_skill_uniq",
            ),
        ]

    def __str__(self):
        return f"{self.employee_id} - {self.skill_id}"


class Experience(TimeStampedModel):
    employee = models.ForeignKey(
        "EmployeeProfile",
        on_delete=models.CASCADE,
        related_name="experiences",
    )
    title = models.CharField(max_length=200)
    company = models.CharField(max_length=200)
    start_date = models.DateField()
    end_date = models.DateField(null=True, blank=True)
    is_current = models.BooleanField(default=False)
    description = models.TextField(blank=True)

    class Meta:
        db_table = "employees_experience"

    def __str__(self):
        return f"{self.title} at {self.company}"


class Education(TimeStampedModel):
    employee = models.ForeignKey(
        "EmployeeProfile",
        on_delete=models.CASCADE,
        related_name="educations",
    )
    institution = models.CharField(max_length=200)
    degree = models.CharField(max_length=200)
    field_of_study = models.CharField(max_length=200, blank=True)
    start_date = models.DateField(null=True, blank=True)
    end_date = models.DateField(null=True, blank=True)
    grade = models.CharField(max_length=50, blank=True)

    class Meta:
        db_table = "employees_education"

    def __str__(self):
        return f"{self.degree} - {self.institution}"


class EmployeeCV(TimeStampedModel):
    class Kind(models.TextChoices):
        UPLOADED = "uploaded", "Uploaded"
        GENERATED = "generated", "Generated"

    class GenerationStatus(models.TextChoices):
        NOT_APPLICABLE = "not_applicable", "Not applicable"
        QUEUED = "queued", "Queued"
        GENERATING = "generating", "Generating"
        READY = "ready", "Ready"
        FAILED = "failed", "Failed"

    class ExtractionStatus(models.TextChoices):
        NOT_APPLICABLE = "not_applicable", "Not applicable"
        QUEUED = "queued", "Queued"
        PROCESSING = "processing", "Processing"
        EXTRACTED = "extracted", "Extracted"
        FAILED = "failed", "Failed"
        CONFIRMED = "confirmed", "Confirmed"

    employee = models.ForeignKey(
        "EmployeeProfile",
        on_delete=models.CASCADE,
        related_name="cvs",
    )
    version = models.PositiveIntegerField()
    s3_key = models.CharField(max_length=500)
    original_filename = models.CharField(max_length=255)
    mime_type = models.CharField(max_length=100)
    size_bytes = models.PositiveBigIntegerField()
    sha256 = models.CharField(max_length=64)
    is_current = models.BooleanField(default=False)
    extraction_status = models.CharField(
        max_length=20,
        choices=ExtractionStatus.choices,
        default=ExtractionStatus.QUEUED,
    )
    extracted_fields = models.JSONField(default=dict, blank=True)
    suggested_category = models.ForeignKey(
        "catalog.Subcategory",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="suggested_cvs",
    )
    ml_suggested_category = models.ForeignKey(
        "catalog.Subcategory",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="ml_suggested_cvs",
    )
    confidence = models.FloatField(null=True, blank=True)
    ml_model_version = models.CharField(max_length=100, null=True, blank=True)
    uploaded_at = models.DateTimeField(auto_now_add=True)
    validated_at = models.DateTimeField(null=True, blank=True)
    error_code = models.CharField(max_length=50, blank=True)
    kind = models.CharField(
        max_length=20,
        choices=Kind.choices,
        default=Kind.UPLOADED,
    )
    generation_status = models.CharField(
        max_length=20,
        choices=GenerationStatus.choices,
        default=GenerationStatus.NOT_APPLICABLE,
    )
    template_name = models.CharField(max_length=100, blank=True, default="")
    template_version = models.CharField(max_length=50, blank=True, default="")
    generated_at = models.DateTimeField(null=True, blank=True)
    source_cv = models.ForeignKey(
        "self",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="generated_versions",
    )
    source_deleted_at = models.DateTimeField(null=True, blank=True)
    profile_version = models.PositiveIntegerField(null=True, blank=True)

    class Meta:
        db_table = "employees_employeecv"
        constraints = [
            models.UniqueConstraint(
                fields=["employee", "kind"],
                condition=Q(is_current=True),
                name="employees_employeecv_one_current_per_kind_uniq",
            ),
            models.UniqueConstraint(
                fields=["employee", "version"],
                name="employees_employeecv_employee_version_uniq",
            ),
            models.CheckConstraint(
                condition=(Q(is_current=False) | Q(validated_at__isnull=False)),
                name="employees_employeecv_current_requires_validated",
            ),
            models.CheckConstraint(
                condition=Q(
                    extraction_status__in=[
                        "not_applicable",
                        "queued",
                        "processing",
                        "extracted",
                        "failed",
                        "confirmed",
                    ]
                ),
                name="employees_employeecv_extraction_status_valid",
            ),
            models.CheckConstraint(
                condition=Q(kind__in=["uploaded", "generated"]),
                name="employees_employeecv_kind_valid",
            ),
            models.CheckConstraint(
                condition=Q(
                    generation_status__in=[
                        "not_applicable",
                        "queued",
                        "generating",
                        "ready",
                        "failed",
                    ]
                ),
                name="employees_employeecv_generation_status_valid",
            ),
        ]

    def __str__(self):
        return f"CV v{self.version} for {self.employee_id}"
