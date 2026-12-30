"""Admin dashboard API views.

The summary is read-only and aggregate. It is intentionally free of candidate
PII: no names, emails, phone numbers, CV references, or employee/profile IDs
are returned. Internal operational identifiers (order/payment/refund primary
keys) are included only in recent activity so staff can trace records.
"""

from django.db.models import Count, Sum
from django.utils import timezone
from rest_framework.response import Response

from apps.accounts.models import User
from apps.admin_dashboard.permissions import IsStaffAdmin
from apps.admin_dashboard.serializers import AdminSummarySerializer
from apps.core.views import TwodotsAPIView
from apps.discovery.models import PurchaseEntitlement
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
