"""Admin dashboard and commerce API views.

The dashboard summary is aggregate and contains no candidate PII. Commerce
lists are separate, platform-wide read-only endpoints gated by their named
resource permissions; their serializers expose operational IDs and snapshots
only, never candidate contact details, CV file data, or provider secrets.
"""

from django.db.models import Count, Prefetch, Q, Sum
from django.utils import timezone
from rest_framework.response import Response

from apps.accounts.models import User
from apps.admin_dashboard.permissions import IsAdminOperator, IsStaffAdmin
from apps.admin_dashboard.serializers import (
    AdminDownloadSerializer,
    AdminOrderSerializer,
    AdminPaymentSerializer,
    AdminPurchaseSerializer,
    AdminSummarySerializer,
)
from apps.core.pagination import TwodotsPagination
from apps.core.permissions import HasNamedPermission
from apps.core.views import TwodotsAPIView
from apps.discovery.models import CVDownload, PurchaseEntitlement
from apps.employees.models import EmployeeProfile
from apps.payments.models import Order, Payment, RefundRecord


def _status_counts(qs, field):
    """Return {status: count} for a model/queryset field."""
    return dict(qs.values_list(field).annotate(total=Count("id")))


class AdminSummaryView(TwodotsAPIView):
    """GET /api/v1/admin/dashboard/summary.

    Returns aggregate counts and recent order/payment/refund activity for
    staff/superadmin callers. No candidate PII is exposed.
    """

    permission_classes = [IsStaffAdmin]

    def get(self, request):
        payload = {
            "generated_at": timezone.now(),
            "counts": {
                "employees": EmployeeProfile.objects.count(),
                "employers": User.objects.filter(
                    role=User.Role.EMPLOYER, is_active=True
                ).count(),
                "orders": Order.objects.count(),
                "payments": Payment.objects.count(),
                "refunds": RefundRecord.objects.count(),
                "entitlements": PurchaseEntitlement.objects.count(),
            },
            "order_status_counts": _status_counts(Order.objects.all(), "status"),
            "payment_status_counts": _status_counts(Payment.objects.all(), "status"),
            "refund_status_counts": _status_counts(
                RefundRecord.objects.all(), "status"
            ),
            "refunded_amount_paise": (
                RefundRecord.objects.filter(
                    status=RefundRecord.Status.SUCCEEDED
                ).aggregate(total=Sum("amount_paise"))["total"]
                or 0
            ),
            "recent_activity": self._recent_activity(),
        }
        return Response(AdminSummarySerializer(payload).data)

    def _recent_activity(self, limit=10):
        """Combine latest orders, payments and refunds (newest first)."""
        events = []
        for order in Order.objects.order_by("-created_at")[:5]:
            events.append(
                {
                    "type": "order",
                    "id": order.id,
                    "status": order.status,
                    "amount_paise": order.total_paise,
                    "created_at": order.created_at,
                }
            )
        for payment in Payment.objects.order_by("-created_at")[:5]:
            events.append(
                {
                    "type": "payment",
                    "id": payment.id,
                    "status": payment.status,
                    "amount_paise": payment.amount_paise,
                    "created_at": payment.created_at,
                }
            )
        for refund in RefundRecord.objects.order_by("-created_at")[:5]:
            events.append(
                {
                    "type": "refund",
                    "id": refund.id,
                    "status": refund.status,
                    "amount_paise": refund.amount_paise,
                    "created_at": refund.created_at,
                }
            )
        events.sort(key=lambda event: event["created_at"], reverse=True)
        return events[:limit]


class AdminCommerceListView(TwodotsAPIView):
    """Paginated platform-wide read list gated by a per-resource permission."""

    permission_classes = [IsAdminOperator, HasNamedPermission]
    required_permission = ""
    search_fields: tuple[str, ...] = ()
    search_id_fields: tuple[str, ...] = ()
    serializer_class = None

    def get_queryset(self):
        raise NotImplementedError

    def get(self, request):
        queryset = self.get_queryset()
        term = (request.query_params.get("search") or "").strip()[:100]
        if term:
            predicate = Q()
            for field in self.search_fields:
                predicate |= Q(**{f"{field}__icontains": term})
            if term.isdecimal():
                for field in self.search_id_fields:
                    predicate |= Q(**{field: int(term)})
            queryset = queryset.filter(predicate).distinct()

        paginator = TwodotsPagination()
        page = paginator.paginate_queryset(queryset, request)
        serializer = self.serializer_class(page, many=True)
        return paginator.get_paginated_response(serializer.data)


class AdminOrdersView(AdminCommerceListView):
    required_permission = "view_orders"
    serializer_class = AdminOrderSerializer
    search_fields = (
        "employer__full_name",
        "employer__email",
        "employer__employer_profile__company_name",
        "razorpay_order_id",
        "razorpay_payment_id",
    )
    search_id_fields = ("id",)

    def get_queryset(self):
        return (
            Order.objects.select_related("employer__employer_profile", "payment")
            .prefetch_related("items")
            .order_by("-created_at", "-id")
        )


class AdminPaymentsView(AdminCommerceListView):
    required_permission = "view_payments"
    serializer_class = AdminPaymentSerializer
    search_fields = (
        "order__employer__full_name",
        "order__employer__email",
        "order__employer__employer_profile__company_name",
        "razorpay_payment_id",
    )
    search_id_fields = ("id", "order_id")

    def get_queryset(self):
        return Payment.objects.select_related(
            "order__employer__employer_profile"
        ).order_by("-created_at", "-id")


class AdminPurchasesView(AdminCommerceListView):
    required_permission = "view_purchases"
    serializer_class = AdminPurchaseSerializer
    search_fields = (
        "employer__full_name",
        "employer__email",
        "employer__employer_profile__company_name",
        "order_item__category_label",
        "order_item__subcategory_label",
    )
    search_id_fields = ("id", "employee_id", "order_id")

    def get_queryset(self):
        return (
            PurchaseEntitlement.objects.select_related(
                "employer__employer_profile", "employee", "order_item"
            )
            .prefetch_related(
                Prefetch(
                    "cvdownload_set",
                    queryset=CVDownload.objects.order_by("-created_at", "-id"),
                    to_attr="admin_download_records",
                )
            )
            .order_by("-created_at", "-id")
        )


class AdminDownloadsView(AdminCommerceListView):
    required_permission = "view_downloads"
    serializer_class = AdminDownloadSerializer
    search_fields = (
        "employer__full_name",
        "employer__email",
        "employer__employer_profile__company_name",
    )
    search_id_fields = ("id", "employee_id", "entitlement_id", "entitlement__order_id")

    def get_queryset(self):
        return CVDownload.objects.select_related(
            "employer__employer_profile", "entitlement"
        ).order_by("-created_at", "-id")
