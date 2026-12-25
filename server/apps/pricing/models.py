from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import F, Q, Value
from django.db.models.functions import Coalesce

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
        on_delete=models.PROTECT,
        related_name="prices",
    )
    subcategory = models.ForeignKey(
        "catalog.Subcategory",
        null=True,
        blank=True,
        on_delete=models.PROTECT,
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

    # Scope identity columns handled together so a NULL subcategory (category
    # scope) matches another NULL subcategory instead of being treated as
    # distinct (plain SQL NULL semantics would wrongly allow duplicates).
    SCOPE_IDENTITY_ATTNAMES = ("scope_type", "category_id", "subcategory_id")

    # Fields frozen once a price row exists; only ``is_active`` may change
    # (to retire a price). Corrections are published as new rows/versions.
    IMMUTABLE_FIELDS = (
        "price_paise",
        "currency",
        "scope_type",
        "category",
        "subcategory",
        "version",
    )

    class Meta:
        db_table = "pricing_profileprice"
        permissions = [
            ("manage_profile_prices", "Can create/update profile prices"),
        ]
        constraints = [
            models.CheckConstraint(
                condition=Q(scope_type__in=["category", "subcategory"]),
                name="pricing_profileprice_scope_type_valid",
            ),
            models.UniqueConstraint(
                F("scope_type"),
                Coalesce("category_id", Value(0)),
                Coalesce("subcategory_id", Value(0)),
                F("version"),
                name="pricing_profileprice_scope_version_uniq",
                violation_error_message=(
                    "A profile price with this scope and version already exists."
                ),
            ),
            models.UniqueConstraint(
                F("scope_type"),
                Coalesce("category_id", Value(0)),
                Coalesce("subcategory_id", Value(0)),
                F("effective_from"),
                name="pricing_profileprice_scope_effective_from_uniq",
                violation_error_message=(
                    "A profile price with this scope and effective date already exists."
                ),
            ),
            models.CheckConstraint(
                condition=Q(price_paise__gt=0),
                name="pricing_profileprice_price_positive",
            ),
            models.CheckConstraint(
                condition=Q(currency="INR"),
                name="pricing_profileprice_currency_inr",
            ),
            models.CheckConstraint(
                condition=(
                    Q(scope_type="category")
                    & Q(category__isnull=False)
                    & Q(subcategory__isnull=True)
                )
                | (
                    Q(scope_type="subcategory")
                    & Q(subcategory__isnull=False)
                    & Q(category__isnull=True)
                ),
                name="pricing_profileprice_scope_references",
            ),
        ]

    def clean(self):
        if self.scope_type == "category":
            if self.category is None or self.subcategory is not None:
                raise ValidationError(
                    {
                        "__all__": "A category scope requires a category and no subcategory."
                    }
                )
        elif self.scope_type == "subcategory":
            if self.subcategory is None or self.category is not None:
                raise ValidationError(
                    {
                        "__all__": "A subcategory scope requires a subcategory and no category."
                    }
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

    def save(self, *args, **kwargs):
        if self.pk is not None:
            original = ProfilePrice.objects.values(
                "price_paise",
                "currency",
                "scope_type",
                "category_id",
                "subcategory_id",
                "version",
            ).get(pk=self.pk)
            for attname in (
                "price_paise",
                "currency",
                "scope_type",
                "category_id",
                "subcategory_id",
                "version",
            ):
                current = getattr(self, attname)
                if current != original[attname]:
                    raise ValidationError(
                        {
                            attname: (
                                f"{attname} is immutable once a price row exists; "
                                "publish a new version instead."
                            )
                        }
                    )
        super().save(*args, **kwargs)
