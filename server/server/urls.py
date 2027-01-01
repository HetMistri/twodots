from django.contrib import admin
from django.urls import include, path

from apps.core.views import healthz, readyz

urlpatterns = [
    path("admin/", admin.site.urls),
    path("healthz", healthz, name="healthz"),
    path("health", healthz, name="health"),
    path("readyz", readyz, name="readyz"),
    path("api/v1/", include("apps.core.api_urls")),
    path("api/v1/admin/", include("apps.admin_dashboard.urls")),
]
