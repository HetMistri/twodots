from django.urls import include, path
from rest_framework.routers import SimpleRouter

from apps.accounts.views import (
    AuditLogListView,
    CsrfTokenView,
    EmailOTPVerifyView,
    LoginView,
    LogoutView,
    MeView,
    PasswordResetConfirmView,
    PasswordResetRequestView,
    PermissionGroupViewSet,
    RegisterEmployeeView,
    RegisterEmployerView,
    SubadminViewSet,
)

router = SimpleRouter(trailing_slash=False)
router.register(r"admin/groups", PermissionGroupViewSet, basename="permission-groups")
router.register(r"admin/subadmins", SubadminViewSet, basename="subadmins")

urlpatterns = [
    path("auth/csrf/", CsrfTokenView.as_view(), name="csrf-token"),
    path("auth/register/employee", RegisterEmployeeView.as_view(), name="register-employee"),
    path("auth/register/employer", RegisterEmployerView.as_view(), name="register-employer"),
    path("auth/login", LoginView.as_view(), name="login"),
    path("auth/otp/verify", EmailOTPVerifyView.as_view(), name="otp-verify"),
    path("auth/logout", LogoutView.as_view(), name="logout"),
    path(
        "auth/password-reset/request",
        PasswordResetRequestView.as_view(),
        name="password-reset-request",
    ),
    path(
        "auth/password-reset/confirm",
        PasswordResetConfirmView.as_view(),
        name="password-reset-confirm",
    ),
    path("auth/me", MeView.as_view(), name="auth-me"),
    path("admin/audit-logs", AuditLogListView.as_view(), name="audit-logs"),
    path("", include(router.urls)),
]
