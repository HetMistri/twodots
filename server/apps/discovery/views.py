"""Discovery API views: candidate previews, employer cart, CV download.

All views require an authenticated employer (``IsEmployer``). Service layer
raises :class:`apps.core.exceptions.TwodotsError` subclasses, which the custom
exception handler renders in the standard error envelope.
"""

import logging

from django.db.models import Exists, OuterRef, Q
from django.utils import timezone
from rest_framework import status
from rest_framework.response import Response

from apps.core.exceptions import NotFoundError, ValidationError
from apps.core.pagination import TwodotsPagination
from apps.core.permissions import IsEmployer
from apps.core.storage import generate_presigned_download_url
from apps.core.views import TwodotsAPIView
from apps.discovery.models import CartItem
from apps.discovery.serializers import (
    CartItemSerializer,
    CartSerializer,
    EmployeePreviewSerializer,
)
from apps.discovery.services import (
    add_to_cart,
    authorize_download,
    get_cart,
    get_current_cv,
    record_cv_download,
    remove_from_cart,
)
from apps.employees.models import EmployeeProfile
from apps.pricing.models import ProfilePrice
from apps.pricing.services import PriceUnavailable, resolve_price

logger = logging.getLogger("twodots.discovery.views")


# Visibility / eligibility semantics for employer discovery.
#
# OQ-003 is now resolved: visibility decides discoverability, and contact/CV
# protection remains always purchase-gated (BR-EMP-006 / BR-EMP-007).
# Discovery eligibility invariant: only profiles with visibility=public AND
# job_status != not_looking are exposed in ordinary employer discovery. Private
# profiles and not-looking profiles never leak into discovery, neither through
# the list nor through direct-ID access (404, not 403).
#
# NOTE: the ``visibility`` model default remains PRIVATE (opt-in
# discoverability) per BUSINESS_RULES:995; that default is a business rule and
# is not changed here. Only public visibility gates discoverability; job_status
# values other than not_looking remain eligible.
def _discoverable_queryset():
    """Base queryset for profiles eligible for ordinary employer discovery.

    Default-deny predicate applied on top of any per-view filter: active user,
    explicit ``public`` visibility, and job_status != not_looking. Incomplete
    profiles (no confirmed category/subcategory) are excluded because they
    cannot be presented or priced.
    """
    return (
        EmployeeProfile.objects.filter(
            user__is_active=True,
            visibility=EmployeeProfile.Visibility.PUBLIC,
        )
        .exclude(
            job_status=EmployeeProfile.JobStatus.NOT_LOOKING,
        )
        .filter(
            category__isnull=False,
            subcategory__isnull=False,
        )
    )


class CandidateListView(TwodotsAPIView):
    """GET /discovery/candidates - list discoverable employee profiles.

    Only publicly visible, still-seeking candidates appear (see
    ``_discoverable_queryset``). Private, hidden and not-looking profiles are
    excluded so they never leak into discovery results.
    """

    permission_classes = [IsEmployer]

    def get(self, request):
        qs = self.get_queryset()
        paginator = TwodotsPagination()
        page = paginator.paginate_queryset(qs, request)
        if page is not None:
            ser = EmployeePreviewSerializer(page, many=True)
            return paginator.get_paginated_response(ser.data)
        ser = EmployeePreviewSerializer(qs, many=True)
        return Response(ser.data)

    def get_queryset(self):
        qs = (
            _discoverable_queryset()
            .select_related("user", "category", "subcategory")
            .prefetch_related("skills")
        )

        keyword = self.request.query_params.get("keyword")
        if keyword:
            qs = qs.filter(
                Q(headline__icontains=keyword) | Q(skills__name__icontains=keyword)
            ).distinct()

        category = self.request.query_params.get("category")
        if category:
            qs = qs.filter(category_id=category)

        subcategory = self.request.query_params.get("subcategory")
        if subcategory:
            qs = qs.filter(subcategory_id=subcategory)

        city = self.request.query_params.get("city")
        if city:
            qs = qs.filter(city__icontains=city)

        experience_months = self.request.query_params.get("experience_months")
        if experience_months:
            qs = qs.filter(experience_months=experience_months)

        # Only profiles with a resolvable active price (subcategory-first, then
        # category fallback, effective now).
        now = timezone.now()
        subcategory_price = ProfilePrice.objects.filter(
            scope_type="subcategory",
            is_active=True,
            effective_from__lte=now,
            subcategory_id=OuterRef("subcategory_id"),
        )
        category_price = ProfilePrice.objects.filter(
            scope_type="category",
            is_active=True,
            effective_from__lte=now,
            category_id=OuterRef("category_id"),
        )
        qs = qs.filter(Exists(subcategory_price) | Exists(category_price))

        return qs.order_by("-created_at")


class CandidatePreviewView(TwodotsAPIView):
    """GET /discovery/candidates/<employee_id>/preview - full preview for one
    employee.

    Returns 404 (never 403) when the profile is not publicly discoverable:
    private, not-looking, or lacking a resolvable price. The response body
    stays on the ``EmployeePreviewSerializer`` whitelist; no protected PII is
    serialized.
    """

    permission_classes = [IsEmployer]

    def get(self, request, employee_id):
        try:
            employee = (
                _discoverable_queryset()
                .select_related("user", "category", "subcategory")
                .prefetch_related("skills")
                .get(pk=employee_id)
            )
        except EmployeeProfile.DoesNotExist:
            raise NotFoundError("Employee not found or not discoverable.")

        try:
            price = resolve_price(
                category_id=employee.category_id,
                subcategory_id=employee.subcategory_id,
            )
        except PriceUnavailable:
            raise NotFoundError("Employee profile is not purchasable.")
        employee._resolved_price_paise = price.price_paise

        ser = EmployeePreviewSerializer(employee)
        return Response(ser.data)


class CartView(TwodotsAPIView):
    """GET /discovery/cart - the caller's cart with items and total."""

    permission_classes = [IsEmployer]

    def get(self, request):
        cart = get_cart(employer=request.user)
        if cart is None:
            return Response(
                {"id": None, "items": [], "total_paise": 0, "currency": "INR"}
            )
        ser = CartSerializer(cart)
        return Response(ser.data)


class CartItemAddView(TwodotsAPIView):
    """POST /discovery/cart/items - add an employee to the cart.

    Body: ``{"employee_id": int}``.
    """

    permission_classes = [IsEmployer]

    def post(self, request):
        employee_id = (request.data or {}).get("employee_id")
        try:
            employee_id = int(employee_id)
        except (TypeError, ValueError):
            raise ValidationError(
                "employee_id is required and must be an integer.",
                fields={"employee_id": "Required."},
            )

        already = CartItem.objects.filter(
            cart__employer=request.user, employee_id=employee_id
        ).exists()

        cart_item = add_to_cart(employer=request.user, employee_id=employee_id)
        ser = CartItemSerializer(cart_item)

        if already:
            return Response(ser.data, status=status.HTTP_200_OK)
        return Response(ser.data, status=status.HTTP_201_CREATED)


class CartItemRemoveView(TwodotsAPIView):
    """DELETE /discovery/cart/items/<pk> - remove a cart item."""

    permission_classes = [IsEmployer]

    def delete(self, request, pk):
        remove_from_cart(employer=request.user, cart_item_id=pk)
        return Response(status=status.HTTP_204_NO_CONTENT)


class CVDownloadView(TwodotsAPIView):
    """POST /discovery/candidates/<employee_id>/cv/download - authorize and
    record a CV download, returning a presigned download URL."""

    permission_classes = [IsEmployer]

    EXPIRES_IN = 3600

    def post(self, request, employee_id):
        try:
            employee = _discoverable_queryset().get(pk=employee_id)
        except EmployeeProfile.DoesNotExist:
            # 404 (not 403) for private/hidden or not-looking employees, so
            # direct-ID access neither reveals the profile nor its entitlements.
            raise NotFoundError("Employee not found or not discoverable.")

        # Reject profiles that are no longer purchasable (no resolvable price)
        # before any entitlement check, consistent with CandidatePreviewView.
        try:
            resolve_price(
                category_id=employee.category_id,
                subcategory_id=employee.subcategory_id,
            )
        except PriceUnavailable:
            raise NotFoundError("Employee profile is not purchasable.")

        # authorize_download raises NotFoundError (404 / code=not_found) when the
        # employer has no active entitlement for this employee. This check is
        # deliberately unchanged: an active entitlement remains required to
        # receive a CV URL, and no entitlement is implied by visibility. The
        # 404 (rather than 403) avoids disclosing profile/entitlement existence.
        entitlement = authorize_download(employer=request.user, employee=employee)

        cv = get_current_cv(employee=employee)
        if cv is None:
            raise NotFoundError("No current CV available for download.")

        download = record_cv_download(
            employer=request.user, employee=employee, cv=cv, entitlement=entitlement
        )

        download_url = generate_presigned_download_url(
            key=cv.s3_key, filename=cv.original_filename
        )

        return Response(
            {
                "download_url": download_url,
                "cv_version": download.cv_version,
                "expires_in": self.EXPIRES_IN,
            }
        )
