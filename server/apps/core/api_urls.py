from django.urls import include, path

from .views import (
    ApiRootView,
    PlatformSettingViewSet,
    SettingRevisionViewSet,
)

urlpatterns = [
    path("", ApiRootView.as_view(), name="api-root"),
    path("", include("apps.accounts.urls")),
    path("catalog/", include("apps.catalog.api_urls")),
    path("pricing/", include("apps.pricing.api_urls")),
    path("employees/", include("apps.employees.api_urls")),
    path("discovery/", include("apps.discovery.api_urls")),
    path("payments/", include("apps.payments.api_urls")),
    path("tickets/", include("apps.tickets.urls")),
    path(
        "platform/settings",
        PlatformSettingViewSet.as_view({"get": "get", "patch": "patch"}),
        name="platform-settings",
    ),
    path(
        "platform/settings/revisions",
        SettingRevisionViewSet.as_view({"get": "list"}),
        name="platform-revision-list",
    ),
    path(
        "platform/settings/revisions/<int:revision>",
        SettingRevisionViewSet.as_view({"get": "retrieve"}),
        name="platform-revision-detail",
    ),
]
