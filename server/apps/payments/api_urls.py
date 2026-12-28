"""URL routes for payments API."""

from django.urls import path

from apps.payments.views import (
    EmployerDownloadsView,
    EmployerOrderDetailView,
    EmployerOrdersView,
    EmployerPaymentsView,
    EmployerPurchasesView,
    RazorpayVerifyView,
    RazorpayWebhookView,
    RefundCreateView,
)

urlpatterns = [
    path("razorpay/verify", RazorpayVerifyView.as_view(), name="razorpay-verify"),
    path("razorpay/webhook", RazorpayWebhookView.as_view(), name="razorpay-webhook"),
    path("orders", EmployerOrdersView.as_view(), name="employer-orders"),
    path(
        "orders/<int:pk>",
        EmployerOrderDetailView.as_view(),
        name="employer-order-detail",
    ),
    path("payments", EmployerPaymentsView.as_view(), name="employer-payments"),
    path("purchases", EmployerPurchasesView.as_view(), name="employer-purchases"),
    path("downloads", EmployerDownloadsView.as_view(), name="employer-downloads"),
    path("refunds", RefundCreateView.as_view(), name="refund-create"),
]
