"""Catalog master-data views (Category, Subcategory, Skill).

Conventions mirror ``apps.accounts.views``:
- Reads (list/retrieve): ``IsAuthenticated`` only, paginated with
  ``TwodotsPagination`` (default 20, max 50). Lists accept ``?is_active=``
  (``true``/``1``/``false``/``0``); absent means active-only (spec C1/S1/Sk1),
  and an invalid value is a 400. Empty PATCH bodies are likewise a 400 with
  no audit entry.
- Writes (create/partial_update): ``IsAuthenticated`` + ``manage_categories``
  via ``HasNamedPermission``; superadmins bypass, subadmins via group grant.
- Writes are audited via ``record_audit``.
- Errors use the ``TwodotsError`` family (DRF envelope via
  ``apps.core.exceptions.custom_exception_handler``).

Category hard-delete is intentionally unsupported (ARCH §6.4): DELETE returns
405 and callers must deactivate via ``is_active=false`` on PATCH instead.

A ``retrieve`` (GET /{id}) read is provided for convenience; it is not part of
the Phase 2 write contract and is read-available to all authenticated roles.
"""

from django.db import IntegrityError, transaction
from django.db.models import Prefetch
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.viewsets import GenericViewSet

from apps.catalog.models import Category, Skill, Subcategory
from apps.catalog.serializers import (
    CategoryCreateSerializer,
    CategorySerializer,
    CategoryUpdateSerializer,
    SkillCreateSerializer,
    SkillSerializer,
    SkillUpdateSerializer,
    SubcategoryCreateSerializer,
    SubcategorySerializer,
    SubcategoryUpdateSerializer,
)
from apps.core.audit import record_audit
from apps.core.exceptions import (
    ConflictError,
    NotFoundError,
    TwodotsError,
    ValidationError,
)
from apps.core.permissions import HasNamedPermission


def _get_object_or_404(model, pk):
    try:
        return model.objects.get(pk=pk)
    except model.DoesNotExist:
        raise NotFoundError(f"{model.__name__} not found")


_TRUE_VALUES = {"true", "1"}
_FALSE_VALUES = {"false", "0"}


def _parse_is_active_filter(request):
    """Parse the ``is_active`` list filter (spec C1/S1/Sk1).

    Absent param defaults to ``True`` (active-only, preserving the spec).
    ``true``/``1`` and ``false``/``0`` (case-insensitive) select the matching
    rows so admins can discover and reactivate inactive ones; any other value
    is a 400 rather than a silent default.
    """
    raw = request.query_params.get("is_active")
    if raw is None:
        return True
    normalized = raw.strip().lower()
    if normalized in _TRUE_VALUES:
        return True
    if normalized in _FALSE_VALUES:
        return False
    raise ValidationError(
        "Invalid is_active value.",
        fields={"is_active": "Must be 'true' or 'false'."},
    )


def _ensure_update_present(data, *, current_slug=None, slug_immutable=False):
    """Reject empty PATCH bodies (400) before any write/audit.

    Mirrors ``PlatformSettingUpdateSerializer`` (at least one field required).
    For subcategory/skill the slug is immutable, so echoing the current slug
    is not a change: a PATCH carrying only that counts as empty. Category
    slugs are mutable, so a same-value slug still counts as a provided field.
    """
    effective = {
        key: value
        for key, value in data.items()
        if not (
            key == "slug"
            and slug_immutable
            and current_slug is not None
            and value == current_slug
        )
    }
    if not effective:
        raise ValidationError(
            "At least one field must be provided for a partial update."
        )


class CategoryViewSet(GenericViewSet):
    required_permission = "manage_categories"
    http_method_names = ["get", "post", "patch", "delete", "head", "options"]

    def get_permissions(self):
        if self.action in ("list", "retrieve"):
            return [IsAuthenticated()]
        return [IsAuthenticated(), HasNamedPermission()]

    def list(self, request):
        is_active = _parse_is_active_filter(request)
        # Nested-subcategory rule: mirrors the requested is_active selection
        # (active subcategories on the default/is_active=true list, inactive
        # ones on the is_active=false list).
        qs = (
            Category.objects.filter(is_active=is_active)
            .order_by("name")
            .prefetch_related(
                Prefetch(
                    "subcategories",
                    queryset=Subcategory.objects.filter(is_active=is_active).order_by(
                        "name"
                    ),
                )
            )
        )
        page = self.paginate_queryset(qs)
        if page is not None:
            ser = CategorySerializer(page, many=True, context={"request": request})
            return self.get_paginated_response(ser.data)
        ser = CategorySerializer(qs, many=True, context={"request": request})
        return Response(ser.data)

    def retrieve(self, request, pk=None):
        category = _get_object_or_404(Category, pk)
        return Response(CategorySerializer(category).data)

    def create(self, request):
        ser = CategoryCreateSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        data = ser.validated_data
        try:
            with transaction.atomic():
                category = Category.objects.create(
                    name=data["name"],
                    slug=data["slug"],
                    is_active=data["is_active"],
                )
                record_audit(
                    actor=request.user,
                    action="catalog.category.created",
                    target_type="category",
                    target_id=category.id,
                    metadata={"name": category.name, "slug": category.slug},
                    fail_closed=True,
                )
        except IntegrityError:
            raise ConflictError("A category with this slug already exists.")
        return Response(
            CategorySerializer(category).data, status=status.HTTP_201_CREATED
        )

    def partial_update(self, request, pk=None):
        category = _get_object_or_404(Category, pk)
        ser = CategoryUpdateSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        data = ser.validated_data
        _ensure_update_present(data)
        updated_fields = []
        try:
            with transaction.atomic():
                if "name" in data:
                    category.name = data["name"]
                    updated_fields.append("name")
                if "slug" in data:
                    category.slug = data["slug"]
                    updated_fields.append("slug")
                if "is_active" in data:
                    category.is_active = bool(data["is_active"])
                    updated_fields.append("is_active")
                if updated_fields:
                    category.save(update_fields=updated_fields)
                action = (
                    "catalog.category.deactivated"
                    if "is_active" in data and not data["is_active"]
                    else "catalog.category.updated"
                )
                record_audit(
                    actor=request.user,
                    action=action,
                    target_type="category",
                    target_id=category.id,
                    metadata={
                        "updated_fields": updated_fields,
                        "is_active": category.is_active,
                    },
                    fail_closed=True,
                )
        except IntegrityError:
            raise ConflictError("A category with this slug already exists.")
        return Response(CategorySerializer(category).data)

    def destroy(self, request, pk=None):
        # Hard delete not supported per ARCH §6.4: deactivate via is_active=false.
        _get_object_or_404(Category, pk)
        raise TwodotsError(
            "Category deletion is not supported. "
            "Deactivate the category by setting is_active=false via PATCH.",
            code="method_not_allowed",
            status_code=status.HTTP_405_METHOD_NOT_ALLOWED,
        )


class SubcategoryViewSet(GenericViewSet):
    required_permission = "manage_categories"
    http_method_names = ["get", "post", "patch", "head", "options"]

    def get_permissions(self):
        if self.action in ("list", "retrieve"):
            return [IsAuthenticated()]
        return [IsAuthenticated(), HasNamedPermission()]

    def list(self, request):
        is_active = _parse_is_active_filter(request)
        qs = (
            Subcategory.objects.filter(is_active=is_active)
            .order_by("name")
            .select_related("category")
        )
        page = self.paginate_queryset(qs)
        if page is not None:
            ser = SubcategorySerializer(page, many=True, context={"request": request})
            return self.get_paginated_response(ser.data)
        ser = SubcategorySerializer(qs, many=True, context={"request": request})
        return Response(ser.data)

    def retrieve(self, request, pk=None):
        subcategory = _get_object_or_404(Subcategory, pk)
        return Response(SubcategorySerializer(subcategory).data)

    def create(self, request):
        ser = SubcategoryCreateSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        data = ser.validated_data
        try:
            with transaction.atomic():
                subcategory = Subcategory.objects.create(
                    name=data["name"],
                    slug=data["slug"],
                    category=data["category"],
                    is_active=data["is_active"],
                )
                record_audit(
                    actor=request.user,
                    action="catalog.subcategory.created",
                    target_type="subcategory",
                    target_id=subcategory.id,
                    metadata={
                        "name": subcategory.name,
                        "slug": subcategory.slug,
                        "category": subcategory.category_id,
                    },
                    fail_closed=True,
                )
        except IntegrityError:
            raise ConflictError("A subcategory with this slug already exists.")
        return Response(
            SubcategorySerializer(subcategory).data, status=status.HTTP_201_CREATED
        )

    def partial_update(self, request, pk=None):
        subcategory = _get_object_or_404(Subcategory, pk)
        ser = SubcategoryUpdateSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        data = ser.validated_data
        _ensure_update_present(data, current_slug=subcategory.slug, slug_immutable=True)
        updated_fields = []
        with transaction.atomic():
            if "name" in data:
                subcategory.name = data["name"]
                updated_fields.append("name")
            if "slug" in data:
                if data["slug"] != subcategory.slug:
                    raise ConflictError("Slug is immutable after creation.")
            if "category" in data:
                subcategory.category = data["category"]
                updated_fields.append("category")
            if "is_active" in data:
                subcategory.is_active = bool(data["is_active"])
                updated_fields.append("is_active")
            if updated_fields:
                subcategory.save(update_fields=updated_fields)
            record_audit(
                actor=request.user,
                action="catalog.subcategory.updated",
                target_type="subcategory",
                target_id=subcategory.id,
                metadata={
                    "updated_fields": updated_fields,
                    "is_active": subcategory.is_active,
                },
                fail_closed=True,
            )
        return Response(SubcategorySerializer(subcategory).data)


class SkillViewSet(GenericViewSet):
    required_permission = "manage_categories"
    http_method_names = ["get", "post", "patch", "head", "options"]

    def get_permissions(self):
        if self.action in ("list", "retrieve"):
            return [IsAuthenticated()]
        return [IsAuthenticated(), HasNamedPermission()]

    def list(self, request):
        is_active = _parse_is_active_filter(request)
        qs = Skill.objects.filter(is_active=is_active).order_by("name")
        page = self.paginate_queryset(qs)
        if page is not None:
            ser = SkillSerializer(page, many=True, context={"request": request})
            return self.get_paginated_response(ser.data)
        ser = SkillSerializer(qs, many=True, context={"request": request})
        return Response(ser.data)

    def retrieve(self, request, pk=None):
        skill = _get_object_or_404(Skill, pk)
        return Response(SkillSerializer(skill).data)

    def create(self, request):
        ser = SkillCreateSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        data = ser.validated_data
        try:
            with transaction.atomic():
                skill = Skill.objects.create(
                    name=data["name"],
                    slug=data["slug"],
                    is_active=data["is_active"],
                )
                record_audit(
                    actor=request.user,
                    action="catalog.skill.created",
                    target_type="skill",
                    target_id=skill.id,
                    metadata={"name": skill.name, "slug": skill.slug},
                    fail_closed=True,
                )
        except IntegrityError:
            raise ConflictError("A skill with this slug already exists.")
        return Response(SkillSerializer(skill).data, status=status.HTTP_201_CREATED)

    def partial_update(self, request, pk=None):
        skill = _get_object_or_404(Skill, pk)
        ser = SkillUpdateSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        data = ser.validated_data
        _ensure_update_present(data, current_slug=skill.slug, slug_immutable=True)
        updated_fields = []
        with transaction.atomic():
            if "name" in data:
                skill.name = data["name"]
                updated_fields.append("name")
            if "slug" in data:
                if data["slug"] != skill.slug:
                    raise ConflictError("Slug is immutable after creation.")
            if "is_active" in data:
                skill.is_active = bool(data["is_active"])
                updated_fields.append("is_active")
            if updated_fields:
                skill.save(update_fields=updated_fields)
            record_audit(
                actor=request.user,
                action="catalog.skill.updated",
                target_type="skill",
                target_id=skill.id,
                metadata={
                    "updated_fields": updated_fields,
                    "is_active": skill.is_active,
                },
                fail_closed=True,
            )
        return Response(SkillSerializer(skill).data)
