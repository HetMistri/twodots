from django.contrib.auth.password_validation import validate_password
from django.db.models import Q
from rest_framework import serializers

from apps.accounts.models import User


class RegisterEmployeeSerializer(serializers.Serializer):
    full_name = serializers.CharField(max_length=150)
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True, min_length=8)
    password2 = serializers.CharField(write_only=True, min_length=8)
    accept_terms = serializers.BooleanField()
    headline = serializers.CharField(max_length=255, required=False, allow_blank=True)
    city = serializers.CharField(max_length=100, required=False, allow_blank=True)
    phone = serializers.CharField(max_length=20, required=False, allow_blank=True)

    def validate(self, attrs):
        if attrs["password"] != attrs["password2"]:
            raise serializers.ValidationError({"password2": "Passwords do not match."})
        if not attrs.get("accept_terms"):
            raise serializers.ValidationError(
                {"accept_terms": "You must accept the terms."}
            )
        validate_password(attrs["password"])
        return attrs


class RegisterEmployerSerializer(serializers.Serializer):
    full_name = serializers.CharField(max_length=150)
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True, min_length=8)
    password2 = serializers.CharField(write_only=True, min_length=8)
    accept_terms = serializers.BooleanField()
    company_name = serializers.CharField(max_length=255)
    website = serializers.URLField(required=False, allow_blank=True)
    address = serializers.CharField(required=False, allow_blank=True)
    phone = serializers.CharField(max_length=20, required=False, allow_blank=True)
    contact_email = serializers.EmailField(required=False, allow_blank=True)

    def validate(self, attrs):
        if attrs["password"] != attrs["password2"]:
            raise serializers.ValidationError({"password2": "Passwords do not match."})
        if not attrs.get("accept_terms"):
            raise serializers.ValidationError(
                {"accept_terms": "You must accept the terms."}
            )
        validate_password(attrs["password"])
        return attrs


class LoginSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True)


class MeSerializer(serializers.ModelSerializer):
    permissions = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = (
            "id",
            "email",
            "full_name",
            "phone",
            "role",
            "is_active",
            "permissions",
        )

    def get_permissions(self, obj):
        if obj.is_superadmin:
            from apps.core.permissions import PERMISSION_CATALOGUE

            return sorted(PERMISSION_CATALOGUE)
        return sorted(obj.get_all_permissions())


class PasswordResetRequestSerializer(serializers.Serializer):
    email = serializers.EmailField()


class PasswordResetConfirmSerializer(serializers.Serializer):
    email = serializers.EmailField()
    otp = serializers.CharField(write_only=True, min_length=6, max_length=6)
    password = serializers.CharField(write_only=True, min_length=8)
    password2 = serializers.CharField(write_only=True, min_length=8)

    def validate_otp(self, value):
        if not value.isdigit() or len(value) != 6:
            raise serializers.ValidationError("OTP must be a 6-digit numeric code.")
        return value

    def validate(self, attrs):
        if attrs["password"] != attrs["password2"]:
            raise serializers.ValidationError({"password2": "Passwords do not match."})
        validate_password(attrs["password"])
        return attrs


class EmailOTPVerifySerializer(serializers.Serializer):
    email = serializers.EmailField()
    otp = serializers.CharField(write_only=True, min_length=6, max_length=6)
    purpose = serializers.ChoiceField(
        choices=["registration", "password_reset", "account_deletion"]
    )

    def validate_otp(self, value):
        if not value.isdigit() or len(value) != 6:
            raise serializers.ValidationError("OTP must be a 6-digit numeric code.")
        return value


class ChangePasswordSerializer(serializers.Serializer):
    current_password = serializers.CharField(write_only=True)
    password = serializers.CharField(write_only=True, min_length=8)
    password2 = serializers.CharField(write_only=True, min_length=8)

    def validate(self, attrs):
        if attrs["password"] != attrs["password2"]:
            raise serializers.ValidationError({"password2": "Passwords do not match."})
        validate_password(attrs["password"])
        return attrs


class PermissionGroupSerializer(serializers.Serializer):
    id = serializers.IntegerField(read_only=True)
    name = serializers.CharField(max_length=150)
    codenames = serializers.ListField(
        child=serializers.CharField(), required=False, default=list
    )
    # write-only
    permission_ids = None

    def validate_name(self, value):
        if not value.strip():
            raise serializers.ValidationError("Name is required.")
        return value.strip()

    def validate_codenames(self, value):
        from django.contrib.auth.models import Permission

        from apps.core.permissions import PERMISSION_CATALOGUE

        unknown = [c for c in value if c not in PERMISSION_CATALOGUE]
        if unknown:
            raise serializers.ValidationError(f"Unknown codenames: {unknown}")
        # only existing permissions can be assigned. Scope each codename to its
        # catalogue app so a duplicate codename living only in another app
        # cannot satisfy the check; this mirrors the view's Permission lookup.
        if value:
            permission_q = Q()
            for cn in value:
                permission_q |= Q(
                    codename=cn,
                    content_type__app_label=PERMISSION_CATALOGUE[cn][0],
                )
            existing = set(
                Permission.objects.filter(permission_q)
                .distinct()
                .values_list("codename", flat=True)
            )
        else:
            existing = set(Permission.objects.none().values_list("codename", flat=True))
        missing = [c for c in value if c not in existing]
        if missing:
            raise serializers.ValidationError(
                f"Not yet available (app not built): {missing}"
            )
        return value


class SubadminInviteSerializer(serializers.Serializer):
    email = serializers.EmailField()
    full_name = serializers.CharField(max_length=150)


class SubadminInviteVerifySerializer(serializers.Serializer):
    email = serializers.EmailField()
    otp = serializers.CharField(write_only=True, min_length=6, max_length=6)
    password = serializers.CharField(write_only=True, min_length=8)
    password2 = serializers.CharField(write_only=True, min_length=8)
    full_name = serializers.CharField(max_length=150, required=False, allow_blank=True)

    def validate_otp(self, value):
        if not value.isdigit() or len(value) != 6:
            raise serializers.ValidationError("OTP must be a 6-digit numeric code.")
        return value

    def validate(self, attrs):
        if attrs["password"] != attrs["password2"]:
            raise serializers.ValidationError({"password2": "Passwords do not match."})
        validate_password(attrs["password"])
        return attrs


class UserListSerializer(serializers.Serializer):
    id = serializers.IntegerField()
    email = serializers.EmailField()
    full_name = serializers.CharField(max_length=150)
    role = serializers.CharField(max_length=20)
    is_active = serializers.BooleanField()
    last_login = serializers.DateTimeField(allow_null=True)
    date_joined = serializers.DateTimeField()
    headline = serializers.CharField(allow_null=True, required=False)
    company_name = serializers.CharField(allow_null=True, required=False)


class UserDetailPermissionSerializer(serializers.Serializer):
    id = serializers.IntegerField()
    codename = serializers.CharField()
    description = serializers.CharField()


class UserDetailSerializer(serializers.Serializer):
    id = serializers.IntegerField()
    email = serializers.EmailField()
    full_name = serializers.CharField(max_length=150)
    phone = serializers.CharField()
    role = serializers.CharField(max_length=20)
    is_active = serializers.BooleanField()
    date_joined = serializers.DateTimeField()
    last_login = serializers.DateTimeField(allow_null=True)
    headline = serializers.CharField(allow_null=True, required=False)
    summary = serializers.CharField(allow_null=True, required=False)
    city = serializers.CharField(allow_null=True, required=False)
    country = serializers.CharField(allow_null=True, required=False)
    experience_months = serializers.IntegerField(allow_null=True, required=False)
    expected_salary_paise = serializers.IntegerField(allow_null=True, required=False)
    job_status = serializers.CharField(allow_null=True, required=False)
    company_name = serializers.CharField(allow_null=True, required=False)
    contact_person = serializers.CharField(allow_null=True, required=False)
    contact_email = serializers.CharField(allow_null=True, required=False)
    phone_profile = serializers.CharField(allow_null=True, required=False)
    address = serializers.CharField(allow_null=True, required=False)
    website = serializers.CharField(allow_null=True, required=False)
    industry = serializers.CharField(allow_null=True, required=False)
    description = serializers.CharField(allow_null=True, required=False)
    # Additive fields for the Admin Groups & Permissions tab.
    deletion_scheduled_at = serializers.DateTimeField(allow_null=True, required=False)
    deletion_reason = serializers.CharField(allow_blank=True, required=False)
    group_ids = serializers.ListField(child=serializers.IntegerField(), required=False)
    direct_permission_ids = serializers.ListField(
        child=serializers.IntegerField(), required=False
    )
    available_permissions = UserDetailPermissionSerializer(many=True, required=False)


class BanSerializer(serializers.Serializer):
    reason = serializers.CharField(max_length=500, required=False, allow_blank=True)


class UserDeletionRequestSerializer(serializers.Serializer):
    reason = serializers.CharField(max_length=1000, required=False, allow_blank=True)


class UserGroupsSerializer(serializers.Serializer):
    """Assign/replace Django groups for a user: {group_ids: []}."""

    group_ids = serializers.ListField(
        child=serializers.IntegerField(), required=False, default=list
    )

    def validate_group_ids(self, value):
        from django.contrib.auth.models import Group

        if value:
            existing = set(
                Group.objects.filter(id__in=value).values_list("id", flat=True)
            )
            missing = [gid for gid in value if gid not in existing]
            if missing:
                raise serializers.ValidationError(f"Groups not found: {missing}")
        return value


class UserPermissionsSerializer(serializers.Serializer):
    """Assign/replace direct user permissions: {permission_ids: []}.

    Only codenames present in PERMISSION_CATALOGUE are assignable.
    """

    permission_ids = serializers.ListField(
        child=serializers.IntegerField(), required=False, default=list
    )

    def validate_permission_ids(self, value):
        from django.contrib.auth.models import Permission

        from apps.core.permissions import PERMISSION_CATALOGUE

        if value:
            perms = Permission.objects.filter(id__in=value)
            existing_ids = set(perms.values_list("id", flat=True))
            missing_ids = [pid for pid in value if pid not in existing_ids]
            if missing_ids:
                raise serializers.ValidationError(
                    f"Permissions not found: {missing_ids}"
                )
            not_catalogue = sorted(
                {p.codename for p in perms if p.codename not in PERMISSION_CATALOGUE}
            )
            if not_catalogue:
                raise serializers.ValidationError(
                    f"Not assignable (not in catalogue): {not_catalogue}"
                )
        return value


class MeProfileSerializer(serializers.Serializer):
    """Read/update the authenticated user's own profile.

    User-level fields (full_name, phone) and role-specific profile fields are
    updatable; email, role, timestamps are read-only.
    """

    id = serializers.IntegerField(read_only=True)
    email = serializers.EmailField(read_only=True)
    full_name = serializers.CharField(max_length=150)
    phone = serializers.CharField(max_length=20, required=False, allow_blank=True)
    role = serializers.CharField(max_length=20, read_only=True)
    is_active = serializers.BooleanField(read_only=True)
    date_joined = serializers.DateTimeField(read_only=True)
    last_login = serializers.DateTimeField(read_only=True, allow_null=True)
    # Employee profile fields
    headline = serializers.CharField(max_length=255, required=False, allow_blank=True)
    summary = serializers.CharField(required=False, allow_blank=True)
    city = serializers.CharField(max_length=100, required=False, allow_blank=True)
    country = serializers.CharField(max_length=100, required=False, allow_blank=True)
    experience_months = serializers.IntegerField(required=False, allow_null=True)
    expected_salary_paise = serializers.IntegerField(required=False, allow_null=True)
    job_status = serializers.CharField(max_length=20, required=False, allow_blank=True)
    # Employer profile fields
    company_name = serializers.CharField(
        max_length=255, required=False, allow_blank=True
    )
    contact_person = serializers.CharField(
        max_length=150, required=False, allow_blank=True
    )
    contact_email = serializers.EmailField(required=False, allow_blank=True)
    phone_profile = serializers.CharField(
        max_length=20, required=False, allow_blank=True
    )
    address = serializers.CharField(required=False, allow_blank=True)
    website = serializers.URLField(required=False, allow_blank=True)
    industry = serializers.CharField(max_length=100, required=False, allow_blank=True)
    description = serializers.CharField(required=False, allow_blank=True)


class MeDeletionRequestSerializer(serializers.Serializer):
    """Request deletion of the authenticated user's own account."""

    reason = serializers.CharField(max_length=1000, required=False, allow_blank=True)


class DeletionStatusSerializer(serializers.Serializer):
    """Self-service account deletion status for the authenticated user."""

    status = serializers.CharField()
    scheduled = serializers.BooleanField()
    deletion_scheduled_at = serializers.DateTimeField(allow_null=True)
    deletion_reason = serializers.CharField(allow_blank=True)
    days_remaining = serializers.IntegerField(allow_null=True)
    can_cancel = serializers.BooleanField()


class DeletionCancelSerializer(serializers.Serializer):
    """Optional body when cancelling a scheduled/pending account deletion."""

    reason = serializers.CharField(max_length=1000, required=False, allow_blank=True)
