import hashlib
import secrets
from datetime import timedelta

from django.contrib.auth import authenticate, login, logout
from django.db import transaction
from django.utils import timezone

from apps.accounts.models import PasswordResetToken, User
from apps.employees.models import EmployeeProfile
from apps.employers.models import EmployerProfile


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
            email=email, password=password, full_name=full_name, role=User.Role.EMPLOYER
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
