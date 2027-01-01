import csv
import hashlib
import io

from django.conf import settings
from django.contrib.auth.password_validation import validate_password
from django.db import transaction
from django.db.models import Q
from django.http import HttpResponse
from django.utils import timezone
from rest_framework import status, viewsets
from rest_framework.exceptions import AuthenticationFailed
from rest_framework.permissions import AllowAny, BasePermission, IsAuthenticated
from rest_framework.response import Response
from rest_framework.throttling import AnonRateThrottle

from apps.accounts import services
from apps.accounts.models import EmailOTP, SubadminProfile, User
from apps.accounts.serializers import (
    BanSerializer,
    ChangePasswordSerializer,
    DeletionCancelSerializer,
    DeletionStatusSerializer,
    EmailOTPVerifySerializer,
    LoginSerializer,
    MeDeletionRequestSerializer,
    MeProfileSerializer,
    MeSerializer,
    PasswordResetConfirmSerializer,
    PasswordResetRequestSerializer,
    PermissionGroupSerializer,
    RegisterEmployeeSerializer,
    RegisterEmployerSerializer,
    SubadminInviteSerializer,
    SubadminInviteVerifySerializer,
    UserDeletionRequestSerializer,
    UserDetailSerializer,
    UserGroupsSerializer,
    UserListSerializer,
    UserPermissionsSerializer,
)
from apps.core.audit import record_audit
from apps.core.exceptions import (
    NotFoundError,
    PermissionDeniedError,
    TwodotsError,
    ValidationError,
)
from apps.core.permissions import (
    PERMISSION_CATALOGUE,
    HasNamedPermission,
    IsSuperadmin,
)
from apps.core.views import TwodotsAPIView
from apps.employees.models import EmployeeProfile
from apps.employers.models import EmployerProfile


def _client_ip(request):
    """Return the client IP used for audit hashing and Axes lockout keying.

    Precondition: in production the only edge is Caddy (the api service
    publishes no host ports) and Caddy runs without ``trusted_proxies``, so
    it discards any client-supplied X-Forwarded-For and sets the header from
    the direct client connection; the first XFF entry is then the real
    client. Where that topology does not hold (direct exposure, extra
    proxies) XFF is spoofable and this helper must not be trusted. Falls
    back to REMOTE_ADDR when XFF is absent/empty (dev, tests, direct calls).
    """
    forwarded_for = (request.META.get("HTTP_X_FORWARDED_FOR") or "").strip()
    if forwarded_for:
        return forwarded_for.split(",")[0].strip()
    return request.META.get("REMOTE_ADDR") or ""


def _ip_hash(request):
    # lightweight, non-reversible-ish hash of client address for audit
    return hashlib.sha256(_client_ip(request).encode()).hexdigest()[:64]


def _validate_group_codenames(actor, codenames):
    """Gate PermissionGroup codenames on catalogue + actor subset (TD-fixall-001).

    Mirrors the checks in ``services.assign_user_groups`` /
    ``assign_user_permissions``: codenames unknown to the catalogue are a
    400, and (for non-superactors) codenames outside the actor's effective
    permission set are a 403. Superadmins bypass the subset check.
    ``PermissionGroupSerializer`` performs the same catalogue validation;
    this is defense-in-depth at the view boundary so unknown codenames can
    never be silently dropped by the ``Permission`` lookup.
    """
    requested = list(codenames or [])
    unknown = sorted({c for c in requested if c not in PERMISSION_CATALOGUE})
    if unknown:
        raise ValidationError(
            "Unknown permission codenames.",
            fields={"codenames": f"Unknown codenames: {unknown}"},
        )
    if not services._is_superadmin_actor(actor):
        actor_codenames = services._effective_permission_codenames(actor) & set(
            PERMISSION_CATALOGUE
        )
        if not set(requested).issubset(actor_codenames):
            raise PermissionDeniedError(
                "You cannot assign permissions you do not hold."
            )


def _ensure_actor_may_manage_group(actor, group):
    """Ensure ``actor`` may manage ``group`` (TD-fixall-reviewer MINOR-2).

    A non-superadmin actor may only manage a group whose permissions are a
    subset of the actor's own effective catalogue permissions; otherwise the
    actor could escalate privileges by granting themselves permissions they do
    not hold. Superadmins bypass this check. Called before any group mutation
    (rename included) and before deletion.
    """
    if services._is_superadmin_actor(actor):
        return
    group_codenames = set(group.permissions.values_list("codename", flat=True))
    actor_codenames = services._effective_permission_codenames(actor) & set(
        PERMISSION_CATALOGUE
    )
    if not group_codenames.issubset(actor_codenames):
        raise PermissionDeniedError(
            "You cannot manage a group with permissions you do not hold."
        )


def _parse_pagination(request, default_size=20, max_size=50):
    page_raw = request.query_params.get("page", "")
    size_raw = request.query_params.get("page_size", "")
    page_raw = "" if page_raw is None else str(page_raw).strip()
    size_raw = "" if size_raw is None else str(size_raw).strip()

    if page_raw == "":
        page = 1
    else:
        try:
            page = int(page_raw)
        except (ValueError, TypeError):
            raise TwodotsError(
                "Invalid pagination parameters.",
                code="validation_error",
                status_code=status.HTTP_400_BAD_REQUEST,
            )
    if size_raw == "":
        size = default_size
    else:
        try:
            size = int(size_raw)
        except (ValueError, TypeError):
            raise TwodotsError(
                "Invalid pagination parameters.",
                code="validation_error",
                status_code=status.HTTP_400_BAD_REQUEST,
            )

    if page < 1 or size < 1:
        raise TwodotsError(
            "Invalid pagination parameters.",
            code="validation_error",
            status_code=status.HTTP_400_BAD_REQUEST,
        )
    if size > max_size:
        size = max_size
    return page, size


class CsrfTokenView(TwodotsAPIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    def get(self, request):
        from django.middleware.csrf import get_token

        token = get_token(request)
        return Response({"csrfToken": token})


class RegisterEmployeeView(TwodotsAPIView):
    permission_classes = [AllowAny]
    authentication_classes = []
    throttle_classes = [AnonRateThrottle]

    def post(self, request):
        ser = RegisterEmployeeSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        data = ser.validated_data
        email = data["email"].lower().strip()
        # Enumeration-safe: identical response whether the email is new or already
        # registered. Account creation is never confirmed in the body.
        user = services.register_employee(
            full_name=data["full_name"],
            email=email,
            password=data["password"],
            headline=data.get("headline", ""),
            city=data.get("city", ""),
            phone=data.get("phone", ""),
        )
        if user is not None:
            raw_otp = services.create_email_otp(
                email=email, purpose="registration", user=user
            )
            services.send_otp_email(email=email, otp=raw_otp, purpose="registration")
            record_audit(
                actor=user,
                action="account.email_otp_sent",
                target_type="user",
                target_id=user.id,
                metadata={"purpose": "registration"},
            )
        return Response(
            {
                "detail": "If an account exists for this email, you will receive next steps."
            },
            status=status.HTTP_200_OK,
        )


class RegisterEmployerView(TwodotsAPIView):
    permission_classes = [AllowAny]
    authentication_classes = []
    throttle_classes = [AnonRateThrottle]

    def post(self, request):
        ser = RegisterEmployerSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        data = ser.validated_data
        email = data["email"].lower().strip()
        # Enumeration-safe: identical response whether the email is new or already
        # registered. Account creation is never confirmed in the body.
        user = services.register_employer(
            full_name=data["full_name"],
            email=email,
            password=data["password"],
            company_name=data["company_name"],
            website=data.get("website", ""),
            address=data.get("address", ""),
            phone=data.get("phone", ""),
            contact_email=data.get("contact_email", ""),
        )
        if user is not None:
            raw_otp = services.create_email_otp(
                email=email, purpose="registration", user=user
            )
            services.send_otp_email(email=email, otp=raw_otp, purpose="registration")
            record_audit(
                actor=user,
                action="account.email_otp_sent",
                target_type="user",
                target_id=user.id,
                metadata={"purpose": "registration"},
            )
        return Response(
            {
                "detail": "If an account exists for this email, you will receive next steps."
            },
            status=status.HTTP_200_OK,
        )


class LoginView(TwodotsAPIView):
    permission_classes = [AllowAny]
    authentication_classes = []
    throttle_classes = [AnonRateThrottle]

    def post(self, request):
        ser = LoginSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        user = services.authenticate_user(
            request, ser.validated_data["email"], ser.validated_data["password"]
        )
        if user is None:
            raise AuthenticationFailed("Email or password is incorrect.")
        services.login_user(request, user)
        return Response(
            {
                "user": MeSerializer(user).data,
                "permissions": services.get_user_permissions(user),
            },
            status=status.HTTP_200_OK,
        )


class EmailOTPVerifyView(TwodotsAPIView):
    """Verify a 6-digit email OTP.

    Enumeration-safe: all failure outcomes return the same 400 response,
    never revealing whether an OTP exists for the email.
    """

    permission_classes = [AllowAny]
    authentication_classes = []
    throttle_classes = [AnonRateThrottle]

    def post(self, request):
        ser = EmailOTPVerifySerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        data = ser.validated_data
        email = data["email"].lower().strip()
        otp = data["otp"]
        purpose = data["purpose"]

        record = services.verify_email_otp(email=email, otp=otp, purpose=purpose)
        if record is None:
            return Response(
                {
                    "code": "validation_error",
                    "message": "Invalid or expired verification code.",
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        if purpose == "registration" and record.user_id:
            user = User.objects.filter(id=record.user_id).first()
            if user is not None and not user.is_active:
                user.is_active = True
                user.save(update_fields=["is_active"])
                record_audit(
                    actor=user,
                    action="account.email_verified",
                    target_type="user",
                    target_id=user.id,
                    metadata={"purpose": "registration"},
                )
            return Response(
                {"detail": "Email verified. You can now sign in."},
                status=status.HTTP_200_OK,
            )

        if purpose == EmailOTP.Purpose.ACCOUNT_DELETION:
            if not services.schedule_deletion_from_otp(record):
                return Response(
                    {
                        "code": "validation_error",
                        "message": "Invalid or expired verification code.",
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )
            return Response(
                {
                    "detail": (
                        "Account deletion scheduled. "
                        "You can cancel before the scheduled date."
                    )
                },
                status=status.HTTP_200_OK,
            )

        return Response(
            {"detail": "Verification code confirmed."},
            status=status.HTTP_200_OK,
        )


class EmailOTPTestRetrieveView(TwodotsAPIView):
    """DEBUG-only test endpoint: retrieve the latest unverified OTP for an email.

    Intended for end-to-end browser testing of OTP-dependent flows
    (registration, login, account deletion). OTPs are stored as SHA-256 hashes,
    so the raw code is only available because ``create_email_otp`` stores it in
    the DEBUG-only ``raw_otp`` field.

    Never available in production: returns 404 whenever settings.DEBUG is False.
    """

    permission_classes = [AllowAny]
    authentication_classes = []

    def get(self, request, email):
        if not settings.DEBUG:
            raise NotFoundError("Not found")

        email = (email or "").lower().strip()
        record = (
            EmailOTP.objects.filter(
                email=email,
                used_at__isnull=True,
                expires_at__gt=timezone.now(),
                attempts__lt=5,
            )
            .order_by("-created_at")
            .first()
        )
        if record is None or record.raw_otp is None:
            raise NotFoundError("Not found")

        return Response({"otp": record.raw_otp}, status=status.HTTP_200_OK)


class LogoutView(TwodotsAPIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        services.logout_user(request)
        return Response({"detail": "Logged out."}, status=status.HTTP_200_OK)


class MeView(TwodotsAPIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response(
            {
                "user": MeSerializer(request.user).data,
                "permissions": services.get_user_permissions(request.user),
            },
            status=status.HTTP_200_OK,
        )

    def patch(self, request):
        ser = ChangePasswordSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        user = request.user
        if not user.check_password(ser.validated_data["current_password"]):
            raise AuthenticationFailed("Email or password is incorrect.")
        validate_password(ser.validated_data["password"], user)
        user.set_password(ser.validated_data["password"])
        user.save()
        record_audit(
            actor=user,
            action="account.password_changed",
            target_type="user",
            target_id=user.id,
        )
        from django.contrib.auth import update_session_auth_hash

        update_session_auth_hash(request, user)
        return Response(
            {
                "user": MeSerializer(user).data,
                "permissions": services.get_user_permissions(user),
            },
            status=status.HTTP_200_OK,
        )


class PasswordResetRequestView(TwodotsAPIView):
    permission_classes = [AllowAny]
    authentication_classes = []
    throttle_classes = [AnonRateThrottle]

    def post(self, request):
        ser = PasswordResetRequestSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        email = ser.validated_data["email"].lower().strip()
        # Enumeration-safe: create + send OTP regardless of whether a user exists.
        user = User.objects.filter(email=email).first()
        raw_otp = services.create_email_otp(
            email=email, purpose="password_reset", user=user
        )
        services.send_otp_email(email=email, otp=raw_otp, purpose="password_reset")
        record_audit(
            actor=user,
            action="password_reset.otp_sent",
            target_type="user",
            target_id=user.id if user else None,
            metadata={
                "email_hash": hashlib.sha256(email.encode()).hexdigest(),
                "purpose": "password_reset",
            },
        )
        return Response(
            {
                "detail": "If an account exists for this email, you will receive next steps."
            },
            status=status.HTTP_200_OK,
        )


class PasswordResetConfirmView(TwodotsAPIView):
    permission_classes = [AllowAny]
    authentication_classes = []
    throttle_classes = [AnonRateThrottle]

    def post(self, request):
        ser = PasswordResetConfirmSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        data = ser.validated_data
        email = data["email"].lower().strip()
        otp = data["otp"]

        user = None
        # Verify the OTP and change the password atomically: if the password
        # write fails, the OTP single-use marking is rolled back so the OTP is
        # not consumed without a successful reset.
        with transaction.atomic():
            record = services.verify_email_otp(
                email=email, otp=otp, purpose="password_reset"
            )
            if record is not None and record.user_id is not None:
                user = (
                    User.objects.select_for_update().filter(id=record.user_id).first()
                )
                if user is not None and user.is_active:
                    user.set_password(data["password"])
                    user.save(update_fields=["password"])
                elif user is not None:
                    # Inactive user with a valid OTP must not reset their
                    # password. Set user to None so the generic 400 path is
                    # taken (enumeration-safe; no false success or audit).
                    user = None

        if user is None:
            return Response(
                {
                    "code": "validation_error",
                    "message": "Invalid or expired verification code.",
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        record_audit(
            actor=user,
            action="password_reset.completed",
            target_type="user",
            target_id=user.id,
        )
        return Response(
            {"detail": "Password has been reset."}, status=status.HTTP_200_OK
        )


# --- Permission group / Subadmin administration ---


class PermissionGroupViewSet(viewsets.ViewSet):
    permission_classes = [IsAuthenticated, HasNamedPermission]
    required_permission = "manage_permission_groups"

    def list(self, request):
        from django.contrib.auth.models import Group

        qs = Group.objects.all().order_by("name")
        out = []
        for g in qs:
            out.append(
                {
                    "id": g.id,
                    "name": g.name,
                    "codenames": sorted(
                        g.permissions.values_list("codename", flat=True)
                    ),
                }
            )
        return Response(out)

    def create(self, request):
        ser = PermissionGroupSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        data = ser.validated_data
        from django.contrib.auth.models import Group, Permission

        codenames = data.get("codenames", [])
        _validate_group_codenames(request.user, codenames)
        with transaction.atomic():
            group = Group.objects.create(name=data["name"])
            permission_q = Q()
            for cn in codenames:
                permission_q |= Q(
                    codename=cn,
                    content_type__app_label=PERMISSION_CATALOGUE[cn][0],
                )
            perms = (
                Permission.objects.filter(permission_q).distinct()
                if codenames
                else Permission.objects.none()
            )
            group.permissions.set(perms)
            record_audit(
                actor=request.user,
                action="permission_group.created",
                target_type="group",
                target_id=group.id,
                metadata={"name": group.name, "codenames": codenames},
                ip_hash=_ip_hash(request),
                fail_closed=True,
            )
        return Response(
            {"id": group.id, "name": group.name, "codenames": codenames},
            status=status.HTTP_201_CREATED,
        )

    def retrieve(self, request, pk=None):
        from django.contrib.auth.models import Group

        try:
            g = Group.objects.get(pk=pk)
        except Group.DoesNotExist:
            raise TwodotsError(
                "Group not found",
                code="not_found",
                status_code=status.HTTP_404_NOT_FOUND,
            )
        return Response(
            {
                "id": g.id,
                "name": g.name,
                "codenames": sorted(g.permissions.values_list("codename", flat=True)),
            }
        )

    def partial_update(self, request, pk=None):
        from django.contrib.auth.models import Group, Permission

        try:
            g = Group.objects.get(pk=pk)
        except Group.DoesNotExist:
            raise TwodotsError(
                "Group not found",
                code="not_found",
                status_code=status.HTTP_404_NOT_FOUND,
            )
        ser = PermissionGroupSerializer(data=request.data, partial=True)
        ser.is_valid(raise_exception=True)
        data = ser.validated_data
        if "codenames" in data:
            _validate_group_codenames(request.user, data["codenames"])
        _ensure_actor_may_manage_group(request.user, g)
        with transaction.atomic():
            if "name" in data:
                g.name = data["name"]
                g.save(update_fields=["name"])
            if "codenames" in data:
                codenames = data["codenames"]
                permission_q = Q()
                for cn in codenames:
                    permission_q |= Q(
                        codename=cn,
                        content_type__app_label=PERMISSION_CATALOGUE[cn][0],
                    )
                perms = (
                    Permission.objects.filter(permission_q).distinct()
                    if codenames
                    else Permission.objects.none()
                )
                g.permissions.set(perms)
            if "codenames" in data:
                audited_codenames = data["codenames"]
            else:
                audited_codenames = sorted(
                    g.permissions.values_list("codename", flat=True)
                )
            record_audit(
                actor=request.user,
                action="permission_group.updated",
                target_type="group",
                target_id=g.id,
                metadata={"name": g.name, "codenames": audited_codenames},
                ip_hash=_ip_hash(request),
                fail_closed=True,
            )
        return Response(
            {
                "id": g.id,
                "name": g.name,
                "codenames": sorted(g.permissions.values_list("codename", flat=True)),
            }
        )

    def destroy(self, request, pk=None):
        from django.contrib.auth.models import Group

        try:
            g = Group.objects.get(pk=pk)
        except Group.DoesNotExist:
            raise TwodotsError(
                "Group not found",
                code="not_found",
                status_code=status.HTTP_404_NOT_FOUND,
            )
        _ensure_actor_may_manage_group(request.user, g)
        with transaction.atomic():
            g.delete()
            record_audit(
                actor=request.user,
                action="permission_group.deleted",
                target_type="group",
                target_id=pk,
                metadata={"deleted": True},
                ip_hash=_ip_hash(request),
                fail_closed=True,
            )
        return Response(status=status.HTTP_204_NO_CONTENT)


class SubadminViewSet(viewsets.ViewSet):
    permission_classes = [IsAuthenticated, HasNamedPermission]
    required_permission = "manage_subadmins"

    def list(self, request):
        users = User.objects.filter(role=User.Role.SUBADMIN).order_by("email")
        out = []
        for u in users:
            out.append(
                {
                    "id": u.id,
                    "email": u.email,
                    "full_name": u.full_name,
                    "is_active": u.is_active,
                    "group_ids": list(u.groups.values_list("id", flat=True)),
                    "codenames": sorted(u.get_all_permissions()),
                }
            )
        return Response(out)

    def create(self, request):
        data = request.data
        email = (data.get("email") or "").lower().strip()
        full_name = data.get("full_name") or ""
        password = data.get("password") or ""
        group_ids = data.get("group_ids") or []
        if not email or not full_name:
            raise TwodotsError(
                "Email and full name are required.",
                code="validation_error",
                status_code=status.HTTP_400_BAD_REQUEST,
            )
        if User.objects.filter(email=email).exists():
            raise TwodotsError(
                "An account with this email already exists.",
                code="E202",
                status_code=status.HTTP_400_BAD_REQUEST,
            )
        with transaction.atomic():
            user = User.objects.create_user(
                email=email,
                password=password or None,
                full_name=full_name,
                role=User.Role.SUBADMIN,
            )
            if not password:
                user.set_unusable_password()
                user.save(update_fields=["password"])
            SubadminProfile.objects.create(user=user, created_by=request.user)
            if group_ids:
                services.assign_user_groups(
                    user=user, group_ids=group_ids, actor=request.user
                )
        record_audit(
            actor=request.user,
            action="subadmin.assigned",
            target_type="user",
            target_id=user.id,
            metadata={"group_ids": group_ids},
            ip_hash=_ip_hash(request),
        )
        return Response(
            {
                "id": user.id,
                "email": user.email,
                "full_name": user.full_name,
                "group_ids": group_ids,
            },
            status=status.HTTP_201_CREATED,
        )

    def partial_update(self, request, pk=None):
        try:
            user = User.objects.get(pk=pk, role=User.Role.SUBADMIN)
        except User.DoesNotExist:
            raise TwodotsError(
                "Subadmin not found",
                code="not_found",
                status_code=status.HTTP_404_NOT_FOUND,
            )
        data = request.data
        if "is_active" in data:
            user.is_active = bool(data["is_active"])
            user.save(update_fields=["is_active"])
            record_audit(
                actor=request.user,
                action="user.banned" if not user.is_active else "user.reactivated",
                target_type="user",
                target_id=user.id,
                metadata={"user_id": user.id},
                ip_hash=_ip_hash(request),
            )
        if "group_ids" in data:
            services.assign_user_groups(
                user=user, group_ids=data.get("group_ids") or [], actor=request.user
            )
            record_audit(
                actor=request.user,
                action="subadmin.assigned",
                target_type="user",
                target_id=user.id,
                metadata={"group_ids": data.get("group_ids")},
                ip_hash=_ip_hash(request),
            )
        return Response(
            {
                "id": user.id,
                "email": user.email,
                "full_name": user.full_name,
                "is_active": user.is_active,
                "group_ids": list(user.groups.values_list("id", flat=True)),
            }
        )


# --- Subadmin invitation & admin user management ---


class SubadminInviteView(TwodotsAPIView):
    """Create a subadmin invitation, email a 6-digit OTP.

    Enumeration-safe: returns the same response whether or not a user already
    exists for the email. The raw OTP is never returned to the client — it is
    delivered by email only.
    """

    permission_classes = [IsAuthenticated, HasNamedPermission]
    required_permission = "manage_subadmins"

    def post(self, request):
        ser = SubadminInviteSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        data = ser.validated_data
        email = data["email"].lower().strip()
        full_name = data.get("full_name") or ""
        # Raw OTP returned by the service is for internal email delivery only;
        # it is deliberately NOT included in the response.
        services.invite_subadmin(
            email=email, full_name=full_name, invited_by=request.user
        )
        return Response(
            {
                "detail": (
                    "Invitation sent. If an invitation exists for this email, "
                    "the activation code has been delivered."
                )
            },
            status=status.HTTP_201_CREATED,
        )


class SubadminInviteVerifyView(TwodotsAPIView):
    """Verify an invitation OTP, set a password, and activate the subadmin.

    The invitee is not yet a subadmin and may be unauthenticated, so the OTP
    itself authorizes the action (invitation existence + OTP match are validated
    by the serializer/service). No manage_subadmins permission is required.
    """

    permission_classes = [AllowAny]

    def post(self, request):
        ser = SubadminInviteVerifySerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        data = ser.validated_data
        user = services.verify_subadmin_invitation(
            email=data["email"],
            otp=data["otp"],
            password=data["password"],
            full_name=data.get("full_name") or "",
            actor=request.user,
        )
        return Response(
            {
                "id": user.id,
                "email": user.email,
                "full_name": user.full_name,
                "role": user.role,
                "is_active": user.is_active,
            },
            status=status.HTTP_200_OK,
        )


class HasUserListPermission(BasePermission):
    """Allow broad user access or the narrower role-specific list permission."""

    def has_permission(self, request, view):
        user = request.user
        if not user or not user.is_authenticated or not user.is_active:
            return False
        if getattr(user, "is_superadmin", False):
            return True

        role_permissions = {
            User.Role.EMPLOYEE: "view_employees",
            User.Role.EMPLOYER: "view_employers",
        }
        requested_role = request.query_params.get("role")
        allowed_codenames = {"view_users"}
        if requested_role in role_permissions:
            allowed_codenames.add(role_permissions[requested_role])
        return bool(services._effective_permission_codenames(user) & allowed_codenames)


class UserListView(TwodotsAPIView):
    """List users, optionally filtered by role and searched by email/full_name."""

    permission_classes = [IsAuthenticated, HasUserListPermission]

    def get(self, request):
        qs = User.objects.all().order_by("email")
        role = request.query_params.get("role")
        if role:
            qs = qs.filter(role=role)
        search = request.query_params.get("search")
        if search:
            qs = qs.filter(Q(email__icontains=search) | Q(full_name__icontains=search))
        qs = qs.select_related(
            "employee_profile", "employer_profile", "subadmin_profile"
        )

        results = []
        for u in qs:
            headline = None
            company_name = None
            if u.role == User.Role.EMPLOYEE:
                try:
                    headline = u.employee_profile.headline
                except EmployeeProfile.DoesNotExist:
                    pass
            elif u.role == User.Role.EMPLOYER:
                try:
                    company_name = u.employer_profile.company_name
                except EmployerProfile.DoesNotExist:
                    pass
            results.append(
                {
                    "id": u.id,
                    "email": u.email,
                    "full_name": u.full_name,
                    "role": u.role,
                    "is_active": u.is_active,
                    "last_login": u.last_login,
                    "date_joined": u.date_joined,
                    "headline": headline,
                    "company_name": company_name,
                }
            )
        return Response(UserListSerializer(results, many=True).data)


class UserDetailView(TwodotsAPIView):
    """Retrieve a user's profile detail; DELETE is dev-only hard delete."""

    permission_classes = [IsAuthenticated, HasNamedPermission]
    required_permission = "view_users"

    def check_permissions(self, request):
        # DELETE (dev delete) requires manage_users; GET requires view_users.
        if request.method == "DELETE":
            self.required_permission = "manage_users"
        return super().check_permissions(request)

    def get(self, request, pk):
        try:
            u = User.objects.select_related(
                "employee_profile", "employer_profile", "subadmin_profile"
            ).get(pk=pk)
        except User.DoesNotExist:
            raise TwodotsError(
                "User not found",
                code="not_found",
                status_code=status.HTTP_404_NOT_FOUND,
            )

        from django.contrib.auth.models import Permission

        available_permissions = [
            {
                "id": p.id,
                "codename": p.codename,
                "description": PERMISSION_CATALOGUE[p.codename][1],
            }
            for p in Permission.objects.filter(
                codename__in=PERMISSION_CATALOGUE.keys()
            ).order_by("codename")
        ]
        can_view_pii = request.user.has_perm("accounts.view_user_pii")

        data = {
            "id": u.id,
            "email": u.email,
            "full_name": u.full_name,
            "role": u.role,
            "is_active": u.is_active,
            "date_joined": u.date_joined,
            "last_login": u.last_login,
            "deletion_scheduled_at": u.deletion_scheduled_at,
            "deletion_reason": u.deletion_reason,
            "group_ids": list(u.groups.values_list("id", flat=True)),
            "direct_permission_ids": list(
                u.user_permissions.values_list("id", flat=True)
            ),
            "available_permissions": available_permissions,
        }
        if can_view_pii:
            data["phone"] = u.phone
        if u.role == User.Role.EMPLOYEE:
            try:
                p = u.employee_profile
                employee_data = {
                    "headline": p.headline,
                    "summary": p.summary,
                    "experience_months": p.experience_months,
                    "expected_salary_paise": p.expected_salary_paise,
                    "job_status": p.job_status,
                }
                if can_view_pii:
                    employee_data["city"] = p.city
                    employee_data["country"] = p.country
                data.update(employee_data)
            except EmployeeProfile.DoesNotExist:
                pass
        elif u.role == User.Role.EMPLOYER:
            try:
                p = u.employer_profile
                employer_data = {
                    "company_name": p.company_name,
                    "website": p.website,
                    "industry": p.industry,
                    "description": p.description,
                }
                if can_view_pii:
                    employer_data["contact_person"] = p.contact_person
                    employer_data["contact_email"] = p.email
                    employer_data["phone_profile"] = p.phone
                    employer_data["address"] = p.address
                data.update(employer_data)
            except EmployerProfile.DoesNotExist:
                pass
        return Response(UserDetailSerializer(data).data)

    def delete(self, request, pk):
        """Dev-only hard delete of a user and profile. Needs manage_users + DEBUG."""

        if not settings.DEBUG:
            raise TwodotsError(
                "Dev delete is only available in development",
                code="permission_denied",
                status_code=status.HTTP_403_FORBIDDEN,
            )
        try:
            u = User.objects.get(pk=pk)
        except User.DoesNotExist:
            raise TwodotsError(
                "User not found",
                code="not_found",
                status_code=status.HTTP_404_NOT_FOUND,
            )
        if u.id == request.user.id:
            raise TwodotsError(
                "You cannot delete yourself",
                code="validation_error",
                status_code=status.HTTP_400_BAD_REQUEST,
            )
        with transaction.atomic():
            # Profiles use PROTECT on the user FK; delete them first.
            EmployeeProfile.objects.filter(user=u).delete()
            EmployerProfile.objects.filter(user=u).delete()
            SubadminProfile.objects.filter(user=u).delete()
            u.delete()
        record_audit(
            actor=request.user,
            action="user.deleted",
            target_type="user",
            target_id=str(pk),
            metadata={"deleted_user_id": pk},
            ip_hash=_ip_hash(request),
        )
        return Response(status=status.HTTP_204_NO_CONTENT)


class UserBanView(TwodotsAPIView):
    """Ban a user (is_active=False). Requires manage_users."""

    permission_classes = [IsAuthenticated, HasNamedPermission]
    required_permission = "manage_users"

    def patch(self, request, pk):
        try:
            u = User.objects.get(pk=pk)
        except User.DoesNotExist:
            raise TwodotsError(
                "User not found",
                code="not_found",
                status_code=status.HTTP_404_NOT_FOUND,
            )
        if u.id == request.user.id:
            raise TwodotsError(
                "You cannot ban yourself",
                code="validation_error",
                status_code=status.HTTP_400_BAD_REQUEST,
            )
        ser = BanSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        reason = ser.validated_data.get("reason", "")
        with transaction.atomic():
            u.is_active = False
            u.session_version = (u.session_version or 0) + 1
            u.save(update_fields=["is_active", "session_version"])
        record_audit(
            actor=request.user,
            action="user.banned",
            target_type="user",
            target_id=u.id,
            metadata={"user_id": u.id, "reason": reason},
            ip_hash=_ip_hash(request),
        )
        return Response(
            {"id": u.id, "email": u.email, "is_active": False},
            status=status.HTTP_200_OK,
        )


class UserReactivateView(TwodotsAPIView):
    """Reactivate a user (is_active=True). Requires manage_users."""

    permission_classes = [IsAuthenticated, HasNamedPermission]
    required_permission = "manage_users"

    def patch(self, request, pk):
        try:
            u = User.objects.get(pk=pk)
        except User.DoesNotExist:
            raise TwodotsError(
                "User not found",
                code="not_found",
                status_code=status.HTTP_404_NOT_FOUND,
            )
        with transaction.atomic():
            u.is_active = True
            u.save(update_fields=["is_active"])
        record_audit(
            actor=request.user,
            action="user.reactivated",
            target_type="user",
            target_id=u.id,
            metadata={"user_id": u.id},
            ip_hash=_ip_hash(request),
        )
        return Response(
            {"id": u.id, "email": u.email, "is_active": True},
            status=status.HTTP_200_OK,
        )


class UserExportCSVView(TwodotsAPIView):
    """Export a user's profile data as a CSV download. Requires export_user_data."""

    permission_classes = [IsAuthenticated, HasNamedPermission]
    required_permission = "export_user_data"

    def get(self, request, pk):
        try:
            u = User.objects.select_related("employee_profile", "employer_profile").get(
                pk=pk
            )
        except User.DoesNotExist:
            raise TwodotsError(
                "User not found",
                code="not_found",
                status_code=status.HTTP_404_NOT_FOUND,
            )

        services.create_export_request(user=u, requested_by=request.user)

        rows = [
            ["field", "value"],
            ["email", u.email],
            ["full_name", u.full_name],
            ["role", u.role],
        ]
        if u.role == User.Role.EMPLOYEE:
            try:
                p = u.employee_profile
                rows += [
                    ["headline", p.headline],
                    ["summary", p.summary],
                    ["city", p.city],
                    ["country", p.country],
                    ["experience_months", p.experience_months or ""],
                    ["expected_salary_paise", p.expected_salary_paise or ""],
                    ["job_status", p.job_status],
                ]
            except EmployeeProfile.DoesNotExist:
                pass
        elif u.role == User.Role.EMPLOYER:
            try:
                p = u.employer_profile
                rows += [
                    ["company_name", p.company_name],
                    ["contact_person", p.contact_person],
                    ["contact_email", p.email],
                    ["phone", p.phone],
                    ["address", p.address],
                    ["website", p.website],
                    ["industry", p.industry],
                    ["description", p.description],
                ]
            except EmployerProfile.DoesNotExist:
                pass

        buf = io.StringIO()
        writer = csv.writer(buf)
        writer.writerows(rows)
        response = HttpResponse(buf.getvalue(), content_type="text/csv")
        response["Content-Disposition"] = (
            f'attachment; filename="user_{u.id}_profile.csv"'
        )
        return response


class UserDeletionRequestView(TwodotsAPIView):
    """Create an audited user deletion request (status=pending). Requires request_user_deletion.

    Does NOT delete the user; execution is a separate, future step.
    """

    permission_classes = [IsAuthenticated, HasNamedPermission]
    required_permission = "request_user_deletion"

    def post(self, request, pk):
        try:
            u = User.objects.get(pk=pk)
        except User.DoesNotExist:
            raise TwodotsError(
                "User not found",
                code="not_found",
                status_code=status.HTTP_404_NOT_FOUND,
            )
        ser = UserDeletionRequestSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        services.create_deletion_request(
            user=u,
            requested_by=request.user,
            reason=ser.validated_data.get("reason", ""),
        )
        return Response(
            {"detail": "Deletion request created", "status": "pending"},
            status=status.HTTP_201_CREATED,
        )


class AuditLogListView(TwodotsAPIView):
    permission_classes = [IsAuthenticated, HasNamedPermission]
    required_permission = "view_audit_logs"

    def get(self, request):
        from apps.audit.models import AuditLog

        qs = AuditLog.objects.all()
        action = request.query_params.get("action")
        if action:
            qs = qs.filter(action_code=action)
        page, size = _parse_pagination(request)
        offset = (page - 1) * size
        total = qs.count()
        items = qs[offset : offset + size]
        return Response(
            {
                "count": total,
                "results": [
                    {
                        "id": a.id,
                        "action_code": a.action_code,
                        "actor_id": a.actor_id,
                        "target_type": a.target_type,
                        "target_id": a.target_id,
                        "metadata": a.metadata,
                        "created_at": a.created_at.isoformat(),
                    }
                    for a in items
                ],
            }
        )


# --- TD-USER-MGMT-002: self-profile management ---


class MeProfileView(TwodotsAPIView):
    """Get/Patch the authenticated user's own profile. IsAuthenticated only."""

    permission_classes = [IsAuthenticated]

    def _profile_data(self, u):
        data = {
            "id": u.id,
            "email": u.email,
            "full_name": u.full_name,
            "phone": u.phone,
            "role": u.role,
            "is_active": u.is_active,
            "date_joined": u.date_joined,
            "last_login": u.last_login,
        }
        if u.role == User.Role.EMPLOYEE:
            try:
                p = u.employee_profile
                data.update(
                    {
                        "headline": p.headline,
                        "summary": p.summary,
                        "city": p.city,
                        "country": p.country,
                        "experience_months": p.experience_months,
                        "expected_salary_paise": p.expected_salary_paise,
                        "job_status": p.job_status,
                    }
                )
            except EmployeeProfile.DoesNotExist:
                pass
        elif u.role == User.Role.EMPLOYER:
            try:
                p = u.employer_profile
                data.update(
                    {
                        "company_name": p.company_name,
                        "contact_person": p.contact_person,
                        "contact_email": p.email,
                        "phone_profile": p.phone,
                        "address": p.address,
                        "website": p.website,
                        "industry": p.industry,
                        "description": p.description,
                    }
                )
            except EmployerProfile.DoesNotExist:
                pass
        return data

    def get(self, request):
        return Response(MeProfileSerializer(self._profile_data(request.user)).data)

    def patch(self, request):
        u = request.user
        ser = MeProfileSerializer(data=request.data, partial=True)
        ser.is_valid(raise_exception=True)
        data = ser.validated_data

        updated_fields = []
        with transaction.atomic():
            if "full_name" in data:
                u.full_name = data["full_name"]
                updated_fields.append("full_name")
            if "phone" in data:
                u.phone = data["phone"]
                updated_fields.append("phone")
            if updated_fields:
                u.save(update_fields=updated_fields)

            profile_updated = []
            if u.role == User.Role.EMPLOYEE:
                try:
                    p = u.employee_profile
                except EmployeeProfile.DoesNotExist:
                    p = None
                if p is not None:
                    for field in (
                        "headline",
                        "summary",
                        "city",
                        "country",
                        "experience_months",
                        "expected_salary_paise",
                        "job_status",
                    ):
                        if field in data:
                            setattr(p, field, data[field])
                            profile_updated.append(field)
                    p.save()
            elif u.role == User.Role.EMPLOYER:
                try:
                    p = u.employer_profile
                except EmployerProfile.DoesNotExist:
                    p = None
                if p is not None:
                    field_map = {
                        "company_name": "company_name",
                        "contact_person": "contact_person",
                        "contact_email": "email",
                        "phone_profile": "phone",
                        "address": "address",
                        "website": "website",
                        "industry": "industry",
                        "description": "description",
                    }
                    for api_field, model_field in field_map.items():
                        if api_field in data:
                            setattr(p, model_field, data[api_field])
                            profile_updated.append(api_field)
                    p.save()

        record_audit(
            actor=request.user,
            action="user.profile_updated",
            target_type="user",
            target_id=u.id,
            metadata={"updated_fields": updated_fields + profile_updated},
        )
        return Response(
            MeProfileSerializer(self._profile_data(u)).data, status=status.HTTP_200_OK
        )


class MeDeletionRequestView(TwodotsAPIView):
    """Request deletion of the authenticated user's own account. IsAuthenticated only."""

    permission_classes = [IsAuthenticated]

    def post(self, request):
        ser = MeDeletionRequestSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        services.request_own_deletion(
            user=request.user, reason=ser.validated_data.get("reason", "")
        )
        return Response(
            {
                "detail": (
                    "Deletion request created. "
                    "A verification code has been sent to your email."
                ),
                "status": "pending",
            },
            status=status.HTTP_201_CREATED,
        )


class DeletionStatusView(TwodotsAPIView):
    """Get the authenticated user's own account deletion status. IsAuthenticated only."""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        payload = services.get_deletion_status(request.user)
        return Response(
            DeletionStatusSerializer(payload).data,
            status=status.HTTP_200_OK,
        )


class DeletionCancelView(TwodotsAPIView):
    """Cancel the authenticated user's scheduled/pending account deletion."""

    permission_classes = [IsAuthenticated]

    def post(self, request):
        ser = DeletionCancelSerializer(data=request.data or {})
        ser.is_valid(raise_exception=True)
        payload = services.cancel_deletion(
            user=request.user,
            actor=request.user,
            reason=ser.validated_data.get("reason", ""),
        )
        return Response(
            DeletionStatusSerializer(payload).data,
            status=status.HTTP_200_OK,
        )


class MeExportCSVView(TwodotsAPIView):
    """Export the authenticated user's own profile as CSV. IsAuthenticated only."""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        csv_content = services.export_user_csv(
            user=request.user, requested_by=request.user
        )
        response = HttpResponse(csv_content, content_type="text/csv")
        response["Content-Disposition"] = (
            f'attachment; filename="user_{request.user.id}_profile.csv"'
        )
        return response


# --- TD-USER-MGMT-002: admin user group / permission / activity management ---


class UserGroupsView(TwodotsAPIView):
    """Assign/replace Django groups for a user. Superadmin-only."""

    permission_classes = [IsAuthenticated, IsSuperadmin]

    def patch(self, request, pk):
        try:
            u = User.objects.get(pk=pk)
        except User.DoesNotExist:
            raise TwodotsError(
                "User not found",
                code="not_found",
                status_code=status.HTTP_404_NOT_FOUND,
            )
        ser = UserGroupsSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        services.assign_user_groups(
            user=u, group_ids=ser.validated_data["group_ids"], actor=request.user
        )
        return Response(
            {"id": u.id, "group_ids": list(u.groups.values_list("id", flat=True))},
            status=status.HTTP_200_OK,
        )


class UserPermissionsView(TwodotsAPIView):
    """Assign/replace direct user permissions. Superadmin-only."""

    permission_classes = [IsAuthenticated, IsSuperadmin]

    def patch(self, request, pk):
        try:
            u = User.objects.get(pk=pk)
        except User.DoesNotExist:
            raise TwodotsError(
                "User not found",
                code="not_found",
                status_code=status.HTTP_404_NOT_FOUND,
            )
        ser = UserPermissionsSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        services.assign_user_permissions(
            user=u,
            permission_ids=ser.validated_data["permission_ids"],
            actor=request.user,
        )
        return Response(
            {
                "id": u.id,
                "codenames": sorted(
                    u.user_permissions.values_list("codename", flat=True)
                ),
            },
            status=status.HTTP_200_OK,
        )


class UserActivityView(TwodotsAPIView):
    """Audit log entries where the actor is the target user. Requires view_audit_logs."""

    permission_classes = [IsAuthenticated, HasNamedPermission]
    required_permission = "view_audit_logs"

    def get(self, request, pk):
        try:
            u = User.objects.get(pk=pk)
        except User.DoesNotExist:
            raise TwodotsError(
                "User not found",
                code="not_found",
                status_code=status.HTTP_404_NOT_FOUND,
            )
        from apps.audit.models import AuditLog

        qs = AuditLog.objects.filter(actor_id=u.id)
        page, size = _parse_pagination(request)
        offset = (page - 1) * size
        total = qs.count()
        items = qs[offset : offset + size]
        return Response(
            {
                "count": total,
                "results": [
                    {
                        "id": a.id,
                        "action_code": a.action_code,
                        "actor_id": a.actor_id,
                        "target_type": a.target_type,
                        "target_id": a.target_id,
                        "metadata": a.metadata,
                        "created_at": a.created_at.isoformat(),
                    }
                    for a in items
                ],
            }
        )
