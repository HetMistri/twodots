from django.urls import include, path
from rest_framework.routers import SimpleRouter

from apps.accounts.views import (
    AuditLogListView,
    CsrfTokenView,
    DeletionCancelView,
    DeletionStatusView,
    EmailOTPTestRetrieveView,
    EmailOTPVerifyView,
    LoginView,
    LogoutView,
    MeDeletionRequestView,
    MeExportCSVView,
    MeProfileView,
    MeView,
    PasswordResetConfirmView,
    PasswordResetRequestView,
    PermissionGroupViewSet,
    RegisterEmployeeView,
    RegisterEmployerView,
    SubadminInviteVerifyView,
    SubadminInviteView,
    SubadminViewSet,
    UserActivityView,
    UserBanView,
    UserDeletionRequestView,
    UserDetailView,
    UserExportCSVView,
    UserGroupsView,
    UserListView,
    UserPermissionsView,
    UserReactivateView,
)

router = SimpleRouter(trailing_slash=False)
router.register(r"admin/groups", PermissionGroupViewSet, basename="permission-groups")
router.register(r"admin/subadmins", SubadminViewSet, basename="subadmins")

urlpatterns = [
    path("auth/csrf/", CsrfTokenView.as_view(), name="csrf-token"),
    path(
        "auth/register/employee",
        RegisterEmployeeView.as_view(),
        name="register-employee",
    ),
    path(
        "auth/register/employer",
        RegisterEmployerView.as_view(),
        name="register-employer",
    ),
    path("auth/login", LoginView.as_view(), name="login"),
    path("auth/otp/verify", EmailOTPVerifyView.as_view(), name="otp-verify"),
    path(
        "test/otp/<str:email>/",
        EmailOTPTestRetrieveView.as_view(),
        name="test-otp-retrieve",
    ),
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
    # Self-profile management (IsAuthenticated, operates on request.user)
    path("auth/me/profile", MeProfileView.as_view(), name="auth-me-profile"),
    path(
        "auth/me/deletion-request",
        MeDeletionRequestView.as_view(),
        name="auth-me-deletion-request",
    ),
    path(
        "auth/me/deletion-request/cancel",
        DeletionCancelView.as_view(),
        name="auth-me-deletion-cancel",
    ),
    path(
        "auth/me/deletion-status",
        DeletionStatusView.as_view(),
        name="auth-me-deletion-status",
    ),
    path("auth/me/export-csv", MeExportCSVView.as_view(), name="auth-me-export-csv"),
    path("admin/audit-logs", AuditLogListView.as_view(), name="audit-logs"),
    # Subadmin invitations (OTP-based enumeration-safe flow)
    path(
        "admin/subadmins/invite",
        SubadminInviteView.as_view(),
        name="subadmin-invite",
    ),
    path(
        "admin/subadmins/invite/verify",
        SubadminInviteVerifyView.as_view(),
        name="subadmin-invite-verify",
    ),
    # Admin user management
    path("admin/users", UserListView.as_view(), name="admin-users"),
    path("admin/users/<int:pk>", UserDetailView.as_view(), name="admin-user-detail"),
    path("admin/users/<int:pk>/ban", UserBanView.as_view(), name="admin-user-ban"),
    path(
        "admin/users/<int:pk>/reactivate",
        UserReactivateView.as_view(),
        name="admin-user-reactivate",
    ),
    path(
        "admin/users/<int:pk>/export-csv",
        UserExportCSVView.as_view(),
        name="admin-user-export-csv",
    ),
    path(
        "admin/users/<int:pk>/deletion-request",
        UserDeletionRequestView.as_view(),
        name="admin-user-deletion-request",
    ),
    path(
        "admin/users/<int:pk>/groups",
        UserGroupsView.as_view(),
        name="admin-user-groups",
    ),
    path(
        "admin/users/<int:pk>/permissions",
        UserPermissionsView.as_view(),
        name="admin-user-permissions",
    ),
    path(
        "admin/users/<int:pk>/activity",
        UserActivityView.as_view(),
        name="admin-user-activity",
    ),
    path("", include(router.urls)),
]
