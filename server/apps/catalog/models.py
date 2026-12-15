from django.core.exceptions import ValidationError
from django.db import models

from apps.core.models import TimeStampedModel


def _check_name(name: str):
    """Reject whitespace-only names (the one case field validation misses).

    Empty names/slugs are already rejected by field validation
    (``blank=False``), so duplicating those checks here would only produce
    confusing double messages from ``full_clean()``.
    """
    if name and not name.strip():
        raise ValidationError({"name": "Name cannot be blank."})


class Category(TimeStampedModel):
    name = models.CharField(max_length=150)
    slug = models.SlugField(unique=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["name"]
        db_table = "catalog_category"

    def clean(self):
        _check_name(self.name)


class Subcategory(TimeStampedModel):
    name = models.CharField(max_length=150)
    slug = models.SlugField(unique=True)
    is_active = models.BooleanField(default=True)
    category = models.ForeignKey(
        Category,
        on_delete=models.CASCADE,
        related_name="subcategories",
    )

    class Meta:
        ordering = ["name"]
        db_table = "catalog_subcategory"

    def clean(self):
        _check_name(self.name)


class Skill(TimeStampedModel):
    name = models.CharField(max_length=150)
    slug = models.SlugField(unique=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["name"]
        db_table = "catalog_skill"

    def clean(self):
        _check_name(self.name)
