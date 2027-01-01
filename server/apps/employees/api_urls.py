"""URL routes for employee API."""

from django.urls import path

from apps.employees.views import (
    CartConfirmationView,
    CVConfirmUploadView,
    CVExtractionView,
    CVGenerateView,
    CVListView,
    CVUploadIntentView,
    EducationDetailView,
    EducationListView,
    EmployeeCVDownloadView,
    EmployeeDashboardView,
    EmployeeProfileView,
    EmployerFullProfileView,
    ExperienceDetailView,
    ExperienceListView,
    OrderCheckoutView,
    ProfileConfirmView,
    ProfilePictureView,
    VisibilityView,
)

urlpatterns = [
    path("me/profile", EmployeeProfileView.as_view(), name="employee-profile"),
    path(
        "me/profile-picture",
        ProfilePictureView.as_view(),
        name="employee-profile-picture",
    ),
    path(
        "<int:employee_id>/full",
        EmployerFullProfileView.as_view(),
        name="employer-full-profile",
    ),
    path("me/experience", ExperienceListView.as_view(), name="experience-list"),
    path(
        "me/experience/<int:pk>",
        ExperienceDetailView.as_view(),
        name="experience-detail",
    ),
    path("me/education", EducationListView.as_view(), name="education-list"),
    path(
        "me/education/<int:pk>", EducationDetailView.as_view(), name="education-detail"
    ),
    path("me/cv/upload-intent", CVUploadIntentView.as_view(), name="cv-upload-intent"),
    path(
        "me/cv/confirm-upload", CVConfirmUploadView.as_view(), name="cv-confirm-upload"
    ),
    path("me/cv", CVListView.as_view(), name="cv-list"),
    path("me/cv/extraction", CVExtractionView.as_view(), name="cv-extraction"),
    path("me/cv/generate", CVGenerateView.as_view(), name="cv-generate"),
    path(
        "me/cv/<int:cv_id>/download",
        EmployeeCVDownloadView.as_view(),
        name="employee-cv-download",
    ),
    path("me/profile/confirm", ProfileConfirmView.as_view(), name="profile-confirm"),
    path("me/dashboard", EmployeeDashboardView.as_view(), name="employee-dashboard"),
    path("me/visibility", VisibilityView.as_view(), name="employee-visibility"),
    path(
        "me/orders/checkout",
        OrderCheckoutView.as_view(),
        name="order-checkout",
    ),
    path(
        "checkout/confirm/<int:cart_id>",
        CartConfirmationView.as_view(),
        name="cart-confirmation",
    ),
]
