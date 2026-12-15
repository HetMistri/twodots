from django.conf import settings
from django.db import connections
from django.db.utils import InterfaceError, OperationalError
from django.http import JsonResponse
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView


def healthz_payload():
    """Return (http_status, payload) for the health check."""
    db_ok = True
    try:
        connections["default"].cursor().execute("SELECT 1")
    except (InterfaceError, OperationalError):
        db_ok = False
    payload = {
        "status": "ok" if db_ok else "degraded",
        "database": "ok" if db_ok else "error",
        "debug": settings.DEBUG,
    }
    return (200 if db_ok else 503), payload


def healthz(request):
    status_code, payload = healthz_payload()
    return JsonResponse(payload, status=status_code)


class ApiRootView(APIView):
    """Simple DRF view proving /api/v1 wiring. AllowAny for Phase 0."""

    permission_classes = [AllowAny]
    authentication_classes = []

    def get(self, request):
        return Response({"detail": "Twodots API v1"})


class ApiHealthzView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    def get(self, request):
        status_code, payload = healthz_payload()
        return Response(payload, status=status_code)
