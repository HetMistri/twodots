from django.core.exceptions import ValidationError
from django.db import models

from apps.core.models import TimeStampedModel


class ProfilePrice(TimeStampedModel):
    scope_type = models.CharField(
        max_length=20,
        choices=(("category", "Category"), ("subcategory", "Subcategory")),
    )
    category = models.ForeignKey(
        "catalog.Category",
        null=True,
        blank=True,
        on_delete=models.CASCADE,
        related_name="prices",
    )
    subcategory = models.ForeignKey(
        "catalog.Subcategory",
        null=True,
        blank=True,
        on_delete=models.CASCADE,
        related_name="prices",
    )
    price_paise = models.PositiveBigIntegerField()
    currency = models.CharField(max_length=3, default="INR")
    effective_from = models.DateTimeField()
    is_active = models.BooleanField(default=True)
    version = models.PositiveIntegerField(default=1)
    changed_by = models.ForeignKey(
        "accounts.User",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="profile_prices",
    )

    class Meta:
        db_table = "pricing_profileprice"

    def clean(self):
        if self.scope_type == "category":
            if self.category is None or self.subcategory is not None:
                raise ValidationError(
                    {"__all__": "A category scope requires a category and no subcategory."}
                )
        elif self.scope_type == "subcategory":
            if self.subcategory is None or self.category is not None:
                raise ValidationError(
                    {"__all__": "A subcategory scope requires a subcategory and no category."}
                )
        else:
            raise ValidationError({"scope_type": "Invalid scope type."})
        # Field validation already rejects empty/negative values
        # (blank=False, PositiveBigIntegerField); here we only enforce the
        # business rules fields cannot express: price must be > 0, INR only.
        if self.price_paise == 0:
            raise ValidationError({"price_paise": "Price must be a positive integer."})
        if self.currency and self.currency != "INR":
            raise ValidationError({"currency": "Only INR is supported."})
