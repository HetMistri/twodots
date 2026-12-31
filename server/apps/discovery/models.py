from django.conf import settings
from django.db import models

from apps.core.models import TimeStampedModel


class Cart(TimeStampedModel):
    """One cart per employer (BR-CART-001)."""

    employer = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="cart",
        limit_choices_to={"role": "employer"},
    )
    # BR-CAT-008: price-change confirmation fields.
    price_confirmation_required = models.BooleanField(
        default=False,
        help_text=(
            "True when a price change was detected and employer confirmation "
            "is required before checkout."
        ),
    )
    confirmation_token = models.CharField(
        max_length=64,
        null=True,
        blank=True,
        unique=True,
        help_text="Single-use token binding a price confirmation to this cart.",
    )
    price_confirmed_at = models.DateTimeField(
        null=True,
        blank=True,
        help_text="When the employer confirmed the revised price; drives confirmation expiry.",
    )
    confirmed_price_paise = models.PositiveBigIntegerField(
        null=True,
        blank=True,
        help_text="The confirmed (revised) cart total in integer paise, INR only.",
    )

    class Meta:
        db_table = "discovery_cart"

    def __str__(self):
        return f"Cart for employer {self.employer_id}"


class CartItem(TimeStampedModel):
    """An item in an employer's cart. No duplicate candidate per cart (BR-CART-003)."""

    cart = models.ForeignKey(
        Cart,
        on_delete=models.PROTECT,
        related_name="items",
    )
    employee = models.ForeignKey(
        "employees.EmployeeProfile",
        on_delete=models.PROTECT,
    )
    profile_price = models.ForeignKey(
        "pricing.ProfilePrice",
        on_delete=models.PROTECT,
        null=True,
    )
    price_version = models.PositiveIntegerField(
        null=True,
        blank=True,
        help_text=(
            "Snapshot of the ProfilePrice.version in effect when the item "
            "was added to the cart; set by the cart/checkout service."
        ),
    )
    unit_price_paise = models.PositiveBigIntegerField()
    currency = models.CharField(max_length=3, default="INR")

    class Meta:
        db_table = "discovery_cartitem"
        constraints = [
            models.UniqueConstraint(
                fields=["cart", "employee"],
                name="discovery_cartitem_cart_employee_uniq",
            ),
        ]

    def __str__(self):
        return f"CartItem cart={self.cart_id} employee={self.employee_id}"


class PurchaseEntitlement(TimeStampedModel):
    """Lifetime purchase entitlement for one employer-employee pair (OBR-021)."""

    employer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="purchases",
        limit_choices_to={"role": "employer"},
    )
    employee = models.ForeignKey(
        "employees.EmployeeProfile",
        on_delete=models.PROTECT,
        related_name="entitlements",
    )
    order_item = models.OneToOneField(
        "payments.OrderItem",
        on_delete=models.PROTECT,
    )
    order = models.ForeignKey(
        "payments.Order",
        on_delete=models.PROTECT,
    )
    payment = models.ForeignKey(
        "payments.Payment",
        on_delete=models.PROTECT,
    )
    price_paise = models.PositiveBigIntegerField()
    status = models.CharField(max_length=20, default="active")

    class Meta:
        db_table = "discovery_purchaseentitlement"
        permissions = [
            ("view_purchases", "Can view platform purchase entitlements"),
        ]
        constraints = [
            models.UniqueConstraint(
                fields=["employer", "employee"],
                name="discovery_purchaseentitlement_employer_employee_uniq",
            ),
            models.UniqueConstraint(
                fields=["order_item"],
                name="discovery_purchaseentitlement_order_item_uniq",
            ),
        ]

    def __str__(self):
        return f"Entitlement employer={self.employer_id} employee={self.employee_id}"


class CVDownload(TimeStampedModel):
    """A CV download recorded against a verified entitlement."""

    employer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="cv_downloads",
        limit_choices_to={"role": "employer"},
    )
    employee = models.ForeignKey(
        "employees.EmployeeProfile",
        on_delete=models.PROTECT,
        related_name="cv_downloads",
    )
    cv = models.ForeignKey(
        "employees.EmployeeCV",
        on_delete=models.PROTECT,
    )
    entitlement = models.ForeignKey(
        PurchaseEntitlement,
        on_delete=models.PROTECT,
    )
    cv_version = models.PositiveIntegerField()

    class Meta:
        db_table = "discovery_cvdownload"
        permissions = [
            ("view_downloads", "Can view platform CV download history"),
        ]

    def __str__(self):
        return f"CVDownload cv={self.cv_id} version={self.cv_version} employer={self.employer_id}"
