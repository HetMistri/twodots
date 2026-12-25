"""Pricing service layer: profile price creation, retirement, and resolution.

Pure business logic for :model:`pricing.ProfilePrice`. Views translate service
outcomes into HTTP responses; the service raises
:class:`apps.core.exceptions.TwodotsError` subclasses so the DRF exception
handler emits the standard envelope.

Price resolution is synchronous and reads only
:model:`pricing.ProfilePrice`. There is no
:model:`employees.EmployeeProfile` dependency in Phase 2 — callers pass an
explicit category and/or subcategory id.
"""

from django.db import models, transaction
from django.utils import timezone

from apps.core.exceptions import ConflictError
from apps.pricing.models import ProfilePrice


class PriceUnavailable(ConflictError):
    """Raised when no active, effective price can be resolved for a scope.

    HTTP 409 ``price_unavailable`` distinguishes "profile exists but is not
    purchasable" from "not found" (BR-CAT-006).
    """

    def __init__(self, message="No active price is resolvable for the given scope."):
        super().__init__(message, code="price_unavailable")


def resolve_price(*, category_id=None, subcategory_id=None, at=None):
    """Resolve the active price for a scope.

    Precedence: subcategory price first, then category fallback (OBR-022,
    BR-CAT-007). Only prices with ``is_active=True`` and
    ``effective_from <= at`` are eligible. Within a scope, the latest
    effective (and highest version) price wins.

    Returns the resolved :model:`pricing.ProfilePrice`, or raises
    :class:`PriceUnavailable` (409) when none is resolvable.
    """
    now = at or timezone.now()

    def eligible(scope_type, category_id, subcategory_id):
        return ProfilePrice.objects.filter(
            scope_type=scope_type,
            is_active=True,
            effective_from__lte=now,
            category_id=category_id,
            subcategory_id=subcategory_id,
        ).order_by("-effective_from", "-version")

    # Subcategory-first precedence.
    if subcategory_id is not None:
        price = eligible("subcategory", None, subcategory_id).first()
        if price is not None:
            return price

    # Category fallback.
    if category_id is not None:
        price = eligible("category", category_id, None).first()
        if price is not None:
            return price

    raise PriceUnavailable()


def create_price_version(
    *,
    scope_type,
    category,
    subcategory,
    price_paise,
    effective_from,
    changed_by,
):
    """Create a new price version for a scope.

    ``version`` is assigned by the service as ``max(version) + 1`` for the
    scope. ``effective_from`` may be in the future. Duplicate
    (scope, version) or (scope, effective_from) is surfaced as a 409: a
    pre-check gives a clear message, and the database unique constraints
    backstop concurrent creation (the caller/view converts
    ``IntegrityError`` to 409).

    Returns the created :model:`pricing.ProfilePrice`.
    """
    scope_filters = {
        "scope_type": scope_type,
        "category_id": category.id if category is not None else None,
        "subcategory_id": subcategory.id if subcategory is not None else None,
    }

    max_version = (
        ProfilePrice.objects.filter(**scope_filters).aggregate(models.Max("version"))[
            "version__max"
        ]
        or 0
    )
    version = max_version + 1

    if ProfilePrice.objects.filter(**scope_filters, version=version).exists():
        raise ConflictError(
            "A profile price with this scope and version already exists.",
            code="duplicate_version",
        )
    if ProfilePrice.objects.filter(
        **scope_filters, effective_from=effective_from
    ).exists():
        raise ConflictError(
            "A profile price with this scope and effective date already exists.",
            code="duplicate_effective_from",
        )

    price = ProfilePrice(
        scope_type=scope_type,
        category=category,
        subcategory=subcategory,
        price_paise=price_paise,
        currency="INR",
        effective_from=effective_from,
        is_active=True,
        version=version,
        changed_by=changed_by,
    )
    with transaction.atomic():
        price.save()
    return price


def retire_price(*, price):
    """Retire a price by setting ``is_active=False``.

    Idempotent: returns the price whether or not it was already retired. The
    caller decides whether to audit based on the prior ``is_active`` value.
    """
    price.is_active = False
    price.save(update_fields=["is_active"])
    return price
