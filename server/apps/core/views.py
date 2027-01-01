from django.conf import settings
from django.db import IntegrityError, connections, transaction
from django.http import JsonResponse
from rest_framework import exceptions, status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.viewsets import GenericViewSet

from apps.core.audit import record_audit
from apps.core.exceptions import ConflictError, NotFoundError
from apps.core.models import PlatformSetting, SettingRevision
from apps.core.permissions import HasNamedPermission
from apps.core.serializers import (
    PlatformSettingSerializer,
    PlatformSettingUpdateSerializer,
    SettingRevisionSerializer,
)


def _database_ok():
    try:
        connections["default"].cursor().execute("SELECT 1")
        return True
    except Exception:
        # Any DB failure (unreachable, misconfigured backend, missing driver)
        # must degrade the probe to 503 rather than raise a 500.
        return False


def _cache_ok():
    """Check the shared cache/Redis dependency without failing the request."""
    try:
        from django.core.cache import cache

        key = "twodots:healthcheck"
        # Do not rely on set()'s return value (Django 6.1 backends may return
        # None); verify the write/read round-trip instead.
        cache.set(key, "ok", 1)
        return cache.get(key) == "ok"
    except Exception:
        # A readiness probe must report degradation (503), not raise, when a
        # cache backend is unreachable or misconfigured.
        return False


def healthz_payload():
    """Return (http_status, payload) for the dependency-light /healthz probe."""
    db_ok = _database_ok()
    payload = {
        "status": "ok" if db_ok else "degraded",
        "database": "ok" if db_ok else "error",
        "debug": settings.DEBUG,
    }
    return (200 if db_ok else 503), payload


def readyz_payload():
    """Return (http_status, payload) for the DB + Redis readiness probe."""
    db_ok = _database_ok()
    cache_ok = _cache_ok()
    payload = {
        "status": "ok" if db_ok and cache_ok else "degraded",
        "database": "ok" if db_ok else "error",
        "cache": "ok" if cache_ok else "error",
    }
    return (200 if db_ok and cache_ok else 503), payload


def healthz(request):
    status_code, payload = healthz_payload()
    return JsonResponse(payload, status=status_code)


def readyz(request):
    status_code, payload = readyz_payload()
    return JsonResponse(payload, status=status_code)


class ApiRootView(APIView):
    """Simple DRF view proving /api/v1 wiring. AllowAny for Phase 0."""

    permission_classes = [AllowAny]
    authentication_classes = []

    def get(self, request):
        return Response({"detail": "Twodots API v1"})


class TwodotsAPIView(APIView):
    """APIView that keeps 401 for unauthenticated requests (no coercion to 403)."""

    def handle_exception(self, exc):
        response = super().handle_exception(exc)
        if (
            isinstance(
                exc, (exceptions.NotAuthenticated, exceptions.AuthenticationFailed)
            )
            and response is not None
        ):
            response.status_code = status.HTTP_401_UNAUTHORIZED
        return response


# --- ST1/ST2/ST3: Platform settings singleton + append-only revision history ---


def _setting_snapshot_values(setting):
    """Return the snapshot-able, non-secret values of a PlatformSetting row."""
    return {
        "cv_max_size_bytes": setting.cv_max_size_bytes,
        "ticket_attachment_max_size_bytes": setting.ticket_attachment_max_size_bytes,
        "allowed_cv_types": setting.allowed_cv_types,
        "support_email": setting.support_email,
        "ticket_attachments_enabled": setting.ticket_attachments_enabled,
        "ticket_sla_note": setting.ticket_sla_note,
    }


class PlatformSettingViewSet(GenericViewSet):
    """ST1 GET /platform/settings; ST2 PATCH /platform/settings.

    GET is read-available to all authenticated users.
    PATCH requires ``manage_platform_settings`` and atomically updates the
    singleton, appending one ``SettingRevision`` in the same transaction.
    """

    required_permission = "manage_platform_settings"
    http_method_names = ["get", "patch", "head", "options"]

    def get_permissions(self):
        if self.request.method == "PATCH":
            return [IsAuthenticated(), HasNamedPermission()]
        return [IsAuthenticated()]

    def get(self, request):
        """ST1: read the singleton platform settings (non-secret fields only)."""
        setting = PlatformSetting.objects.filter(pk=1).first()
        if setting is None:
            raise NotFoundError("Platform settings not initialized.")
        return Response(PlatformSettingSerializer(setting).data)

    def patch(self, request):
        """ST2: partially update the singleton and append a SettingRevision."""
        ser = PlatformSettingUpdateSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        data = ser.validated_data

        setting = None
        revision = None
        changed_keys = []
        old_values = {}
        new_values = {}
        try:
            with transaction.atomic():
                setting = (
                    PlatformSetting.objects.select_for_update().filter(pk=1).first()
                )
                if setting is None:
                    raise NotFoundError("Platform settings not initialized.")
                old_values = {field: getattr(setting, field) for field in data}
                changed_keys = []
                for field, value in data.items():
                    current = getattr(setting, field)
                    if current != value:
                        setattr(setting, field, value)
                        changed_keys.append(field)
                setting.updated_by = request.user
                setting.save()  # singleton: pk forced to 1

                last = SettingRevision.objects.order_by("-revision").first()
                next_revision = (last.revision + 1) if last is not None else 1
                new_values = _setting_snapshot_values(setting)
                try:
                    revision = SettingRevision.objects.create(
                        revision=next_revision,
                        values=new_values,
                        changed_keys=changed_keys,
                        changed_by=request.user,
                        change_reason="",
                    )
                except IntegrityError:
                    raise ConflictError(
                        "A setting revision with this number already exists.",
                        code="duplicate_revision",
                    )
                record_audit(
                    actor=request.user,
                    action="platform_settings.updated",
                    target_type="platform_setting",
                    target_id=setting.id,
                    metadata={
                        "changed_keys": changed_keys,
                        "old_values": old_values,
                        "new_values": new_values,
                    },
                    fail_closed=True,
                )
        except NotFoundError:
            raise
        return Response(
            {
                "settings": PlatformSettingSerializer(setting).data,
                "revision": revision.revision,
            },
            status=status.HTTP_200_OK,
        )


class SettingRevisionViewSet(GenericViewSet):
    """ST3 GET /platform/settings/revisions (list) and GET /revisions/{n} (detail).

    Append-only read-only revision history, newest first.
    """

    required_permission = "manage_platform_settings"
    http_method_names = ["get", "head", "options"]
    permission_classes = [IsAuthenticated, HasNamedPermission]

    def list(self, request):
        """ST3: list revisions, paginated, newest first."""
        qs = SettingRevision.objects.all().order_by("-revision")
        page = self.paginate_queryset(qs)
        if page is not None:
            ser = SettingRevisionSerializer(page, many=True)
            return self.get_paginated_response(ser.data)
        ser = SettingRevisionSerializer(qs, many=True)
        return Response(ser.data)

    def retrieve(self, request, revision=None):
        """GET /revisions/{n}: detail of a single revision by revision number."""
        try:
            rev = SettingRevision.objects.get(revision=revision)
        except SettingRevision.DoesNotExist:
            raise NotFoundError("Setting revision not found")
        return Response(SettingRevisionSerializer(rev).data)
