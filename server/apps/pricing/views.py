"""Profile price views (P1-P5).

Conventions mirror ``apps.accounts.views`` and ``apps.catalog.views``:
- P1 List (all versions): IsAuthenticated, paginated with TwodotsPagination,
  optional scope/category/subcategory/is_active filters.
- P2 Create: IsAuthenticated + manage_profile_prices; version assigned by the
  service; changed_by = request.user.
- Read-only detail (GET): IsAuthenticated.
- P3 Retire-only PATCH: only is_active may toggle; other fields -> 400
  immutable_field; setting true -> 409 use_new_version.
- P4 DELETE: 405 price_immutable (hard delete not supported).
- P5 Resolve preview: GET /pricing/resolve?category=&subcategory=&at=,
  manage_profile_prices; 409 price_unavailable when nothing resolvable.

Errors use the TwodotsError family (DRF envelope via
apps.core.exceptions.custom_exception_handler). Writes are audited via
record_audit (pricing.price.created, pricing.price.retired).
"""

from django.db import IntegrityError, transaction
from django.utils import timezone
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.viewsets import GenericViewSet

from apps.core.audit import record_audit
from apps.core.exceptions import (
    ConflictError,
    NotFoundError,
    TwodotsError,
    ValidationError,
)
from apps.core.permissions import HasNamedPermission
from apps.core.views import TwodotsAPIView
from apps.pricing.models import ProfilePrice
from apps.pricing.serializers import (
    ProfilePriceCreateSerializer,
    ProfilePriceResolveQuerySerializer,
    ProfilePriceResolveSerializer,
    ProfilePriceSerializer,
    ProfilePriceUpdateSerializer,
)
from apps.pricing.services import (
    create_price_version,
    resolve_price,
    resolve_price_for_employee,
    retire_price,
)


def _get_object_or_404(model, pk):
    try:
        return model.objects.get(pk=pk)
    except model.DoesNotExist:
        raise NotFoundError(f"{model.__name__} not found")


class ProfilePriceViewSet(GenericViewSet):
    required_permission = "manage_profile_prices"
    http_method_names = ["get", "post", "patch", "delete", "head", "options"]

    def get_permissions(self):
        if self.action == "list":
            return [IsAuthenticated()]
        return [IsAuthenticated(), HasNamedPermission()]

    def list(self, request):
        qs = (
            ProfilePrice.objects.select_related(
                "category", "subcategory", "subcategory__category", "changed_by"
            )
            .all()
            .order_by("-effective_from", "-version", "-id")
        )
        scope_type = request.query_params.get("scope_type")
        if scope_type in ("category", "subcategory"):
            qs = qs.filter(scope_type=scope_type)
        category_raw = request.query_params.get("category")
        if category_raw is not None:
            try:
                qs = qs.filter(category_id=int(category_raw))
            except (TypeError, ValueError):
                raise ValidationError(
                    "Invalid category id.",
                    fields={"category": "Must be an integer."},
                )
        subcategory_raw = request.query_params.get("subcategory")
        if subcategory_raw is not None:
            try:
                qs = qs.filter(subcategory_id=int(subcategory_raw))
            except (TypeError, ValueError):
                raise ValidationError(
                    "Invalid subcategory id.",
                    fields={"subcategory": "Must be an integer."},
                )
        is_active_raw = request.query_params.get("is_active")
        if is_active_raw is not None:
            qs = qs.filter(is_active=is_active_raw.lower() == "true")
        page = self.paginate_queryset(qs)
        if page is not None:
            ser = ProfilePriceSerializer(page, many=True, context={"request": request})
            return self.get_paginated_response(ser.data)
        ser = ProfilePriceSerializer(qs, many=True, context={"request": request})
        return Response(ser.data)

    def retrieve(self, request, pk=None):
        price = _get_object_or_404(ProfilePrice, pk)
        return Response(ProfilePriceSerializer(price).data)

    def create(self, request):
        ser = ProfilePriceCreateSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        data = ser.validated_data
        try:
            with transaction.atomic():
                price = create_price_version(
                    scope_type=data["scope_type"],
                    category=data.get("category"),
                    subcategory=data.get("subcategory"),
                    price_paise=data["price_paise"],
                    effective_from=data["effective_from"],
                    changed_by=request.user,
                )
                record_audit(
                    actor=request.user,
                    action="pricing.price.created",
                    target_type="price",
                    target_id=price.id,
                    metadata={
                        "scope_type": price.scope_type,
                        "category_id": price.category_id,
                        "subcategory_id": price.subcategory_id,
                        "version": price.version,
                        "price_paise": price.price_paise,
                        "effective_from": price.effective_from.isoformat(),
                    },
                    fail_closed=True,
                )
        except IntegrityError:
            raise ConflictError(
                "A profile price with this scope and version or effective date "
                "already exists.",
                code="duplicate_price",
            )
        return Response(
            ProfilePriceSerializer(price).data, status=status.HTTP_201_CREATED
        )

    def partial_update(self, request, pk=None):
        price = _get_object_or_404(ProfilePrice, pk)
        ser = ProfilePriceUpdateSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        data = ser.validated_data
        if data["is_active"] is True:
            raise ConflictError(
                "Reactivating a retired price is not supported. "
                "Create a new version instead.",
                code="use_new_version",
            )
        if not price.is_active:
            # Already retired: idempotent, no new audit row.
            return Response(ProfilePriceSerializer(price).data)
        with transaction.atomic():
            price = retire_price(price=price)
            record_audit(
                actor=request.user,
                action="pricing.price.retired",
                target_type="price",
                target_id=price.id,
                metadata={
                    "scope_type": price.scope_type,
                    "category_id": price.category_id,
                    "subcategory_id": price.subcategory_id,
                    "version": price.version,
                    "price_paise": price.price_paise,
                },
                fail_closed=True,
            )
        return Response(ProfilePriceSerializer(price).data)

    def destroy(self, request, pk=None):
        # Hard delete not supported: retire via is_active=false on PATCH.
        _get_object_or_404(ProfilePrice, pk)
        raise TwodotsError(
            "Profile price hard-delete is not supported. "
            "Retire the price by setting is_active=false via PATCH.",
            code="price_immutable",
            status_code=status.HTTP_405_METHOD_NOT_ALLOWED,
        )


class PriceResolveView(TwodotsAPIView):
    """Admin price-resolution preview (P5).

    GET /api/v1/pricing/resolve?category=<id>&subcategory=<id>&at=<iso>

    Subcategory-first precedence, then category fallback; 409
    price_unavailable when nothing resolvable. Not the employee-scoped
    /pricing/resolve/{employee_id}/ (Phase 3).
    """

    permission_classes = [IsAuthenticated, HasNamedPermission]
    required_permission = "manage_profile_prices"

    def get(self, request):
        ser = ProfilePriceResolveQuerySerializer(data=request.query_params)
        ser.is_valid(raise_exception=True)
        category = ser.validated_data.get("category")
        subcategory = ser.validated_data.get("subcategory")
        at = ser.validated_data.get("at") or timezone.now()
        price = resolve_price(
            category_id=category.id if category is not None else None,
            subcategory_id=subcategory.id if subcategory is not None else None,
            at=at,
        )
        return Response(
            ProfilePriceResolveSerializer(price).data, status=status.HTTP_200_OK
        )


class EmployeePriceResolveView(TwodotsAPIView):
    """Employee-scoped price resolution (Phase 2).

    GET /api/v1/pricing/resolve/{employee_id}/

    Resolves the active price for an employee's confirmed active
    category/subcategory (subcategory precedence, category fallback).
    Requires authentication: unauthenticated callers receive 401.
    The response contains no PII (price, scope labels and money only).
    """

    permission_classes = [IsAuthenticated]

    def get(self, request, employee_id):
        price = resolve_price_for_employee(employee_id=employee_id)
        return Response(
            ProfilePriceResolveSerializer(price).data, status=status.HTTP_200_OK
        )
