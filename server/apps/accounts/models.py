from django.conf import settings
from django.contrib.auth.models import (
    AbstractBaseUser,
    BaseUserManager,
    PermissionsMixin,
)
from django.db import models
from django.utils import timezone
from django.utils.crypto import salted_hmac


class UserManager(BaseUserManager):
    def _create_user(self, email, password, **extra_fields):
        if not email:
            raise ValueError("Email is required")
        email = self.normalize_email(email).lower()
        user = self.model(email=email, **extra_fields)
        if password:
            user.set_password(password)
        else:
            user.set_unusable_password()
        user.full_clean(exclude=["password"])
        user.save(using=self._db)
        return user

    def create_user(self, email, password=None, **extra_fields):
        extra_fields.setdefault("is_staff", False)
        extra_fields.setdefault("is_superuser", False)
        extra_fields.setdefault("is_active", True)
        extra_fields.setdefault("role", User.Role.EMPLOYEE)
        return self._create_user(email, password, **extra_fields)

    def create_superuser(self, email, password=None, **extra_fields):
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)
        extra_fields.setdefault("is_active", True)
        extra_fields.setdefault("role", User.Role.SUPERADMIN)
        if extra_fields.get("is_staff") is not True:
            raise ValueError("Superuser must have is_staff=True.")
        if extra_fields.get("is_superuser") is not True:
            raise ValueError("Superuser must have is_superuser=True.")
        return self._create_user(email, password, **extra_fields)


class User(AbstractBaseUser, PermissionsMixin):
    class Role(models.TextChoices):
        EMPLOYEE = "employee", "Employee"
        EMPLOYER = "employer", "Employer"
        SUBADMIN = "subadmin", "Subadmin"
        SUPERADMIN = "superadmin", "Superadmin"

    email = models.EmailField(unique=True)
    full_name = models.CharField(max_length=150)
    phone = models.CharField(max_length=20, blank=True)
    role = models.CharField(max_length=20, choices=Role.choices)
    is_active = models.BooleanField(default=True)
    is_staff = models.BooleanField(default=False)
    # Incremented to invalidate all existing sessions (e.g. on ban). The session
    # auth hash is derived from it so changing it forces re-authentication.
    session_version = models.PositiveIntegerField(default=0)
    date_joined = models.DateTimeField(default=timezone.now)
    last_login = models.DateTimeField(null=True, blank=True)
    updated_at = models.DateTimeField(auto_now=True)
    # Self-service account deletion (31-day grace period, OTP-confirmed).
    deletion_scheduled_at = models.DateTimeField(null=True, blank=True, db_index=True)
    deletion_reason = models.TextField(blank=True, default="")
    deleted_at = models.DateTimeField(null=True, blank=True)

    objects = UserManager()

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ["full_name"]

    class Meta:
        db_table = "accounts_user"
        indexes = [
            models.Index(fields=["email"], name="user_email_idx"),
            models.Index(fields=["role", "is_active"], name="user_role_active_idx"),
        ]
        permissions = [
            ("manage_subadmins", "Can create/edit Subadmin accounts and assignments"),
            ("manage_permission_groups", "Can create/edit permission groups"),
            ("manage_users", "Ban/reactivate/delete user accounts"),
            ("view_users", "View user records and profiles"),
            ("export_user_data", "Export user profile data as CSV"),
            ("request_user_deletion", "Request user account deletion"),
        ]

    def save(self, *args, **kwargs):
        if self.email:
            self.email = self.email.lower().strip()
        # Superadmin role implies Django admin access; any other role clears it
        # so demoting a superadmin removes Django admin/staff access.
        if self.role == self.Role.SUPERADMIN:
            self.is_staff = True
            self.is_superuser = True
        else:
            self.is_staff = False
            self.is_superuser = False
        super().save(*args, **kwargs)

    def _get_session_auth_hash(self, secret=None):
        """Session auth hash mixed with session_version.

        Banning (or any session_version change) invalidates all existing
        sessions because the stored hash no longer matches.
        """
        key_salt = "twodots.accounts.models.User.get_session_auth_hash"
        return salted_hmac(
            key_salt,
            f"{self.password}:{self.session_version}",
            secret=secret,
            algorithm="sha256",
        ).hexdigest()

    @property
    def is_superadmin(self):
        return self.role == self.Role.SUPERADMIN

    def __str__(self):
        return f"{self.email} ({self.role})"


class SubadminProfile(models.Model):
    user = models.OneToOneField(
        User, on_delete=models.PROTECT, related_name="subadmin_profile"
    )
    created_by = models.ForeignKey(
        User,
        on_delete=models.PROTECT,
        related_name="created_subadmins",
        null=True,
        blank=True,
    )
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "accounts_subadmin_profile"

    def clean(self):
        from django.core.exceptions import ValidationError

        if self.user_id and self.user.role != User.Role.SUBADMIN:
            raise ValidationError(
                "SubadminProfile can only be attached to a subadmin user."
            )

    def __str__(self):
        return f"SubadminProfile({self.user_id})"


class PasswordResetToken(models.Model):
    """Single-use, expiring token for password reset."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="reset_tokens",
    )
    token_hash = models.CharField(max_length=128, unique=True)
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField()
    used_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "accounts_password_reset_token"
        indexes = [
            models.Index(
                fields=["user", "expires_at"], name="reset_token_user_exp_idx"
            ),
        ]

    def is_valid(self):
        from django.utils import timezone

        return self.used_at is None and timezone.now() <= self.expires_at


class EmailOTP(models.Model):
    """6-digit email OTP for registration, password reset, and account deletion.

    Single-use, SHA-256 hashed, 10-minute expiry, max 5 attempts.
    """

    class Purpose(models.TextChoices):
        REGISTRATION = "registration", "Registration"
        PASSWORD_RESET = "password_reset", "Password Reset"
        ACCOUNT_DELETION = "account_deletion", "Account Deletion"

    email = models.CharField(max_length=254, db_index=True)
    otp_hash = models.CharField(max_length=128)
    # DEBUG-only raw OTP for end-to-end test automation. Only populated when
    # settings.DEBUG is True; never stored in production so OTPs cannot be
    # retrieved outside of development/test environments.
    raw_otp = models.CharField(max_length=6, null=True, blank=True)
    purpose = models.CharField(max_length=20, choices=Purpose.choices)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="email_otps",
        null=True,
        blank=True,
    )
    expires_at = models.DateTimeField()
    used_at = models.DateTimeField(null=True, blank=True)
    attempts = models.IntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "accounts_email_otp"
        indexes = [
            models.Index(
                fields=["email", "purpose"], name="email_otp_email_purpose_idx"
            ),
        ]

    def is_valid(self):
        from django.utils import timezone

        return (
            self.used_at is None
            and timezone.now() <= self.expires_at
            and self.attempts < 5
        )


class SubadminInvitation(models.Model):
    """Single-use, expiring email invitation for subadmin accounts.

    A 6-digit OTP is emailed to the invitee; the invite is completed by
    verifying the OTP and setting a password. Enumeration-safe: the invite
    response is identical whether or not a user already exists for the email.
    """

    class Purpose(models.TextChoices):
        SUBADMIN = "subadmin", "Subadmin invitation"

    email = models.EmailField(max_length=254, db_index=True)
    token_hash = models.CharField(max_length=128)
    expires_at = models.DateTimeField()
    accepted_at = models.DateTimeField(null=True, blank=True)
    invited_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        related_name="sent_invitations",
        null=True,
        blank=True,
    )
    is_active = models.BooleanField(default=True)
    purpose = models.CharField(
        max_length=20, choices=Purpose.choices, default=Purpose.SUBADMIN
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "accounts_subadmin_invitation"
        indexes = [
            models.Index(fields=["email", "is_active"], name="invite_email_active_idx"),
        ]

    def is_valid(self):
        from django.utils import timezone

        return (
            self.accepted_at is None
            and self.is_active
            and timezone.now() <= self.expires_at
        )


class UserExportRequest(models.Model):
    """Audited request to export a user's profile data as CSV."""

    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        COMPLETED = "completed", "Completed"
        FAILED = "failed", "Failed"

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="export_requests",
    )
    requested_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="export_requests_made",
    )
    status = models.CharField(
        max_length=20, choices=Status.choices, default=Status.PENDING
    )
    created_at = models.DateTimeField(auto_now_add=True)
    completed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "accounts_user_export_request"
        indexes = [
            models.Index(
                fields=["user", "created_at"], name="user_export_user_time_idx"
            ),
        ]


class UserDeletionRequest(models.Model):
    """Audited request to delete a user account.

    Admin-initiated requests are recorded with status=pending and are not
    executed automatically; execution requires a separate approval step.

    Self-service requests also start as pending (awaiting OTP confirmation),
    then move to scheduled (31-day cancellable grace period) once the emailed
    OTP is verified. Cancellation marks pending/scheduled requests cancelled;
    the hard-delete job marks completed requests.
    """

    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        SCHEDULED = "scheduled", "Scheduled"
        CANCELLED = "cancelled", "Cancelled"
        APPROVED = "approved", "Approved"
        REJECTED = "rejected", "Rejected"
        COMPLETED = "completed", "Completed"

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="deletion_requests",
    )
    requested_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="deletion_requests_made",
    )
    status = models.CharField(
        max_length=20, choices=Status.choices, default=Status.PENDING
    )
    reason = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    processed_at = models.DateTimeField(null=True, blank=True)
    processed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        related_name="deletion_requests_processed",
        null=True,
        blank=True,
    )

    class Meta:
        db_table = "accounts_user_deletion_request"
        indexes = [
            models.Index(fields=["user", "status"], name="delreq_user_status_idx"),
        ]
