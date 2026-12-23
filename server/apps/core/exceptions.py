import logging

from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import IntegrityError
from rest_framework import status
from rest_framework.exceptions import AuthenticationFailed, NotAuthenticated, PermissionDenied
from rest_framework.response import Response
from rest_framework.views import exception_handler

logger = logging.getLogger("twodots.exceptions")


class TwodotsError(Exception):
    def __init__(self, message, code=None, status_code=status.HTTP_400_BAD_REQUEST, fields=None):
        self.message = message
        self.code = code or "error"
        self.status_code = status_code
        self.fields = fields or {}
        super().__init__(message)


class ValidationError(TwodotsError):
    def __init__(self, message, fields=None, code="validation_error"):
        super().__init__(message, code=code, status_code=status.HTTP_400_BAD_REQUEST, fields=fields)


class NotFoundError(TwodotsError):
    def __init__(self, message="Resource not found", code="not_found"):
        super().__init__(message, code=code, status_code=status.HTTP_404_NOT_FOUND)


class PermissionDeniedError(TwodotsError):
    def __init__(self, message="Permission denied", code="permission_denied"):
        super().__init__(message, code=code, status_code=status.HTTP_403_FORBIDDEN)


class ConflictError(TwodotsError):
    def __init__(self, message="Resource conflict", code="conflict"):
        super().__init__(message, code=code, status_code=status.HTTP_409_CONFLICT)


class PaymentError(TwodotsError):
    def __init__(self, message="Payment failed", code="payment_error"):
        super().__init__(message, code=code, status_code=status.HTTP_402_PAYMENT_REQUIRED)


def _detail_message(detail):
    """Return a human-readable message for a DRF/Django error detail."""
    if isinstance(detail, dict) and "detail" in detail and len(detail) == 1:
        return str(detail["detail"])
    if isinstance(detail, dict):
        parts = []
        for field, msgs in detail.items():
            if isinstance(msgs, (list, tuple)):
                for m in msgs:
                    parts.append(f"{field}: {m}")
            else:
                parts.append(f"{field}: {msgs}")
        return "; ".join(parts) if parts else "Invalid input."
    return str(detail)


def _normalize_fields(detail):
    """Return field -> plain string mapping for dict details, else None."""
    if not isinstance(detail, dict) or ("detail" in detail and len(detail) == 1):
        return None
    normalized = {}
    for field, msgs in detail.items():
        if isinstance(msgs, (list, tuple)):
            normalized[field] = [m if isinstance(m, str) else str(m) for m in msgs]
        else:
            normalized[field] = msgs if isinstance(msgs, str) else str(msgs)
    return normalized


def _error_body(exc, detail):
    body = {
        "code": getattr(exc, "default_code", "error"),
        "message": _detail_message(detail),
    }
    fields = _normalize_fields(detail)
    if fields is not None:
        body["fields"] = fields
    return {"error": body}


def custom_exception_handler(exc, context):
    """Wrap DRF/Django errors in the standard {"error": {...}} envelope."""
    response = exception_handler(exc, context)
    if response is not None:
        # Map auth/permission failures to the public E-code taxonomy without
        # leaking account/permission state.
        if isinstance(exc, (AuthenticationFailed, NotAuthenticated)):
            exc.default_code = "E201"
        elif isinstance(exc, PermissionDenied):
            exc.default_code = "E301"
        detail = response.data
        response.data = _error_body(exc, detail)
        return response

    if isinstance(exc, DjangoValidationError):
        fields = exc.message_dict if hasattr(exc, "message_dict") else {}
        message = _detail_message(fields) if fields else str(exc)
        body = {"code": "validation_error", "message": message}
        if fields:
            body["fields"] = _normalize_fields(fields)
        return Response({"error": body}, status=status.HTTP_400_BAD_REQUEST)

    if isinstance(exc, IntegrityError):
        logger.error("Database integrity error: %s", exc, exc_info=True)
        return Response(
            {
                "error": {
                    "code": "integrity_error",
                    "message": "A database constraint was violated.",
                }
            },
            status=status.HTTP_409_CONFLICT,
        )

    if isinstance(exc, TwodotsError):
        return Response(
            {"error": {"code": exc.code, "message": exc.message, "fields": exc.fields}},
            status=exc.status_code,
        )

    logger.error("Unhandled exception: %s", exc, exc_info=True)
    return Response(
        {
            "error": {
                "code": "internal_server_error",
                "message": "An unexpected error occurred.",
            }
        },
        status=status.HTTP_500_INTERNAL_SERVER_ERROR,
    )
