import hashlib

from django.contrib.auth.password_validation import validate_password
from django.db import transaction
from rest_framework import status, viewsets
from rest_framework.exceptions import AuthenticationFailed
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.throttling import AnonRateThrottle

from apps.accounts import services
from apps.accounts.models import SubadminProfile, User
from apps.accounts.serializers import (
    ChangePasswordSerializer,
    EmailOTPVerifySerializer,
    LoginSerializer,
    MeSerializer,
    PasswordResetConfirmSerializer,
    PasswordResetRequestSerializer,
    PermissionGroupSerializer,
    RegisterEmployeeSerializer,
    RegisterEmployerSerializer,
)
from apps.core.audit import record_audit
from apps.core.exceptions import TwodotsError
from apps.core.permissions import (
    HasNamedPermission,
)
from apps.core.views import TwodotsAPIView


def _ip_hash(request):
    # lightweight, non-reversible-ish hash of remote address for audit
    return hashlib.sha256((request.META.get("REMOTE_ADDR") or "").encode()).hexdigest()[:64]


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
            {"detail": "If an account exists for this email, you will receive next steps."},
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
            {"detail": "If an account exists for this email, you will receive next steps."},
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
            {"user": MeSerializer(user).data, "permissions": services.get_user_permissions(user)},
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
                    "error": {
                        "code": "validation_error",
                        "message": "Invalid or expired verification code.",
                    }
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

        return Response(
            {"detail": "Verification code confirmed."},
            status=status.HTTP_200_OK,
        )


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
        from django.contrib.auth import update_session_auth_hash

        update_session_auth_hash(request, user)
        return Response(
            {"user": MeSerializer(user).data, "permissions": services.get_user_permissions(user)},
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
        raw_otp = services.create_email_otp(email=email, purpose="password_reset", user=user)
        services.send_otp_email(email=email, otp=raw_otp, purpose="password_reset")
        record_audit(
            actor=user,
            action="password_reset.otp_sent",
            target_type="user",
            target_id=user.id if user else None,
            metadata={"email": email, "purpose": "password_reset"},
        )
        return Response(
            {"detail": "If an account exists for this email, you will receive next steps."},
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
                user = User.objects.select_for_update().filter(
                    id=record.user_id
                ).first()
                if user is not None:
                    user.set_password(data["password"])
                    user.save(update_fields=["password"])

        if user is None:
            return Response(
                {
                    "error": {
                        "code": "validation_error",
                        "message": "Invalid or expired verification code.",
                    }
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        record_audit(
            actor=user,
            action="password_reset.completed",
            target_type="user",
            target_id=user.id,
        )
        return Response({"detail": "Password has been reset."}, status=status.HTTP_200_OK)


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
                    "codenames": sorted(g.permissions.values_list("codename", flat=True)),
                }
            )
        return Response(out)

    def create(self, request):
        ser = PermissionGroupSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        data = ser.validated_data
        from django.contrib.auth.models import Group, Permission

        group = Group.objects.create(name=data["name"])
        perms = Permission.objects.filter(codename__in=data.get("codenames", []))
        group.permissions.set(perms)
        record_audit(
            actor=request.user,
            action="permission_group.updated",
            target_type="group",
            target_id=group.id,
            metadata={"name": group.name, "codenames": data.get("codenames", [])},
            ip_hash=_ip_hash(request),
        )
        return Response(
            {"id": group.id, "name": group.name, "codenames": data.get("codenames", [])},
            status=status.HTTP_201_CREATED,
        )

    def retrieve(self, request, pk=None):
        from django.contrib.auth.models import Group

        try:
            g = Group.objects.get(pk=pk)
        except Group.DoesNotExist:
            raise TwodotsError(
                "Group not found", code="not_found", status_code=status.HTTP_404_NOT_FOUND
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
                "Group not found", code="not_found", status_code=status.HTTP_404_NOT_FOUND
            )
        ser = PermissionGroupSerializer(data=request.data, partial=True)
        ser.is_valid(raise_exception=True)
        data = ser.validated_data
        if "name" in data:
            g.name = data["name"]
            g.save(update_fields=["name"])
        if "codenames" in data:
            perms = Permission.objects.filter(codename__in=data["codenames"])
            g.permissions.set(perms)
        record_audit(
            actor=request.user,
            action="permission_group.updated",
            target_type="group",
            target_id=g.id,
            metadata={"name": g.name, "codenames": data.get("codenames", [])},
            ip_hash=_ip_hash(request),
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
                "Group not found", code="not_found", status_code=status.HTTP_404_NOT_FOUND
            )
        g.delete()
        record_audit(
            actor=request.user,
            action="permission_group.updated",
            target_type="group",
            target_id=pk,
            metadata={"deleted": True},
            ip_hash=_ip_hash(request),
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
        from django.contrib.auth.models import Group

        with transaction.atomic():
            user = User.objects.create_user(
                email=email, password=password or None, full_name=full_name, role=User.Role.SUBADMIN
            )
            if not password:
                user.set_unusable_password()
                user.save(update_fields=["password"])
            SubadminProfile.objects.create(user=user, created_by=request.user)
            if group_ids:
                groups = Group.objects.filter(id__in=group_ids)
                user.groups.set(groups)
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
                "Subadmin not found", code="not_found", status_code=status.HTTP_404_NOT_FOUND
            )
        data = request.data
        if "is_active" in data:
            user.is_active = bool(data["is_active"])
            user.save(update_fields=["is_active"])
        if "group_ids" in data:
            from django.contrib.auth.models import Group

            groups = Group.objects.filter(id__in=(data.get("group_ids") or []))
            user.groups.set(groups)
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


class AuditLogListView(TwodotsAPIView):
    permission_classes = [IsAuthenticated, HasNamedPermission]
    required_permission = "view_audit_logs"

    def get(self, request):
        from apps.audit.models import AuditLog

        qs = AuditLog.objects.all()
        action = request.query_params.get("action")
        if action:
            qs = qs.filter(action_code=action)
        page = int(request.query_params.get("page", 1) or 1)
        size = min(int(request.query_params.get("page_size", 20) or 20), 50)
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
