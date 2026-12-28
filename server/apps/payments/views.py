"""Payment API views: Razorpay verify, webhook, and employer history."""

import hashlib
import json
import logging

from django.utils.decorators import method_decorator
from django.views.decorators.csrf import csrf_exempt
from rest_framework import status
from rest_framework.permissions import BasePermission
from rest_framework.response import Response

from apps.core.exceptions import NotFoundError, PermissionDeniedError, TwodotsError
from apps.core.pagination import TwodotsPagination
from apps.core.permissions import IsEmployer
from apps.core.views import TwodotsAPIView
from apps.discovery.models import CVDownload, PurchaseEntitlement
from apps.employees.models import Order
from apps.employees.serializers import OrderSerializer
from apps.payments.models import Payment
from apps.payments.serializers import (
    CVSerializer,
    OrderDetailSerializer,
    PaymentSerializer,
    PurchaseSerializer,
    RazorpayVerifyRequestSerializer,
    RefundCreateSerializer,
    RefundSerializer,
)
from apps.payments.services import (
    confirm_payment,
    create_refund,
    handle_webhook_event,
    record_webhook_event,
    verify_checkout_signature,
    verify_webhook_signature,
)

logger = logging.getLogger("twodots.payments.views")


class RazorpayVerifyView(TwodotsAPIView):
    """POST /payments/razorpay/verify

    Verify a Razorpay checkout signature and confirm the payment. The caller
    must be the employer that owns the order.
    """

    permission_classes = [IsEmployer]

    def post(self, request):
        ser = RazorpayVerifyRequestSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        data = ser.validated_data

        verify_checkout_signature(
            razorpay_order_id=data["razorpay_order_id"],
            razorpay_payment_id=data["razorpay_payment_id"],
            razorpay_signature=data["razorpay_signature"],
        )

        try:
            order = Order.objects.get(razorpay_order_id=data["razorpay_order_id"])
        except Order.DoesNotExist:
            raise NotFoundError("Order not found.")

        # Employers can only verify their own orders (horizontal authorization).
        if order.employer_id != request.user.id:
            raise PermissionDeniedError("order_not_owned")

        payment = confirm_payment(
            order=order,
            razorpay_payment_id=data["razorpay_payment_id"],
            razorpay_signature=data["razorpay_signature"],
        )

        return Response(PaymentSerializer(payment).data, status=status.HTTP_200_OK)


@method_decorator(csrf_exempt, name="dispatch")
class RazorpayWebhookView(TwodotsAPIView):
    """POST /payments/razorpay/webhook

    Razorpay webhook endpoint. AllowAny with CSRF exemption because Razorpay
    sends server-to-server callbacks.

    Lifecycle (F7):
      1. Verify the Razorpay webhook signature (400 on invalid).
      2. Record the WebhookEvent with ``processing_status='received'`` (not
         ``processed``) so a crash before handling is distinguishable from a
         fully processed event.
      3. Idempotent replay: if the same ``event_id`` was already
         ``processed``, return 200 without re-handling.
      4. Handle the event inside ``transaction.atomic()``. On success promote
         the event to ``'processed'`` and return 200. On failure mark the
         event ``'failed'`` (with ``error_code``) and return 500 so Razorpay
         retries; WebhookEvent dedup plus order-level idempotency prevents
         duplicate fulfillment.
    Broad exception swallowing is removed; failures are logged with
    ``exc_info``.
    """

    permission_classes = []
    authentication_classes = []

    def post(self, request):
        raw_body = request.body
        signature = request.headers.get("X-Razorpay-Signature", "")

        verify_webhook_signature(raw_body=raw_body, signature=signature)

        try:
            payload = json.loads(raw_body)
        except (ValueError, TypeError):
            payload = {}

        event_id = payload.get("id") or hashlib.sha256(raw_body).hexdigest()
        event_type = payload.get("event", "")

        event, created = record_webhook_event(
            event_id=event_id,
            event_type=event_type,
            raw_body=raw_body,
        )

        # Idempotent replay: an already-processed event is acknowledged
        # without re-handling (prevents duplicate fulfillment on retry).
        if not created and event.processing_status == "processed":
            return Response(status=status.HTTP_200_OK)

        try:
            handle_webhook_event(
                event_id=event_id,
                event_type=event_type,
                payload=payload,
                webhook_event=event,
            )
        except TwodotsError as exc:
            event.processing_status = "failed"
            event.error_code = exc.code
            event.save(update_fields=["processing_status", "error_code", "updated_at"])
            logger.error(
                "webhook handling failed for event %s (%s): %s",
                event_id,
                event_type,
                exc,
                exc_info=True,
            )
            return Response(status=status.HTTP_500_INTERNAL_SERVER_ERROR)
        except Exception as exc:  # internal failure: mark failed, 500 for retry
            event.processing_status = "failed"
            event.error_code = "webhook_processing_failed"
            event.save(update_fields=["processing_status", "error_code", "updated_at"])
            logger.error(
                "webhook handling failed for event %s (%s): %s",
                event_id,
                event_type,
                exc,
                exc_info=True,
            )
            return Response(status=status.HTTP_500_INTERNAL_SERVER_ERROR)

        return Response(status=status.HTTP_200_OK)


class EmployerOrdersView(TwodotsAPIView):
    """GET /payments/orders

    List the employer's orders, paginated. Uses OrderSerializer (without
    nested items) for efficient listing.
    """

    permission_classes = [IsEmployer]

    def get(self, request):
        qs = (
            Order.objects.filter(employer=request.user)
            .select_related("payment")
            .order_by("-created_at")
        )
        paginator = TwodotsPagination()
        page = paginator.paginate_queryset(qs, request)
        if page is not None:
            ser = OrderSerializer(page, many=True)
            return paginator.get_paginated_response(ser.data)
        ser = OrderSerializer(qs, many=True)
        return Response(ser.data)


class EmployerOrderDetailView(TwodotsAPIView):
    """GET /payments/orders/{pk}

    Return a single order with nested items (OrderDetailSerializer). 404 if
    not owned by the requesting employer.
    """

    permission_classes = [IsEmployer]

    def get(self, request, pk):
        order = (
            Order.objects.filter(employer=request.user, pk=pk)
            .prefetch_related("items__employee__user")
            .first()
        )
        if order is None:
            raise NotFoundError("Order not found.")
        ser = OrderDetailSerializer(order)
        return Response(ser.data)


class EmployerPaymentsView(TwodotsAPIView):
    """GET /payments/payments

    List the employer's payments across all their orders.
    """

    permission_classes = [IsEmployer]

    def get(self, request):
        qs = (
            Payment.objects.filter(order__employer=request.user)
            .select_related("order")
            .order_by("-created_at")
        )
        paginator = TwodotsPagination()
        page = paginator.paginate_queryset(qs, request)
        if page is not None:
            ser = PaymentSerializer(page, many=True)
            return paginator.get_paginated_response(ser.data)
        ser = PaymentSerializer(qs, many=True)
        return Response(ser.data)


class EmployerPurchasesView(TwodotsAPIView):
    """GET /payments/purchases

    List the employer's purchase entitlements.
    """

    permission_classes = [IsEmployer]

    def get(self, request):
        qs = (
            PurchaseEntitlement.objects.filter(employer=request.user)
            .select_related("employee__user", "order")
            .order_by("-created_at")
        )
        paginator = TwodotsPagination()
        page = paginator.paginate_queryset(qs, request)
        if page is not None:
            ser = PurchaseSerializer(page, many=True)
            return paginator.get_paginated_response(ser.data)
        ser = PurchaseSerializer(qs, many=True)
        return Response(ser.data)


class EmployerDownloadsView(TwodotsAPIView):
    """GET /payments/downloads

    List the employer's CV downloads.
    """

    permission_classes = [IsEmployer]

    def get(self, request):
        qs = (
            CVDownload.objects.filter(employer=request.user)
            .select_related("employee__user")
            .order_by("-created_at")
        )
        paginator = TwodotsPagination()
        page = paginator.paginate_queryset(qs, request)
        if page is not None:
            ser = CVSerializer(page, many=True)
            return paginator.get_paginated_response(ser.data)
        ser = CVSerializer(qs, many=True)
        return Response(ser.data)


# ---------------------------------------------------------------------------
# Refund intent (admin-only)
# ---------------------------------------------------------------------------


class IsRefundManager(BasePermission):
    """Gate refund creation behind superadmin or ``manage_refunds`` permission.

    ``manage_refunds`` is a reserved catalogue codename (see
    apps.core.permissions.PERMISSION_CATALOGUE) but is not yet declared as a
    Django model permission, so until the payments model declares it only
    superadmins can record refunds. Subadmins become eligible once the
    permission is granted via permission groups; this class never grants
    access implicitly.
    """

    message = "Recording refunds requires superadmin or manage_refunds permission."

    def has_permission(self, request, view):
        user = request.user
        if not user or not user.is_authenticated:
            return False
        if getattr(user, "is_superadmin", False):
            return True
        return user.has_perm("payments.manage_refunds")


class RefundCreateView(TwodotsAPIView):
    """POST /payments/refunds

    Record a refund intent against an existing verified payment. This endpoint
    does NOT call Razorpay, does not move money, does not change order
    status, and does not grant or revoke entitlements. It only records a
    RefundRecord in ``pending`` state.

    TODO(OBR-024): Refund evidence and approval rules are an open product
    decision. Finalization/approval (who may approve, required evidence,
    entitlement revocation, Razorpay payout) is intentionally not implemented
    here. A recorded intent remains ``pending`` until an approved process
    acts on it; this API never auto-finalizes.

    Idempotency: a request whose ``razorpay_refund_id`` matches an existing
    RefundRecord is rejected as a duplicate rather than creating a second row.
    """

    permission_classes = [IsRefundManager]

    def post(self, request):
        ser = RefundCreateSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        data = ser.validated_data

        refund = create_refund(
            payment_id=data["payment_id"],
            razorpay_refund_id=data["razorpay_refund_id"],
            amount_paise=data["amount_paise"],
            reason=data.get("reason", ""),
            initiated_by=request.user,
        )
        return Response(RefundSerializer(refund).data, status=status.HTTP_201_CREATED)
