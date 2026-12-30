"""URL routes for the profile price API.

Mounted under ``api/v1/pricing/`` by ``apps.core.api_urls``. Trailing slashes
are not used, matching the convention in ``apps.accounts.urls``.
"""

from django.urls import path

from apps.pricing.views import (
    EmployeePriceResolveView,
    PriceResolveView,
    ProfilePriceViewSet,
)

urlpatterns = [
    path(
        "profile-prices",
        ProfilePriceViewSet.as_view({"get": "list", "post": "create"}),
        name="profile-price-list",
    ),
    path(
        "profile-prices/<int:pk>",
        ProfilePriceViewSet.as_view(
            {
                "get": "retrieve",
                "patch": "partial_update",
                "delete": "destroy",
            }
        ),
        name="profile-price-detail",
    ),
    path("resolve", PriceResolveView.as_view(), name="price-resolve"),
    path(
        "resolve/<int:employee_id>",
        EmployeePriceResolveView.as_view(),
        name="employee-price-resolve",
    ),
]
