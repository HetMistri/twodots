"""Discovery service layer: cart, entitlement, and CV download authorization.

Pure business logic for :model:`discovery.Cart`, :model:`discovery.CartItem`,
:model:`discovery.PurchaseEntitlement`, and :model:`discovery.CVDownload`.
Views translate service outcomes into HTTP responses; the service raises
:class:`apps.core.exceptions.TwodotsError` subclasses so the DRF exception
handler emits the standard envelope.

All mutating operations run inside ``transaction.atomic`` and are protected by
a defense-in-depth employer role/is_active check.
"""

from django.db import models, transaction

from apps.core.audit import record_audit
from apps.core.exceptions import ConflictError, NotFoundError, PermissionDeniedError
from apps.discovery.models import Cart, CartItem, CVDownload, PurchaseEntitlement
from apps.employees.models import EmployeeCV, EmployeeProfile
from apps.pricing.services import PriceUnavailable, resolve_price


def _require_employer(employer):
    """Defense-in-depth: ensure the actor is an active employer user."""
    from apps.accounts.models import User

    if (
        employer is None
        or employer.role != User.Role.EMPLOYER
        or not employer.is_active
    ):
        raise PermissionDeniedError("employer_only", code="employer_only")


def resolve_cart_price_snapshot(*, cart_item):
    """Return the current resolved price for a cart item's employee.

    Uses the employee's confirmed category/subcategory. Raises
    :class:`apps.pricing.services.PriceUnavailable` when the employee has no
    confirmed category/subcategory or no active price is resolvable
    (BR-CAT-003/006).
    """
    employee = cart_item.employee
    if not employee.category_id or not employee.subcategory_id:
        raise PriceUnavailable(
            "Employee has no confirmed category/subcategory for price resolution."
        )
    return resolve_price(
        category_id=employee.category_id,
        subcategory_id=employee.subcategory_id,
    )


def add_to_cart(*, employer, employee_id):
    """Add an employee profile to the employer's cart.

    Atomic and idempotent (BR-CART-003): returns the existing cart item when
    the employee is already in the cart.
    """
    _require_employer(employer)

    with transaction.atomic():
        cart, _ = Cart.objects.get_or_create(employer=employer)

        try:
            employee = EmployeeProfile.objects.get(pk=employee_id, user__is_active=True)
        except EmployeeProfile.DoesNotExist:
            raise NotFoundError("Employee not found or not discoverable.")

        if not employee.category_id or not employee.subcategory_id:
            raise ConflictError(
                "profile_not_purchasable", code="profile_not_purchasable"
            )

        try:
            price = resolve_price(
                category_id=employee.category_id,
                subcategory_id=employee.subcategory_id,
            )
        except PriceUnavailable:
            raise ConflictError(
                "profile_not_purchasable", code="profile_not_purchasable"
            )

        if PurchaseEntitlement.objects.filter(
            employer=employer, employee=employee
        ).exists():
            raise ConflictError("already_purchased", code="already_purchased")

        existing = CartItem.objects.filter(cart=cart, employee=employee).first()
        if existing is not None:
            return existing

        cart_item = CartItem.objects.create(
            cart=cart,
            employee=employee,
            profile_price=price,
            price_version=price.version,
            unit_price_paise=price.price_paise,
            currency=price.currency,
        )
        record_audit(
            actor=employer,
            action="cart.item_added",
            target_type="cartitem",
            target_id=cart_item.id,
            metadata={
                "employee_id": employee.id,
                "price_paise": price.price_paise,
                "currency": price.currency,
            },
        )
        return cart_item


def remove_from_cart(*, employer, cart_item_id):
    """Remove a cart item. Only the owning employer may remove."""
    _require_employer(employer)

    with transaction.atomic():
        try:
            cart_item = CartItem.objects.get(id=cart_item_id, cart__employer=employer)
        except CartItem.DoesNotExist:
            raise NotFoundError("Cart item not found.")

        target_id = cart_item.id
        cart_item.delete()
        record_audit(
            actor=employer,
            action="cart.item_removed",
            target_type="cartitem",
            target_id=target_id,
            metadata={},
        )


def get_cart(*, employer):
    """Return the employer's Cart with items, or None if no cart exists."""
    _require_employer(employer)
    return (
        Cart.objects.filter(employer=employer)
        .prefetch_related("items__employee", "items__profile_price")
        .first()
    )


def cart_total(*, employer):
    """Return total paise of all cart items, or 0 for an empty/missing cart."""
    _require_employer(employer)
    cart = Cart.objects.filter(employer=employer).first()
    if cart is None:
        return 0
    return cart.items.aggregate(total=models.Sum("unit_price_paise"))["total"] or 0


def create_entitlement(*, employer, employee, order_item, order, payment, price_paise):
    """Create a PurchaseEntitlement.

    Atomic and idempotent (lifetime access, OBR-021): returns the existing
    entitlement for (employer, employee) without creating a duplicate.
    """
    _require_employer(employer)

    with transaction.atomic():
        entitlement, created = PurchaseEntitlement.objects.get_or_create(
            employer=employer,
            employee=employee,
            defaults={
                "order_item": order_item,
                "order": order,
                "payment": payment,
                "price_paise": price_paise,
                "status": "active",
            },
        )
        if not created:
            # Verify the existing entitlement matches the supplied order.
            if entitlement.order_id != getattr(order, "id", None):
                from apps.core.exceptions import ConflictError

                raise ConflictError(
                    "entitlement_order_mismatch", code="entitlement_order_mismatch"
                )
        if created:
            record_audit(
                actor=employer,
                action="purchase.entitlement_created",
                target_type="purchaseentitlement",
                target_id=entitlement.id,
                metadata={
                    "employee_id": employee.id,
                    "price_paise": price_paise,
                },
            )
        return entitlement


def has_entitlement(*, employer, employee):
    """Return True if an active PurchaseEntitlement exists for (employer, employee)."""
    _require_employer(employer)
    return PurchaseEntitlement.objects.filter(
        employer=employer, employee=employee, status="active"
    ).exists()


def authorize_download(*, employer, employee):
    """Verify the employer has an active entitlement; return it or raise 404.

    Missing/non-active entitlements are indistinguishable from a nonexistent or
    non-discoverable employee: the caller receives 404 (not 403) so the endpoint
    cannot confirm the profile or entitlement exists (OQ-003 / no-leakage
    contract). The is_active/employer gate in _require_employer still runs
    first, so deactivated users are blocked earlier with 401/403.
    """
    _require_employer(employer)

    entitlement = PurchaseEntitlement.objects.filter(
        employer=employer, employee=employee, status="active"
    ).first()
    if entitlement is None:
        raise NotFoundError("Active entitlement required.")
    return entitlement


def record_cv_download(*, employer, employee, cv, entitlement):
    """Create a CVDownload record against a verified entitlement."""
    _require_employer(employer)

    with transaction.atomic():
        download = CVDownload.objects.create(
            employer=employer,
            employee=employee,
            cv=cv,
            entitlement=entitlement,
            cv_version=cv.version,
        )
        record_audit(
            actor=employer,
            action="cv.downloaded",
            target_type="cvdownload",
            target_id=download.id,
            metadata={
                "cv_id": cv.id,
                "cv_version": cv.version,
                "employee_id": employee.id,
            },
        )
        return download


def get_current_cv(*, employee):
    """Return the employee's current READY generated CV, or None.

    Uploaded CVs are source material only and are never downloadable by
    employers. Returns None when no generated CV is current and READY.
    """
    return EmployeeCV.objects.filter(
        employee=employee,
        kind=EmployeeCV.Kind.GENERATED,
        is_current=True,
        generation_status=EmployeeCV.GenerationStatus.READY,
    ).first()
