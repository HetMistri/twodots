import csv
import hashlib
import io
import logging
import secrets
from datetime import timedelta

from django.conf import settings
from django.contrib.auth import authenticate, login, logout
from django.core.mail import send_mail
from django.db import transaction
from django.utils import timezone
from rest_framework import status

from apps.accounts.models import (
    EmailOTP,
    PasswordResetToken,
    SubadminInvitation,
    SubadminProfile,
    User,
    UserDeletionRequest,
    UserExportRequest,
)
from apps.core.audit import record_audit
from apps.core.exceptions import TwodotsError
from apps.employees.models import EmployeeProfile
from apps.employers.models import EmployerProfile

logger = logging.getLogger("twodots.accounts")


def generate_otp() -> str:
    """Return a 6-digit numeric OTP string."""
    return f"{secrets.randbelow(1_000_000):06d}"


def _hash_otp(otp: str) -> str:
    return hashlib.sha256(otp.encode()).hexdigest()


def create_email_otp(*, email: str, purpose: str, user=None) -> str:
    """Invalidate previous unused OTPs for same email+purpose; create new OTP; return raw OTP.

    Atomic and serialized per email+purpose (SELECT ... FOR UPDATE) so concurrent
    calls cannot leave two valid unused OTPs for the same email+purpose.
    """
    email = email.lower().strip()
    with transaction.atomic():
        # Serialize creation per email+purpose: lock all rows for the email+purpose
        # (including used ones) so concurrent creators wait on the same lock and
        # only one active (unused) OTP can exist at a time.
        EmailOTP.objects.select_for_update().filter(email=email, purpose=purpose).exists()
        EmailOTP.objects.filter(email=email, purpose=purpose, used_at__isnull=True).update(
            used_at=timezone.now()
        )
        otp = generate_otp()
        otp_hash = _hash_otp(otp)
        expiry = timezone.now() + timedelta(minutes=10)
        EmailOTP.objects.create(
            email=email,
            otp_hash=otp_hash,
            purpose=purpose,
            user=user,
            expires_at=expiry,
        )
    return otp


def send_otp_email(*, email: str, otp: str, purpose: str) -> None:
    """Send OTP via email backend. Log delivery failures without the OTP.

    The console backend (default for local/dev) is opt-in and local-only via
    EMAIL_URL in settings; this function does not change the backend default.
    Delivery failures are logged with email and purpose only — never the OTP.
    """
    subject_map = {
        EmailOTP.Purpose.REGISTRATION: "Verify your Twodots email",
        EmailOTP.Purpose.PASSWORD_RESET: "Your Twodots password reset code",
    }
    body_map = {
        EmailOTP.Purpose.REGISTRATION: (
            f"Your verification code is: {otp}\n"
            "This code expires in 10 minutes.\n"
            "Enter this code in the app to verify your email."
        ),
        EmailOTP.Purpose.PASSWORD_RESET: (
            f"Your password reset code is: {otp}\n"
            "This code expires in 10 minutes.\n"
            "Enter this code in the app to reset your password."
        ),
    }
    try:
        send_mail(
            subject=subject_map.get(purpose, "Your Twodots verification code"),
            message=body_map.get(purpose, f"Your verification code is: {otp}"),
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[email],
            fail_silently=False,
        )
    except Exception:  # pragma: no cover - delivery failure; log without the OTP
        logger.warning("otp.email_delivery_failed email=%s purpose=%s", email, purpose)


def verify_email_otp(*, email: str, otp: str, purpose: str):
    """Enumeration-safe OTP verification.

    Returns the EmailOTP record if valid and single-use (marked used), else None.
    Never reveals whether an OTP exists for the email. Failed attempts are audited
    with action="email_otp.failed" (email + purpose only, never the raw OTP).
    """
    email = email.lower().strip()
    otp_hash = _hash_otp(otp)

    record = (
        EmailOTP.objects.filter(email=email, purpose=purpose, used_at__isnull=True)
        .order_by("-created_at")
        .first()
    )

    if record is None:
        record_audit(
            action="email_otp.failed",
            target_type="email_otp",
            metadata={"email": email, "purpose": purpose},
        )
        return None

    # Wrong OTP: increment attempts and reject without revealing anything.
    if record.otp_hash != otp_hash:
        record.attempts = (record.attempts or 0) + 1
        record.save(update_fields=["attempts"])
        record_audit(
            action="email_otp.failed",
            target_type="email_otp",
            target_id=record.id,
            metadata={"email": email, "purpose": purpose},
        )
        return None

    # Correct hash — check validity (not used, not expired, attempts < 5).
    if not record.is_valid():
        if record.used_at is None:
            record.used_at = timezone.now()
            record.save(update_fields=["used_at"])
        record_audit(
            action="email_otp.failed",
            target_type="email_otp",
            target_id=record.id,
            metadata={"email": email, "purpose": purpose},
        )
        return None

    # Valid — mark as used and return the record.
    record.used_at = timezone.now()
    record.save(update_fields=["used_at"])
    return record


def register_employee(*, full_name, email, password, headline="", city="", phone=""):
    email = email.lower().strip()
    if User.objects.filter(email=email).exists():
        return None
    with transaction.atomic():
        user = User.objects.create_user(
            email=email,
            password=password,
            full_name=full_name,
            role=User.Role.EMPLOYEE,
            phone=phone or "",
            is_active=False,
        )
        EmployeeProfile.objects.create(user=user, headline=headline or "", city=city or "")
    from apps.core.audit import record_audit

    record_audit(
        actor=user,
        action="account.registered",
        target_type="user",
        target_id=user.id,
        metadata={"role": "employee"},
    )
    return user


def register_employer(
    *, full_name, email, password, company_name, website="", address="", phone="", contact_email=""
):
    email = email.lower().strip()
    if User.objects.filter(email=email).exists():
        return None
    with transaction.atomic():
        user = User.objects.create_user(
            email=email,
            password=password,
            full_name=full_name,
            role=User.Role.EMPLOYER,
            is_active=False,
        )
        EmployerProfile.objects.create(
            user=user,
            company_name=company_name,
            contact_person=full_name,
            email=contact_email or email,
            phone=phone or "",
            address=address or "",
            website=website or "",
        )
    from apps.core.audit import record_audit

    record_audit(
        actor=user,
        action="employer.registered",
        target_type="employer",
        target_id=user.id,
        metadata={"company_name": company_name},
    )
    return user


def authenticate_user(request, email, password):
    user = authenticate(request, username=email.lower().strip(), password=password)
    if user is None or not user.is_active:
        return None
    return user


def login_user(request, user):
    login(request, user)
    from apps.core.audit import record_audit

    record_audit(actor=user, action="account.login", target_type="user", target_id=user.id)


def logout_user(request):
    user = getattr(request, "user", None)
    if user and user.is_authenticated:
        from apps.core.audit import record_audit

        record_audit(actor=user, action="account.logout", target_type="user", target_id=user.id)
    logout(request)


def create_password_reset_token(email):
    """Return a raw token (or None if no user). Always same response externally."""
    user = User.objects.filter(email=email.lower().strip()).first()
    if user is None:
        return None, None
    # invalidate previous unused tokens
    PasswordResetToken.objects.filter(user=user, used_at__isnull=True).update(
        used_at=timezone.now()
    )
    raw = secrets.token_urlsafe(32)
    token_hash = hashlib.sha256(raw.encode()).hexdigest()
    expiry = timezone.now() + timedelta(hours=2)
    PasswordResetToken.objects.create(user=user, token_hash=token_hash, expires_at=expiry)
    return user, raw


def reset_password_with_token(uid, raw_token, new_password):
    from django.utils.encoding import force_str
    from django.utils.http import urlsafe_base64_decode

    try:
        user_id = int(force_str(urlsafe_base64_decode(uid)))
    except (ValueError, TypeError):
        return None
    user = User.objects.filter(id=user_id, is_active=True).first()
    if user is None:
        return None
    token_hash = hashlib.sha256(raw_token.encode()).hexdigest()
    token = PasswordResetToken.objects.filter(user=user, token_hash=token_hash).first()
    if token is None or not token.is_valid():
        return None
    user.set_password(new_password)
    user.save()
    token.used_at = timezone.now()
    token.save(update_fields=["used_at"])
    return user


def get_user_permissions(user):
    if user.is_superadmin:
        from apps.core.permissions import PERMISSION_CATALOGUE

        return sorted(PERMISSION_CATALOGUE)
    return sorted(user.get_all_permissions())


# ---------------------------------------------------------------------------
# Subadmin invitation services
# ---------------------------------------------------------------------------

def invite_subadmin(*, email: str, full_name: str, invited_by) -> str:
    """Create a subadmin invitation, send a 6-digit OTP by email, return raw OTP.

    Enumeration-safe: the same invitation flow runs whether or not a user
    already exists for the email. Prior unused invitations for the same email
    are invalidated. The raw OTP is returned only for internal use (the caller
    must not include it in any client-facing response).
    """
    from django.core.mail import send_mail

    email = email.lower().strip()
    full_name = (full_name or "").strip()

    with transaction.atomic():
        SubadminInvitation.objects.filter(
            email=email, accepted_at__isnull=True
        ).update(is_active=False)
        otp = generate_otp()
        invitation = SubadminInvitation.objects.create(
            email=email,
            token_hash=_hash_otp(otp),
            expires_at=timezone.now() + timedelta(days=7),
            invited_by=invited_by,
            is_active=True,
        )

    try:
        send_mail(
            subject="Your Twodots subadmin invitation code",
            message=(
                f"Your invitation code is: {otp}\n"
                "This code expires in 7 days.\n"
                "Use it with the verification endpoint to activate your subadmin account "
                "and set your password."
            ),
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[email],
            fail_silently=False,
        )
    except Exception:  # pragma: no cover - delivery failure; log without the OTP
        logger.warning("invitation.email_delivery_failed email=%s", email)

    record_audit(
        actor=invited_by,
        action="subadmin.invited",
        target_type="subadmin_invitation",
        target_id=invitation.id,
        metadata={"email": email},
    )
    return otp


def verify_subadmin_invitation(
    *, email: str, otp: str, password: str, full_name: str, actor
) -> User:
    """Verify an invitation OTP, activate/set up the subadmin user.

    - Verifies the OTP against the active invitation for the email.
    - Creates the user (role=subadmin, is_active=True) if it does not exist,
      otherwise activates and re-roles an existing user to subadmin.
    - Sets the password, creates a SubadminProfile, marks the invitation accepted.
    All failure outcomes return the same error (enumeration-safe).
    """
    email = email.lower().strip()
    full_name = (full_name or "").strip()

    invitation = (
        SubadminInvitation.objects.filter(
            email=email, accepted_at__isnull=True, is_active=True
        )
        .order_by("-created_at")
        .first()
    )

    if invitation is None:
        record_audit(
            actor=actor,
            action="subadmin.invite_verify_failed",
            target_type="subadmin_invitation",
            metadata={"email": email, "reason": "no_active_invitation"},
        )
        raise TwodotsError(
            "Invalid or expired invitation code.",
            code="validation_error",
            status_code=status.HTTP_400_BAD_REQUEST,
        )

    if not invitation.is_valid():
        invitation.is_active = False
        invitation.save(update_fields=["is_active"])
        record_audit(
            actor=actor,
            action="subadmin.invite_verify_failed",
            target_type="subadmin_invitation",
            target_id=invitation.id,
            metadata={"email": email, "reason": "expired_or_accepted"},
        )
        raise TwodotsError(
            "Invalid or expired invitation code.",
            code="validation_error",
            status_code=status.HTTP_400_BAD_REQUEST,
        )

    if invitation.token_hash != _hash_otp(otp):
        record_audit(
            actor=actor,
            action="subadmin.invite_verify_failed",
            target_type="subadmin_invitation",
            target_id=invitation.id,
            metadata={"email": email, "reason": "wrong_otp"},
        )
        raise TwodotsError(
            "Invalid or expired invitation code.",
            code="validation_error",
            status_code=status.HTTP_400_BAD_REQUEST,
        )

    with transaction.atomic():
        invitation.accepted_at = timezone.now()
        invitation.is_active = False
        invitation.save(update_fields=["accepted_at", "is_active"])

        user = User.objects.filter(email=email).first()
        if user is None:
            user = User.objects.create_user(
                email=email,
                password=password,
                full_name=full_name or email.split("@")[0],
                role=User.Role.SUBADMIN,
                is_active=True,
            )
        else:
            user.role = User.Role.SUBADMIN
            user.is_active = True
            user.full_name = full_name or user.full_name
            user.set_password(password)
            user.save()

        SubadminProfile.objects.get_or_create(
            user=user,
            defaults={"created_by": actor},
        )

    record_audit(
        actor=actor,
        action="subadmin.activated",
        target_type="user",
        target_id=user.id,
        metadata={"email": email},
    )
    return user


# ---------------------------------------------------------------------------
# User export / deletion request services
# ---------------------------------------------------------------------------

def create_export_request(*, user, requested_by) -> UserExportRequest:
    """Create an audited user data export request (status=pending)."""
    export_request = UserExportRequest.objects.create(
        user=user,
        requested_by=requested_by,
        status=UserExportRequest.Status.PENDING,
    )
    record_audit(
        actor=requested_by,
        action="user.exported",
        target_type="user",
        target_id=user.id,
        metadata={"export_request_id": export_request.id},
    )
    return export_request


def create_deletion_request(*, user, requested_by, reason: str = "") -> UserDeletionRequest:
    """Create an audited user deletion request (status=pending).

    Does NOT delete the user; execution is a separate, future step.
    """
    deletion_request = UserDeletionRequest.objects.create(
        user=user,
        requested_by=requested_by,
        status=UserDeletionRequest.Status.PENDING,
        reason=reason,
    )
    record_audit(
        actor=requested_by,
        action="user.deletion_requested",
        target_type="user",
        target_id=user.id,
        metadata={"deletion_request_id": deletion_request.id},
    )
    return deletion_request


# ---------------------------------------------------------------------------
# Permission-based user management (TD-USER-MGMT-002)
# ---------------------------------------------------------------------------


def assign_user_groups(*, user, group_ids, actor):
    """Replace a user's Django groups.

    Idempotent: re-assigning replaces the full set. The caller enforces
    manage_users via HasNamedPermission.
    """
    from django.contrib.auth.models import Group

    with transaction.atomic():
        groups = Group.objects.filter(id__in=(group_ids or []))
        user.groups.set(groups)
    record_audit(
        actor=actor,
        action="user.groups_assigned",
        target_type="user",
        target_id=user.id,
        metadata={"group_ids": list(group_ids or [])},
    )
    return user


def assign_user_permissions(*, user, permission_ids, actor):
    """Replace a user's direct user_permissions.

    Only catalogue-assignable codenames may be assigned (validated by the
    serializer). Idempotent: re-assigning replaces the full set.
    """
    from django.contrib.auth.models import Permission

    with transaction.atomic():
        perms = Permission.objects.filter(id__in=(permission_ids or []))
        user.user_permissions.set(perms)
    record_audit(
        actor=actor,
        action="user.permissions_assigned",
        target_type="user",
        target_id=user.id,
        metadata={"permission_ids": list(permission_ids or [])},
    )
    return user


def request_own_deletion(*, user, reason: str = "") -> UserDeletionRequest:
    """Create a self-initiated account deletion request (status=pending).

    requested_by is the user themselves. Deletion is not executed here.
    """
    return create_deletion_request(user=user, requested_by=user, reason=reason)


def export_user_csv(*, user, requested_by) -> str:
    """Create an export request and return the user's profile as CSV content.

    create_export_request persists the pending request and audits it.
    """
    create_export_request(user=user, requested_by=requested_by)
    return _build_user_csv(user)


def _build_user_csv(user) -> str:
    rows = [
        ["field", "value"],
        ["email", user.email],
        ["full_name", user.full_name],
        ["role", user.role],
    ]
    if user.role == User.Role.EMPLOYEE:
        try:
            p = user.employee_profile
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
    elif user.role == User.Role.EMPLOYER:
        try:
            p = user.employer_profile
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
    csv.writer(buf).writerows(rows)
    return buf.getvalue()
