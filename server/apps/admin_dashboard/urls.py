"""URL routes for admin dashboard and staff commerce APIs.

Mounted at ``api/v1/admin/`` by the project URL config. The dashboard summary
retains its ``dashboard/summary`` path for API compatibility.
"""

from django.urls import path

from apps.admin_dashboard.views import (
    AdminDownloadsView,
    AdminOrdersView,
    AdminPaymentsView,
    AdminPurchasesView,
    AdminSummaryView,
)

urlpatterns = [
    path("dashboard/summary", AdminSummaryView.as_view(), name="admin-summary"),
    path("orders", AdminOrdersView.as_view(), name="admin-orders"),
    path("payments", AdminPaymentsView.as_view(), name="admin-payments"),
    path("purchases", AdminPurchasesView.as_view(), name="admin-purchases"),
    path("downloads", AdminDownloadsView.as_view(), name="admin-downloads"),
]
