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
        permissions = [
            ("manage_categories", "Can manage categories, subcategories, skills"),
        ]
        constraints = [
            models.CheckConstraint(
                condition=~models.Q(name=""),
                name="catalog_category_name_non_blank",
            ),
        ]

    def clean(self):
        _check_name(self.name)


def deactivate_subcategories_on_category_delete(collector, field, sub_objs, using=None):
    """on_delete for ``Subcategory.category``.

    Deleting a Category deactivates (not deletes) the Subcategory rows
    that referenced it, and severs their ``category`` FK (set to ``None``).
    Deactivated subcategories survive as history with ``is_active=False``.
    """
    for sub in sub_objs:
        sub.is_active = False
        sub.category = None
    for sub in sub_objs:
        sub.save(update_fields=["is_active", "category"])


class Subcategory(TimeStampedModel):
    name = models.CharField(max_length=150)
    slug = models.SlugField(unique=True)
    is_active = models.BooleanField(default=True)
    category = models.ForeignKey(
        Category,
        null=True,
        blank=True,
        on_delete=deactivate_subcategories_on_category_delete,
        related_name="subcategories",
    )

    class Meta:
        ordering = ["name"]
        db_table = "catalog_subcategory"
        constraints = [
            models.CheckConstraint(
                condition=~models.Q(name=""),
                name="catalog_subcategory_name_non_blank",
            ),
        ]

    def clean(self):
        _check_name(self.name)


class Skill(TimeStampedModel):
    name = models.CharField(max_length=150)
    slug = models.SlugField(unique=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["name"]
        db_table = "catalog_skill"
        constraints = [
            models.CheckConstraint(
                condition=~models.Q(name=""),
                name="catalog_skill_name_non_blank",
            ),
        ]

    def clean(self):
        _check_name(self.name)
