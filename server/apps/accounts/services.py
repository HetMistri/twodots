import csv
import hashlib
import io
import logging
import math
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

# Self-service account deletion grace period before hard delete executes.
DELETION_GRACE_DAYS = 31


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
        EmailOTP.Purpose.ACCOUNT_DELETION: "Your Twodots account deletion code",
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
        EmailOTP.Purpose.ACCOUNT_DELETION: (
            f"Your account deletion code is: {otp}\n"
            "This code expires in 10 minutes.\n"
            "Once confirmed, your account will be scheduled for deletion after "
            "a 31-day grace period. You can cancel the deletion at any time "
            "before the scheduled date."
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
    with action="email_otp.failed" (sha256 email_hash + purpose, never the raw
    email or the raw OTP).
    """
    email = email.lower().strip()
    otp_hash = _hash_otp(otp)

    with transaction.atomic():
        record = (
            EmailOTP.objects.select_for_update()
            .filter(email=email, purpose=purpose, used_at__isnull=True)
            .order_by("-created_at")
            .first()
        )

        if record is None:
            record_audit(
                action="email_otp.failed",
                target_type="email_otp",
                metadata={
                    "email_hash": hashlib.sha256(email.encode()).hexdigest(),
                    "purpose": purpose,
                },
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
                metadata={
                    "email_hash": hashlib.sha256(email.encode()).hexdigest(),
                    "purpose": purpose,
                },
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
                metadata={
                    "email_hash": hashlib.sha256(email.encode()).hexdigest(),
                    "purpose": purpose,
                },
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
            # Downgrading to subadmin must clear Django admin flags so a
            # demoted superadmin/staff user does not retain admin access.
            user.is_staff = False
            user.is_superuser = False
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


def _is_superadmin_actor(actor) -> bool:
    if actor is None:
        return False
    return bool(getattr(actor, "is_superadmin", False) or getattr(actor, "is_superuser", False))


def _effective_permission_codenames(user) -> set:
    if user is None:
        return set()
    if getattr(user, "is_superadmin", False) or getattr(user, "is_superuser", False):
        from apps.core.permissions import PERMISSION_CATALOGUE

        return set(PERMISSION_CATALOGUE)
    codenames = set(user.user_permissions.values_list("codename", flat=True))
    for g in user.groups.all():
        codenames |= set(g.permissions.values_list("codename", flat=True))
    return {c for c in codenames if c is not None}


def assign_user_groups(*, user, group_ids, actor):
    """Replace a user's Django groups with authorization checks."""
    from django.contrib.auth.models import Group

    from apps.core.permissions import PERMISSION_CATALOGUE

    is_super = _is_superadmin_actor(actor)

    # Authorization checks (defense in depth) before any write.
    if not is_super:
        if actor is not None and getattr(actor, "id", None) is not None and actor.id == user.id:
            raise TwodotsError(
                "You cannot modify your own permission groups.",
                code="permission_denied",
                status_code=status.HTTP_403_FORBIDDEN,
            )
        if getattr(user, "role", None) == User.Role.SUPERADMIN or getattr(
            user, "is_superadmin", False
        ):
            raise TwodotsError(
                "You cannot modify a superadmin's permission groups.",
                code="permission_denied",
                status_code=status.HTTP_403_FORBIDDEN,
            )
        actor_codenames = _effective_permission_codenames(actor) & set(PERMISSION_CATALOGUE)
        groups = list(Group.objects.filter(id__in=(group_ids or [])))
        for g in groups:
            group_codenames = set(g.permissions.values_list("codename", flat=True))
            if not group_codenames.issubset(set(PERMISSION_CATALOGUE)):
                raise TwodotsError(
                    "You cannot assign permissions you do not hold.",
                    code="permission_denied",
                    status_code=status.HTTP_403_FORBIDDEN,
                )
            if not group_codenames.issubset(actor_codenames):
                raise TwodotsError(
                    "You cannot assign permissions you do not hold.",
                    code="permission_denied",
                    status_code=status.HTTP_403_FORBIDDEN,
                )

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
    """Replace a user's direct user_permissions with authorization checks."""
    from django.contrib.auth.models import Permission

    from apps.core.permissions import PERMISSION_CATALOGUE

    is_super = _is_superadmin_actor(actor)

    if not is_super:
        if actor is not None and getattr(actor, "id", None) is not None and actor.id == user.id:
            raise TwodotsError(
                "You cannot modify your own permissions.",
                code="permission_denied",
                status_code=status.HTTP_403_FORBIDDEN,
            )
        if getattr(user, "role", None) == User.Role.SUPERADMIN or getattr(
            user, "is_superadmin", False
        ):
            raise TwodotsError(
                "You cannot modify a superadmin's permissions.",
                code="permission_denied",
                status_code=status.HTTP_403_FORBIDDEN,
            )
        actor_codenames = _effective_permission_codenames(actor) & set(PERMISSION_CATALOGUE)
        perms = list(Permission.objects.filter(id__in=(permission_ids or [])))
        requested_codenames = {p.codename for p in perms}
        if not requested_codenames.issubset(set(PERMISSION_CATALOGUE)):
            raise TwodotsError(
                "You cannot assign permissions you do not hold.",
                code="permission_denied",
                status_code=status.HTTP_403_FORBIDDEN,
            )
        if not requested_codenames.issubset(actor_codenames):
            raise TwodotsError(
                "You cannot assign permissions you do not hold.",
                code="permission_denied",
                status_code=status.HTTP_403_FORBIDDEN,
            )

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
    """Create a self-initiated account deletion request (status=pending) + OTP.

    requested_by is the user themselves. Supersedes any prior pending request
    for the user (marks it cancelled). Sends an "account_deletion" email OTP
    bound to the user; deletion is scheduled only after OTP verification.
    Raises TwodotsError if deletion is already scheduled.
    """
    if (
        getattr(user, "is_superadmin", False)
        or getattr(user, "is_superuser", False)
        or getattr(user, "role", None) == User.Role.SUPERADMIN
    ):
        raise TwodotsError(
            "Superadmin accounts cannot request self-service deletion.",
            code="permission_denied",
            status_code=status.HTTP_403_FORBIDDEN,
        )
    with transaction.atomic():
        locked_user = User.objects.select_for_update().filter(pk=user.pk).first()
        if locked_user is None:
            raise TwodotsError(
                "Account not found.",
                code="validation_error",
                status_code=status.HTTP_400_BAD_REQUEST,
            )
        if locked_user.deletion_scheduled_at is not None:
            raise TwodotsError(
                "Account deletion is already scheduled. Cancel it before requesting again.",
                code="validation_error",
                status_code=status.HTTP_400_BAD_REQUEST,
            )
        now = timezone.now()
        UserDeletionRequest.objects.filter(
            user=locked_user, status=UserDeletionRequest.Status.PENDING
        ).update(
            status=UserDeletionRequest.Status.CANCELLED,
            processed_at=now,
            processed_by=locked_user,
        )
        deletion_request = UserDeletionRequest.objects.create(
            user=locked_user,
            requested_by=locked_user,
            status=UserDeletionRequest.Status.PENDING,
            reason=reason,
        )
        raw_otp = create_email_otp(
            email=locked_user.email,
            purpose=EmailOTP.Purpose.ACCOUNT_DELETION,
            user=locked_user,
        )
    record_audit(
        actor=locked_user,
        action="user.deletion_requested",
        target_type="user",
        target_id=locked_user.id,
        metadata={"deletion_request_id": deletion_request.id},
    )
    # Raw OTP is delivered by email only and never returned/audited.
    send_otp_email(
        email=locked_user.email,
        otp=raw_otp,
        purpose=EmailOTP.Purpose.ACCOUNT_DELETION,
    )
    return deletion_request


def schedule_deletion_from_otp(record) -> bool:
    """Schedule account deletion for the user bound to a verified deletion OTP.

    Requires record.user_id, an active user, and (unless already scheduled) a
    pending deletion request for that user. Returns True when the deletion is
    scheduled (or was already scheduled — idempotent, date not moved); returns
    False when the state is invalid so the view can return the generic OTP
    failure response.
    """
    if record is None or not record.user_id:
        return False
    with transaction.atomic():
        user = (
            User.objects.select_for_update()
            .filter(id=record.user_id, is_active=True)
            .first()
        )
        if user is None:
            return False
        if user.deletion_scheduled_at is not None:
            # Idempotent: already scheduled; do not move the date.
            return True
        pending = (
            UserDeletionRequest.objects.filter(
                user=user, status=UserDeletionRequest.Status.PENDING
            )
            .order_by("-created_at", "-id")
            .first()
        )
        if pending is None:
            return False
        now = timezone.now()
        user.deletion_scheduled_at = now + timedelta(days=DELETION_GRACE_DAYS)
        user.deletion_reason = pending.reason
        user.save(update_fields=["deletion_scheduled_at", "deletion_reason"])
        pending.status = UserDeletionRequest.Status.SCHEDULED
        pending.processed_at = now
        pending.processed_by = user
        pending.save(update_fields=["status", "processed_at", "processed_by"])
        record_audit(
            actor=user,
            action="user.deletion_scheduled",
            target_type="user",
            target_id=user.id,
            metadata={
                "deletion_request_id": pending.id,
                "deletion_scheduled_at": user.deletion_scheduled_at.isoformat(),
            },
        )
    return True


def get_deletion_status(user, *, now=None) -> dict:
    """Return the self-service deletion status payload for a user."""
    now = now or timezone.now()
    if user.deletion_scheduled_at is not None:
        remaining_seconds = (user.deletion_scheduled_at - now).total_seconds()
        return {
            "status": "scheduled",
            "scheduled": True,
            "deletion_scheduled_at": user.deletion_scheduled_at,
            "deletion_reason": user.deletion_reason,
            "days_remaining": max(0, math.ceil(remaining_seconds / 86400)),
            "can_cancel": True,
        }
    pending = (
        UserDeletionRequest.objects.filter(
            user=user, status=UserDeletionRequest.Status.PENDING
        )
        .order_by("-created_at", "-id")
        .first()
    )
    if pending is not None:
        return {
            "status": "pending",
            "scheduled": False,
            "deletion_scheduled_at": None,
            "deletion_reason": pending.reason,
            "days_remaining": None,
            "can_cancel": True,
        }
    return {
        "status": "none",
        "scheduled": False,
        "deletion_scheduled_at": None,
        "deletion_reason": "",
        "days_remaining": None,
        "can_cancel": False,
    }


def cancel_deletion(*, user, actor, reason: str = "") -> dict:
    """Cancel a scheduled or pending account deletion and return status payload.

    Locks the user row; clears deletion_scheduled_at/deletion_reason and marks
    the user's pending/scheduled deletion requests cancelled.
    """
    with transaction.atomic():
        locked_user = User.objects.select_for_update().filter(pk=user.pk).first()
        if locked_user is None:
            raise TwodotsError(
                "No account deletion is scheduled.",
                code="validation_error",
                status_code=status.HTTP_400_BAD_REQUEST,
            )
        active_requests = UserDeletionRequest.objects.filter(
            user=locked_user,
            status__in=[
                UserDeletionRequest.Status.PENDING,
                UserDeletionRequest.Status.SCHEDULED,
            ],
        )
        request_ids = list(active_requests.values_list("id", flat=True))
        if locked_user.deletion_scheduled_at is None and not request_ids:
            raise TwodotsError(
                "No account deletion is scheduled.",
                code="validation_error",
                status_code=status.HTTP_400_BAD_REQUEST,
            )
        now = timezone.now()
        locked_user.deletion_scheduled_at = None
        locked_user.deletion_reason = ""
        locked_user.save(update_fields=["deletion_scheduled_at", "deletion_reason"])
        active_requests.update(
            status=UserDeletionRequest.Status.CANCELLED,
            processed_at=now,
            processed_by=actor,
        )
        record_audit(
            actor=actor,
            action="user.deletion_cancelled",
            target_type="user",
            target_id=locked_user.id,
            metadata={"deletion_request_ids": request_ids, "reason": reason},
        )
        return get_deletion_status(locked_user, now=now)


def _delete_private_objects_for_user(user_id, keys) -> None:
    """Best-effort delete of a user's private storage objects after deletion.

    Storage failures never fail or mask account deletion: failures are counted
    and a warning with the user id and error count only (never object keys or
    PII) is logged.
    """
    unique_keys = sorted({key for key in keys if key})
    if not unique_keys:
        return
    try:
        from apps.core.storage import get_s3_client

        client = get_s3_client()
        bucket = getattr(settings, "MINIO_BUCKET", None) or "twodots"
    except Exception:
        logger.warning(
            "execute_due_deletions: storage unavailable for user_id=%s errors=%s",
            user_id,
            len(unique_keys),
        )
        return

    error_count = 0
    for key in unique_keys:
        try:
            client.delete_object(Bucket=bucket, Key=key)
        except Exception:
            error_count += 1
    if error_count:
        logger.warning(
            "execute_due_deletions: private storage cleanup failed for user_id=%s errors=%s",
            user_id,
            error_count,
        )


def execute_due_deletions(now=None) -> int:
    """Hard-delete users whose deletion_scheduled_at <= now. Returns count.

    Per user: transaction.atomic() + select_for_update on the User row, re-check
    due state, set deleted_at=now, collect private storage keys (employee CVs
    and profile pictures), delete profiles then user, audit
    user.deletion_completed, and best-effort remove the collected objects after
    the transaction commits. Users with a future/absent schedule (including
    cancelled deletions) are untouched.
    """
    now = now or timezone.now()
    due_user_ids = list(
        User.objects.filter(
            deletion_scheduled_at__isnull=False,
            deletion_scheduled_at__lte=now,
            deleted_at__isnull=True,
        ).values_list("id", flat=True)
    )
    deleted_count = 0
    for user_id in due_user_ids:
        try:
            keys_to_delete = []
            with transaction.atomic():
                user = User.objects.select_for_update().filter(id=user_id).first()
                if user is None or user.deleted_at is not None:
                    continue
                if user.deletion_scheduled_at is None or user.deletion_scheduled_at > now:
                    continue
                scheduled_at = user.deletion_scheduled_at
                # Gather private object keys BEFORE rows cascade-delete so the
                # objects can be removed once the transaction commits.
                from apps.employees.models import EmployeeCV

                keys_to_delete = list(
                    EmployeeCV.objects.filter(employee__user=user)
                    .exclude(s3_key="")
                    .values_list("s3_key", flat=True)
                )
                for picture_key, thumbnail_key in EmployeeProfile.objects.filter(
                    user=user
                ).values_list("profile_picture_key", "profile_picture_thumbnail_key"):
                    if picture_key:
                        keys_to_delete.append(picture_key)
                    if thumbnail_key:
                        keys_to_delete.append(thumbnail_key)
                user.deleted_at = now
                user.save(update_fields=["deleted_at"])
                # Null inbound created_by refs before hard delete.
                SubadminProfile.objects.filter(created_by=user).update(created_by=None)
                # Profiles use PROTECT on the user FK; delete them first.
                EmployeeProfile.objects.filter(user=user).delete()
                EmployerProfile.objects.filter(user=user).delete()
                SubadminProfile.objects.filter(user=user).delete()
                user.delete()
            record_audit(
                actor=None,
                action="user.deletion_completed",
                target_type="user",
                target_id=str(user_id),
                metadata={
                    "deletion_scheduled_at": scheduled_at.isoformat(),
                    "deleted_at": now.isoformat(),
                },
            )
            deleted_count += 1
            try:
                _delete_private_objects_for_user(user_id, keys_to_delete)
            except Exception:
                logger.warning(
                    "execute_due_deletions: private storage cleanup failed for user_id=%s",
                    user_id,
                )
        except Exception:
            logger.exception("Scheduled account deletion failed for user_id=%s", user_id)
            continue
    return deleted_count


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
