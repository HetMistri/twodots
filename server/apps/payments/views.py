"""Payment API views: Razorpay verify, webhook, and employer history."""

import hashlib
import json
import logging

from django.utils.decorators import method_decorator
from django.views.decorators.csrf import csrf_exempt
from rest_framework import status
from rest_framework.response import Response

from apps.core.exceptions import NotFoundError, PermissionDeniedError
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
)
from apps.payments.services import (
    confirm_payment,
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
    sends server-to-server callbacks. Always returns 200 to acknowledge
    receipt (even for duplicates); processing errors are logged, not surfaced.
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

        record_webhook_event(
            event_id=event_id,
            event_type=event_type,
            raw_body=raw_body,
        )

        try:
            handle_webhook_event(
                event_id=event_id,
                event_type=event_type,
                payload=payload,
            )
        except Exception as exc:  # pragma: no cover - webhook must not 500
            logger.warning(
                "webhook handling failed for event %s (%s): %s",
                event_id,
                event_type,
                exc,
            )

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
