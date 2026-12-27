"""URL routes for the discovery API.

Mounted under ``discovery/`` by the project URL configuration (BK-005).
Trailing slashes are not used, matching the convention in the other app URL
modules.
"""

from django.urls import path

from apps.discovery.views import (
    CandidateListView,
    CandidatePreviewView,
    CartItemAddView,
    CartItemRemoveView,
    CartView,
    CVDownloadView,
)

urlpatterns = [
    path("candidates", CandidateListView.as_view(), name="candidate-list"),
    path(
        "candidates/<int:employee_id>/preview",
        CandidatePreviewView.as_view(),
        name="candidate-preview",
    ),
    path("cart", CartView.as_view(), name="cart"),
    path("cart/items", CartItemAddView.as_view(), name="cart-item-add"),
    path("cart/items/<int:pk>", CartItemRemoveView.as_view(), name="cart-item-remove"),
    path(
        "candidates/<int:employee_id>/cv/download",
        CVDownloadView.as_view(),
        name="cv-download",
    ),
]
