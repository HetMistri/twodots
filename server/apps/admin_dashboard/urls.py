"""URL routes for the admin dashboard API.

Mounted at ``api/v1/admin/dashboard/`` by the project URL config
(server/server/urls.py).
"""

from django.urls import path

from apps.admin_dashboard.views import AdminSummaryView

urlpatterns = [
    path("summary", AdminSummaryView.as_view(), name="admin-summary"),
]
