import hashlib

import pytest
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient

from apps.audit.models import AuditLog

User = get_user_model()


@pytest.fixture
def api():
    return APIClient()


@pytest.fixture
def superadmin(db):
    return User.objects.create_superuser(
        email="sa@twodots.test", password="DevPass123!", full_name="Super Admin"
    )


@pytest.fixture
def superadmin_client(api, superadmin):
    api.force_authenticate(user=superadmin)
    return api


@pytest.mark.django_db
def test_employee_registration_success(api):
    resp = api.post(
        "/api/v1/auth/register/employee",
        {
            "full_name": "Priya",
            "email": "priya@test.com",
            "password": "StrongPass123!",
            "password2": "StrongPass123!",
            "accept_terms": True,
        },
        format="json",
    )
    assert resp.status_code == 200, resp.data
    assert resp.data["detail"] == (
        "If an account exists for this email, you will receive next steps."
    )
    assert User.objects.filter(email="priya@test.com").exists()
    user = User.objects.get(email="priya@test.com")
    assert user.is_active is False
    assert user.employee_profile is not None


@pytest.mark.django_db
def test_employer_registration_atomic(api):
    resp = api.post(
        "/api/v1/auth/register/employer",
        {
            "full_name": "Alex",
            "email": "alex@co.test",
            "password": "StrongPass123!",
            "password2": "StrongPass123!",
            "accept_terms": True,
            "company_name": "Acme",
        },
        format="json",
    )
    assert resp.status_code == 200, resp.data
    u = User.objects.get(email="alex@co.test")
    assert u.role == "employer"
    assert u.employer_profile.company_name == "Acme"


@pytest.mark.django_db
def test_duplicate_registration_enumeration_safe(api):
    User.objects.create_user(
        email="dup@test.com",
        password="StrongPass123!",
        full_name="Dup",
        role="employee",
    )
    resp = api.post(
        "/api/v1/auth/register/employee",
        {
            "full_name": "Dup2",
            "email": "dup@test.com",
            "password": "StrongPass123!",
            "password2": "StrongPass123!",
            "accept_terms": True,
        },
        format="json",
    )
    assert resp.status_code == 200
    assert resp.data["detail"] == (
        "If an account exists for this email, you will receive next steps."
    )


@pytest.mark.django_db
def test_registration_uniform_response_new_vs_existing(api):
    # New registration and existing-email registration must return identical
    # status (200) and body (generic), so email membership cannot be enumerated.
    existing_email = "uniform@test.com"
    User.objects.create_user(
        email=existing_email,
        password="StrongPass123!",
        full_name="Existing",
    )

    new_email = "uniform-new@test.com"
    new_payload = {
        "full_name": "New User",
        "email": new_email,
        "password": "StrongPass123!",
        "password2": "StrongPass123!",
        "accept_terms": True,
    }
    existing_payload = dict(new_payload, email=existing_email)

    resp_new = api.post("/api/v1/auth/register/employee", new_payload, format="json")
    resp_existing = api.post(
        "/api/v1/auth/register/employee", existing_payload, format="json"
    )

    assert resp_new.status_code == 200
    assert resp_existing.status_code == 200
    assert resp_new.data == resp_existing.data
    assert resp_new.data["detail"] == (
        "If an account exists for this email, you will receive next steps."
    )
    # New account was still created (inactive) server-side.
    assert User.objects.filter(email=new_email).exists()
    assert User.objects.get(email=new_email).is_active is False


@pytest.mark.django_db
def test_login_success_and_failure(api):
    User.objects.create_user(
        email="u@test.com", password="StrongPass123!", full_name="U", role="employee"
    )
    ok = api.post(
        "/api/v1/auth/login",
        {"email": "u@test.com", "password": "StrongPass123!"},
        format="json",
    )
    assert ok.status_code == 200
    assert ok.data["user"]["email"] == "u@test.com"
    bad = api.post(
        "/api/v1/auth/login",
        {"email": "u@test.com", "password": "wrong"},
        format="json",
    )
    assert bad.status_code == 401
    assert bad.data["code"] == "E201"


@pytest.mark.django_db
def test_auth_me_requires_auth(api):
    resp = api.get("/api/v1/auth/me")
    assert resp.status_code == 401


@pytest.mark.django_db
def test_auth_me_returns_role_permissions(api):
    u = User.objects.create_user(
        email="me@test.com", password="StrongPass123!", full_name="Me", role="employee"
    )
    api.force_authenticate(user=u)
    resp = api.get("/api/v1/auth/me")
    assert resp.status_code == 200
    assert resp.data["user"]["role"] == "employee"
    assert "permissions" in resp.data


@pytest.mark.django_db
def test_logout(api):
    u = User.objects.create_user(
        email="lo@test.com", password="StrongPass123!", full_name="Lo", role="employee"
    )
    api.force_authenticate(user=u)
    resp = api.post("/api/v1/auth/logout")
    assert resp.status_code == 200


@pytest.mark.django_db
def test_csrf_token_endpoint(api):
    resp = api.get("/api/v1/auth/csrf/")
    assert resp.status_code == 200
    assert "csrfToken" in resp.data


@pytest.mark.django_db
def test_password_reset_otp_flow(api):
    u = User.objects.create_user(
        email="r2@test.com", password="StrongPass123!", full_name="R2", role="employee"
    )
    from apps.accounts.services import create_email_otp

    # Request reset → enumeration-safe 200 regardless of email existence
    resp = api.post(
        "/api/v1/auth/password-reset/request",
        {"email": "r2@test.com"},
        format="json",
    )
    assert resp.status_code == 200, resp.data

    # Create OTP directly (simulating email receipt via console backend)
    raw_otp = create_email_otp(email="r2@test.com", purpose="password_reset", user=u)

    # Confirm with email + OTP + new password
    confirm = api.post(
        "/api/v1/auth/password-reset/confirm",
        {
            "email": "r2@test.com",
            "otp": raw_otp,
            "password": "NewStrongPass123!",
            "password2": "NewStrongPass123!",
        },
        format="json",
    )
    assert confirm.status_code == 200, confirm.data
    u.refresh_from_db()
    assert u.check_password("NewStrongPass123!")


@pytest.mark.django_db
def test_password_reset_invalid_otp(api):
    resp = api.post(
        "/api/v1/auth/password-reset/confirm",
        {
            "email": "r3@test.com",
            "otp": "000000",
            "password": "NewStrongPass123!",
            "password2": "NewStrongPass123!",
        },
        format="json",
    )
    assert resp.status_code == 400
    assert resp.data["code"] == "validation_error"


@pytest.mark.django_db
def test_change_password(api):
    u = User.objects.create_user(
        email="cp@test.com", password="StrongPass123!", full_name="Cp", role="employee"
    )
    api.force_authenticate(user=u)
    resp = api.patch(
        "/api/v1/auth/me",
        {
            "current_password": "StrongPass123!",
            "password": "NewStrongPass123!",
            "password2": "NewStrongPass123!",
        },
        format="json",
    )
    assert resp.status_code == 200, resp.data
    u.refresh_from_db()
    assert u.check_password("NewStrongPass123!")


@pytest.mark.django_db
def test_change_password_wrong_current(api):
    u = User.objects.create_user(
        email="cp2@test.com",
        password="StrongPass123!",
        full_name="Cp2",
        role="employee",
    )
    api.force_authenticate(user=u)
    resp = api.patch(
        "/api/v1/auth/me",
        {
            "current_password": "wrong",
            "password": "NewStrongPass123!",
            "password2": "NewStrongPass123!",
        },
        format="json",
    )
    assert resp.status_code == 401


@pytest.mark.django_db
def test_permission_group_crud(superadmin_client):
    resp = superadmin_client.post(
        "/api/v1/admin/groups",
        {"name": "Support", "codenames": ["manage_permission_groups"]},
        format="json",
    )
    assert resp.status_code == 201, resp.data
    gid = resp.data["id"]
    # list
    lst = superadmin_client.get("/api/v1/admin/groups")
    assert lst.status_code == 200
    assert any(g["id"] == gid for g in lst.data)
    # retrieve
    r = superadmin_client.get(f"/api/v1/admin/groups/{gid}")
    assert r.status_code == 200
    # partial update
    pu = superadmin_client.patch(
        f"/api/v1/admin/groups/{gid}", {"name": "Support2"}, format="json"
    )
    assert pu.status_code == 200
    assert pu.data["name"] == "Support2"
    # delete
    d = superadmin_client.delete(f"/api/v1/admin/groups/{gid}")
    assert d.status_code == 204


@pytest.mark.django_db
def test_unknown_codename_rejected(superadmin_client):
    resp = superadmin_client.post(
        "/api/v1/admin/groups",
        {"name": "Bad", "codenames": ["not_a_catalogue_permission"]},
        format="json",
    )
    assert resp.status_code == 400
    assert "codenames" in (resp.data.get("fields") or {})


@pytest.mark.django_db
def test_permission_group_requires_permission(api):
    u = User.objects.create_user(
        email="nop@test.com",
        password="StrongPass123!",
        full_name="NoP",
        role="subadmin",
    )
    api.force_authenticate(user=u)
    resp = api.get("/api/v1/admin/groups")
    assert resp.status_code == 403
    assert resp.data["code"] == "E301"


@pytest.mark.django_db
def test_subadmin_assignment_and_enforcement(superadmin_client, api):
    # create group with a real existing codename
    g = superadmin_client.post(
        "/api/v1/admin/groups",
        {"name": "CatMgr", "codenames": ["manage_categories"]},
        format="json",
    )
    assert g.status_code == 201
    gid = g.data["id"]
    # create subadmin
    s = superadmin_client.post(
        "/api/v1/admin/subadmins",
        {
            "email": "sub@test.com",
            "full_name": "Sub",
            "password": "StrongPass123!",
            "group_ids": [gid],
        },
        format="json",
    )
    assert s.status_code == 201, s.data
    sub = User.objects.get(email="sub@test.com")
    assert sub.role == "subadmin"
    assert sub.has_perm("catalog.manage_categories")
    # verify enforcement via admin groups endpoint (manage_permission_groups not granted)
    client = APIClient()
    client.force_authenticate(user=sub)
    denied = client.get("/api/v1/admin/groups")
    assert denied.status_code == 403


@pytest.mark.django_db
def test_superadmin_bypass(superadmin_client):
    # superadmin can access groups even without explicit group membership
    resp = superadmin_client.get("/api/v1/admin/groups")
    assert resp.status_code == 200


@pytest.mark.django_db
def test_audit_log_created_on_registration_and_group_change(superadmin_client, api):
    api.post(
        "/api/v1/auth/register/employee",
        {
            "full_name": "Audit",
            "email": "audit@test.com",
            "password": "StrongPass123!",
            "password2": "StrongPass123!",
            "accept_terms": True,
        },
        format="json",
    )
    assert AuditLog.objects.filter(action_code="account.registered").exists()
    # group change by superadmin
    g = superadmin_client.post(
        "/api/v1/admin/groups", {"name": "G2", "codenames": []}, format="json"
    )
    assert g.status_code == 201
    # TD-fixall-001: a group CREATE is audited as permission_group.created
    # (previously mislabelled permission_group.updated).
    assert AuditLog.objects.filter(action_code="permission_group.created").exists()


@pytest.mark.django_db
def test_audit_log_view_requires_permission(api):
    u = User.objects.create_user(
        email="noaudit@test.com",
        password="StrongPass123!",
        full_name="Na",
        role="employee",
    )
    api.force_authenticate(user=u)
    resp = api.get("/api/v1/admin/audit-logs")
    assert resp.status_code == 403
    assert resp.data["code"] == "E301"


@pytest.mark.django_db
def test_catalogue_matches_architecture():
    from django.contrib.auth.models import Permission

    existing = set(Permission.objects.values_list("codename", flat=True))
    # every catalogue entry that is buildable should be present only if declared;
    # assert at least the accounts/employers/employees/catalog/pricing/audit ones exist
    expected = {
        "manage_subadmins",
        "manage_permission_groups",
        "view_employers",
        "manage_employers",
        "view_employees",
        "manage_employees",
        "manage_categories",
        "manage_profile_prices",
        "view_audit_logs",
    }
    assert expected.issubset(existing)


@pytest.mark.django_db
def test_invalid_registration_fields(api):
    resp = api.post("/api/v1/auth/register/employee", {"email": "bad"}, format="json")
    assert resp.status_code == 400
    assert "fields" in resp.data


# --- Phase 1: 6-digit email OTP verification ---------------------------------


@pytest.mark.django_db
def test_employee_registration_requires_email_verification(api):
    resp = api.post(
        "/api/v1/auth/register/employee",
        {
            "full_name": "Priya",
            "email": "priya3@test.com",
            "password": "StrongPass123!",
            "password2": "StrongPass123!",
            "accept_terms": True,
        },
        format="json",
    )
    assert resp.status_code == 200, resp.data
    assert resp.data["detail"] == (
        "If an account exists for this email, you will receive next steps."
    )
    user = User.objects.get(email="priya3@test.com")
    assert user.is_active is False
    assert user.employee_profile is not None


@pytest.mark.django_db
def test_email_otp_verification_activates_account(api):
    # Register creates inactive user and triggers OTP send
    resp = api.post(
        "/api/v1/auth/register/employee",
        {
            "full_name": "Priya",
            "email": "priya4@test.com",
            "password": "StrongPass123!",
            "password2": "StrongPass123!",
            "accept_terms": True,
        },
        format="json",
    )
    assert resp.status_code == 200
    user = User.objects.get(email="priya4@test.com")
    assert user.is_active is False

    from apps.accounts.services import create_email_otp

    raw_otp = create_email_otp(
        email="priya4@test.com", purpose="registration", user=user
    )

    verify = api.post(
        "/api/v1/auth/otp/verify",
        {"email": "priya4@test.com", "otp": raw_otp, "purpose": "registration"},
        format="json",
    )
    assert verify.status_code == 200, verify.data
    user.refresh_from_db()
    assert user.is_active is True


@pytest.mark.django_db
def test_login_blocked_until_email_verified(api):
    User.objects.create_user(
        email="inactive@test.com",
        password="StrongPass123!",
        full_name="Inactive",
        role="employee",
        is_active=False,
    )
    resp = api.post(
        "/api/v1/auth/login",
        {"email": "inactive@test.com", "password": "StrongPass123!"},
        format="json",
    )
    assert resp.status_code == 401
    assert resp.data["code"] == "E201"


@pytest.mark.django_db
def test_password_reset_request_enumeration_safe(api):
    # Non-existent email returns same 200 as existing email
    resp = api.post(
        "/api/v1/auth/password-reset/request",
        {"email": "no-such-user@test.com"},
        format="json",
    )
    assert resp.status_code == 200
    assert resp.data["detail"] == (
        "If an account exists for this email, you will receive next steps."
    )


@pytest.mark.django_db
def test_email_otp_enumeration_safe(api):
    from apps.accounts.services import create_email_otp

    # Wrong OTP on nonexistent email → generic 400
    resp = api.post(
        "/api/v1/auth/otp/verify",
        {"email": "nonexistent@test.com", "otp": "000000", "purpose": "registration"},
        format="json",
    )
    assert resp.status_code == 400
    assert resp.data["code"] == "validation_error"

    # Wrong OTP on email with an existing OTP → same generic 400 body
    u = User.objects.create_user(
        email="otp@test.com",
        password="StrongPass123!",
        full_name="O",
        role="employee",
        is_active=False,
    )
    create_email_otp(email="otp@test.com", purpose="registration", user=u)

    resp2 = api.post(
        "/api/v1/auth/otp/verify",
        {"email": "otp@test.com", "otp": "000000", "purpose": "registration"},
        format="json",
    )
    assert resp2.status_code == 400
    assert resp2.data == resp.data

    # Failed OTP verification is audited (email_otp.failed), sha256 email_hash + purpose only.
    assert AuditLog.objects.filter(action_code="email_otp.failed").exists()


@pytest.mark.django_db
def test_failed_otp_is_audited_without_raw_otp(api):
    u = User.objects.create_user(
        email="audit-otp@test.com",
        password="StrongPass123!",
        full_name="AuditOtp",
        role="employee",
        is_active=False,
    )
    from apps.accounts.services import create_email_otp

    create_email_otp(email="audit-otp@test.com", purpose="registration", user=u)

    # Wrong OTP → generic 400 and an email_otp.failed audit record.
    resp = api.post(
        "/api/v1/auth/otp/verify",
        {"email": "audit-otp@test.com", "otp": "000000", "purpose": "registration"},
        format="json",
    )
    assert resp.status_code == 400
    audit = AuditLog.objects.filter(action_code="email_otp.failed").latest("created_at")
    assert (
        audit.metadata["email_hash"]
        == hashlib.sha256(b"audit-otp@test.com").hexdigest()
    )
    assert audit.metadata.get("purpose") == "registration"
    # The raw email address and its plaintext "email" key must not be stored.
    assert "email" not in audit.metadata
    assert "audit-otp@test.com" not in str(audit.metadata)
    # No raw OTP and no full email address leak in the audit metadata.
    assert "otp" not in audit.metadata
    assert "000000" not in str(audit.metadata)


@pytest.mark.django_db
def test_send_otp_email_logs_delivery_failure_without_otp(api, monkeypatch, caplog):
    from apps.accounts import services

    def boom(*args, **kwargs):
        raise RuntimeError("smtp unavailable")

    monkeypatch.setattr(services, "send_mail", boom)
    with caplog.at_level("WARNING", logger="twodots.accounts"):
        services.send_otp_email(
            email="fail@test.com", otp="123456", purpose="registration"
        )
    assert "otp.email_delivery_failed" in caplog.text
    assert "test.com" in caplog.text
    assert "registration" in caplog.text
    # The raw OTP must never appear in logs.
    assert "123456" not in caplog.text


# --- D-1 regression: browser logout 403 E301 (CSRF trusted origins) ---------
# Invariant: under prod settings, when CSRF_TRUSTED_ORIGINS is unset/empty the
# effective trusted origins fall back to CORS_ALLOWED_ORIGINS, so a browser
# POST from an allowed origin (e.g. http://localhost:3000) is not rejected by
# CsrfViewMiddleware with "Origin checking failed". An explicit
# CSRF_TRUSTED_ORIGINS still wins, and untrusted origins are never added.


def _prod_csrf_settings(env_overrides):
    import json
    import os
    import subprocess
    import sys
    from pathlib import Path

    code = (
        "import os, json; os.environ['DJANGO_SETTINGS_MODULE']='server.settings.prod'; "
        "import django; django.setup(); "
        "from django.conf import settings; "
        "print(json.dumps({'csrf': list(settings.CSRF_TRUSTED_ORIGINS), "
        "'cors': list(settings.CORS_ALLOWED_ORIGINS)}))"
    )
    env = {k: v for k, v in os.environ.items()}
    # Required prod env (mirrors test_phase0._run_prod_setup) plus explicit
    # console-email opt-in so prod setup does not fail-fast for unrelated reasons.
    env.update(
        {
            "DJANGO_SECRET_KEY": "test-secret-key-for-prod-settings-test-only",
            "DATABASE_URL": "sqlite:////tmp/twodots-prod-settings-test.db",
            "ALLOWED_HOSTS": "localhost",
            # Prod settings require an explicit object-storage bucket before any
            # other validation; use a non-production test value so the subprocess
            # can reach the CSRF assertions under test.
            "MINIO_BUCKET": "twodots-test",
            "EMAIL_URL": "console://",
            "ALLOW_CONSOLE_EMAIL": "true",
        }
    )
    # Empty values override the repository .env because read_env only fills
    # missing process variables. Tests can then explicitly select their inputs.
    env["CORS_ALLOWED_ORIGINS"] = ""
    env["CSRF_TRUSTED_ORIGINS"] = ""
    env["VERCEL_ORIGIN"] = ""
    for key, value in env_overrides.items():
        if value is None:
            # Keep .env values out of tests that intentionally model unset vars.
            env[key] = ""
        else:
            env[key] = value
    proc = subprocess.run(
        [sys.executable, "-c", code],
        capture_output=True,
        text=True,
        cwd=Path(__file__).resolve().parents[1],
        env=env,
    )
    assert proc.returncode == 0, proc.stderr
    return json.loads(proc.stdout.strip().splitlines()[-1])


def test_prod_csrf_trusted_origins_fall_back_to_cors_when_unset():
    # D-1: CORS set, CSRF_TRUSTED_ORIGINS unset -> effective CSRF list = CORS list.
    out = _prod_csrf_settings(
        {
            "CORS_ALLOWED_ORIGINS": "http://localhost:3000,http://127.0.0.1:3000",
            "CSRF_TRUSTED_ORIGINS": None,
        }
    )
    assert out["cors"] == ["http://localhost:3000", "http://127.0.0.1:3000"]
    assert out["csrf"] == out["cors"]
    # No CSRF weakening: untrusted origins are not implicitly trusted.
    assert "http://evil.example" not in out["csrf"]


def test_prod_csrf_trusted_origins_fall_back_to_cors_when_empty():
    # docker-compose / .env may render CSRF_TRUSTED_ORIGINS="" — must fall back too.
    out = _prod_csrf_settings(
        {
            "CORS_ALLOWED_ORIGINS": "http://localhost:3000",
            "CSRF_TRUSTED_ORIGINS": "",
        }
    )
    assert out["csrf"] == ["http://localhost:3000"]


def test_prod_csrf_trusted_origins_explicit_value_wins_over_cors():
    out = _prod_csrf_settings(
        {
            "CORS_ALLOWED_ORIGINS": "http://localhost:3000,http://localhost:5173",
            "CSRF_TRUSTED_ORIGINS": "https://explicit.example",
        }
    )
    assert out["csrf"] == ["https://explicit.example"]
    assert "http://evil.example" not in out["csrf"]


# --- TD-USER-MGMT-001: subadmin invitations + admin user management ---


@pytest.mark.django_db
def test_user_mgmt_catalogue_has_new_codenames():
    from apps.core.permissions import PERMISSION_CATALOGUE

    for codename in (
        "manage_users",
        "view_users",
        "export_user_data",
        "request_user_deletion",
    ):
        assert codename in PERMISSION_CATALOGUE
        assert PERMISSION_CATALOGUE[codename][0] == "accounts"


@pytest.mark.django_db
def test_user_mgmt_new_permissions_exist_as_django_perms():
    from django.contrib.auth.models import Permission

    existing = set(Permission.objects.values_list("codename", flat=True))
    for codename in (
        "manage_users",
        "view_users",
        "export_user_data",
        "request_user_deletion",
    ):
        assert codename in existing, f"{codename} not created as a Django permission"


@pytest.mark.django_db
def test_subadmin_invite_enumeration_safe(superadmin_client):
    from apps.accounts.models import SubadminInvitation

    # Existing email → 201 (generic)
    User.objects.create_user(
        email="exist@test.com",
        password="StrongPass123!",
        full_name="Existing",
        role="employee",
    )
    resp = superadmin_client.post(
        "/api/v1/admin/subadmins/invite",
        {"email": "exist@test.com", "full_name": "Existing User"},
        format="json",
    )
    assert resp.status_code == 201, resp.data

    # New email → 201 (generic, same body)
    resp2 = superadmin_client.post(
        "/api/v1/admin/subadmins/invite",
        {"email": "new@test.com", "full_name": "New User"},
        format="json",
    )
    assert resp2.status_code == 201, resp2.data
    assert resp.data == resp2.data

    # Invitation record created
    assert SubadminInvitation.objects.filter(email="new@test.com").exists()
    inv = SubadminInvitation.objects.get(email="new@test.com")
    assert inv.is_active
    assert inv.accepted_at is None


@pytest.mark.django_db
def test_subadmin_invite_verify_creates_and_activates(superadmin_client, superadmin):
    from apps.accounts.models import SubadminInvitation
    from apps.accounts.services import invite_subadmin

    # Invite → get raw OTP internally
    raw_otp = invite_subadmin(
        email="verify@test.com", full_name="Verify User", invited_by=superadmin
    )

    # Verify via API
    resp = superadmin_client.post(
        "/api/v1/admin/subadmins/invite/verify",
        {
            "email": "verify@test.com",
            "otp": raw_otp,
            "password": "StrongPass123!",
            "password2": "StrongPass123!",
            "full_name": "Verify User",
        },
        format="json",
    )
    assert resp.status_code == 200, resp.data
    assert resp.data["role"] == "subadmin"
    assert resp.data["is_active"] is True

    user = User.objects.get(email="verify@test.com")
    assert user.check_password("StrongPass123!")
    assert user.is_active is True
    assert user.role == User.Role.SUBADMIN
    assert hasattr(user, "subadmin_profile")

    # Invitation marked accepted
    inv = SubadminInvitation.objects.get(email="verify@test.com")
    assert inv.accepted_at is not None
    assert inv.is_active is False


@pytest.mark.django_db
def test_subadmin_invite_verify_wrong_otp(superadmin_client, superadmin):
    from apps.accounts.services import invite_subadmin

    invite_subadmin(email="wrongotp@test.com", full_name="Wrong", invited_by=superadmin)

    resp = superadmin_client.post(
        "/api/v1/admin/subadmins/invite/verify",
        {
            "email": "wrongotp@test.com",
            "otp": "000000",
            "password": "StrongPass123!",
            "password2": "StrongPass123!",
        },
        format="json",
    )
    assert resp.status_code == 400
    assert resp.data["code"] == "validation_error"


@pytest.mark.django_db
def test_subadmin_invite_requires_permission(api):
    u = User.objects.create_user(
        email="noperm@test.com",
        password="StrongPass123!",
        full_name="NoP",
        role="employee",
    )
    client = APIClient()
    client.force_authenticate(user=u)
    resp = client.post(
        "/api/v1/admin/subadmins/invite",
        {"email": "a@test.com", "full_name": "A"},
        format="json",
    )
    assert resp.status_code == 403


@pytest.mark.django_db
def test_admin_user_list(superadmin_client):
    # Create users of various roles
    User.objects.create_user(
        email="e1@test.com",
        password="StrongPass123!",
        full_name="Emp One",
        role="employee",
    )
    User.objects.create_user(
        email="e2@test.com",
        password="StrongPass123!",
        full_name="Emp Two",
        role="employee",
    )
    User.objects.create_user(
        email="er@test.com",
        password="StrongPass123!",
        full_name="Emp R",
        role="employer",
    )
    User.objects.create_user(
        email="s@test.com", password="StrongPass123!", full_name="Sub", role="subadmin"
    )

    resp = superadmin_client.get("/api/v1/admin/users")
    assert resp.status_code == 200, resp.data
    ids = {u["id"] for u in resp.data}
    assert len(ids) >= 4

    # Role filter
    resp_emp = superadmin_client.get("/api/v1/admin/users", {"role": "employee"})
    assert resp_emp.status_code == 200
    assert all(u["role"] == "employee" for u in resp_emp.data)

    # Search
    resp_search = superadmin_client.get("/api/v1/admin/users", {"search": "Emp One"})
    assert resp_search.status_code == 200
    assert len(resp_search.data) >= 1
    assert resp_search.data[0]["full_name"] == "Emp One"


@pytest.mark.django_db
def test_admin_user_list_requires_permission(api):
    u = User.objects.create_user(
        email="noperm2@test.com",
        password="StrongPass123!",
        full_name="NoP2",
        role="employee",
    )
    client = APIClient()
    client.force_authenticate(user=u)
    resp = client.get("/api/v1/admin/users")
    assert resp.status_code == 403


@pytest.mark.django_db
def test_admin_user_lists_accept_role_scoped_permissions(subadmin_factory):
    employee_viewer = subadmin_factory(
        "employee-list-viewer@test.com", [("employees", "view_employees")]
    )
    client = APIClient()
    client.force_authenticate(user=employee_viewer)
    employee = User.objects.create_user(
        email="scoped-employee@test.com",
        password="StrongPass123!",
        full_name="Scoped Employee",
        role="employee",
    )
    User.objects.create_user(
        email="scoped-employer@test.com",
        password="StrongPass123!",
        full_name="Scoped Employer",
        role="employer",
    )

    employees = client.get("/api/v1/admin/users", {"role": "employee"})
    employers = client.get("/api/v1/admin/users", {"role": "employer"})
    all_users = client.get("/api/v1/admin/users")

    assert employees.status_code == 200, employees.data
    assert all(row["role"] == "employee" for row in employees.data)
    assert any(row["id"] == employee.id for row in employees.data)
    assert employers.status_code == 403, employers.data
    assert all_users.status_code == 403, all_users.data


@pytest.mark.django_db
def test_admin_user_detail(superadmin_client):
    u = User.objects.create_user(
        email="detail@test.com",
        password="StrongPass123!",
        full_name="Detail User",
        role="employee",
    )
    resp = superadmin_client.get(f"/api/v1/admin/users/{u.id}")
    assert resp.status_code == 200, resp.data
    assert resp.data["email"] == "detail@test.com"
    assert resp.data["full_name"] == "Detail User"
    assert resp.data["role"] == "employee"


@pytest.mark.django_db
def test_admin_user_detail_not_found(superadmin_client):
    resp = superadmin_client.get("/api/v1/admin/users/999999")
    assert resp.status_code == 404


@pytest.mark.django_db
def test_admin_user_ban(superadmin_client):
    u = User.objects.create_user(
        email="ban@test.com",
        password="StrongPass123!",
        full_name="Ban Me",
        role="employee",
    )
    resp = superadmin_client.patch(
        f"/api/v1/admin/users/{u.id}/ban", {"reason": "policy violation"}, format="json"
    )
    assert resp.status_code == 200, resp.data
    assert resp.data["is_active"] is False
    u.refresh_from_db()
    assert u.is_active is False

    # Audit logged
    from apps.audit.models import AuditLog

    assert AuditLog.objects.filter(
        action_code="user.banned", target_id=str(u.id)
    ).exists()


@pytest.mark.django_db
def test_admin_user_ban_self(superadmin_client):
    sa = User.objects.get(email="sa@twodots.test")
    resp = superadmin_client.patch(
        f"/api/v1/admin/users/{sa.id}/ban", {"reason": "self ban"}, format="json"
    )
    assert resp.status_code == 400


@pytest.mark.django_db
def test_admin_user_reactivate(superadmin_client):
    u = User.objects.create_user(
        email="react@test.com",
        password="StrongPass123!",
        full_name="React Me",
        role="employee",
        is_active=False,
    )
    resp = superadmin_client.patch(
        f"/api/v1/admin/users/{u.id}/reactivate", {}, format="json"
    )
    assert resp.status_code == 200, resp.data
    assert resp.data["is_active"] is True
    u.refresh_from_db()
    assert u.is_active is True


@pytest.mark.django_db
def test_admin_user_dev_delete_403_in_non_debug(superadmin_client):
    u = User.objects.create_user(
        email="todelete@test.com",
        password="StrongPass123!",
        full_name="To Delete",
        role="employee",
    )
    resp = superadmin_client.delete(f"/api/v1/admin/users/{u.id}", format="json")
    assert resp.status_code == 403, resp.data
    assert User.objects.filter(email="todelete@test.com").exists()


@pytest.mark.django_db
def test_admin_user_dev_delete_204_in_debug(superadmin_client):
    from django.test import override_settings

    u = User.objects.create_user(
        email="todelete2@test.com",
        password="StrongPass123!",
        full_name="To Delete 2",
        role="employee",
    )

    with override_settings(DEBUG=True):
        resp = superadmin_client.delete(f"/api/v1/admin/users/{u.id}", format="json")
        assert resp.status_code == 204, resp.data
        assert not User.objects.filter(email="todelete2@test.com").exists()

    # Audit logged
    from apps.audit.models import AuditLog

    assert AuditLog.objects.filter(action_code="user.deleted").exists()


@pytest.mark.django_db
def test_admin_user_export_csv(superadmin_client):
    u = User.objects.create_user(
        email="export@test.com",
        password="StrongPass123!",
        full_name="Export Me",
        role="employee",
    )
    resp = superadmin_client.get(f"/api/v1/admin/users/{u.id}/export-csv")
    assert resp.status_code == 200, resp.data
    assert "text/csv" in (resp.get("Content-Type") or "")
    assert "attachment" in (resp.get("Content-Disposition") or "")
    content = resp.content.decode()
    assert "export@test.com" in content
    assert "Export Me" in content
    assert "employee" in content

    # Audit logged
    from apps.audit.models import AuditLog

    assert AuditLog.objects.filter(
        action_code="user.exported", target_id=str(u.id)
    ).exists()


@pytest.mark.django_db
def test_admin_user_export_csv_requires_permission(api):
    u = User.objects.create_user(
        email="noperm3@test.com",
        password="StrongPass123!",
        full_name="NoP3",
        role="employee",
    )
    client = APIClient()
    client.force_authenticate(user=u)
    resp = client.get("/api/v1/admin/users/1/export-csv")
    assert resp.status_code == 403


@pytest.mark.django_db
def test_admin_user_deletion_request(superadmin_client, superadmin):
    u = User.objects.create_user(
        email="deletion@test.com",
        password="StrongPass123!",
        full_name="Deletion",
        role="employee",
    )
    resp = superadmin_client.post(
        f"/api/v1/admin/users/{u.id}/deletion-request",
        {"reason": "GDPR request"},
        format="json",
    )
    assert resp.status_code == 201, resp.data
    assert resp.data["status"] == "pending"

    from apps.accounts.models import UserDeletionRequest

    dr = UserDeletionRequest.objects.get(user=u)
    assert dr.status == UserDeletionRequest.Status.PENDING
    assert dr.reason == "GDPR request"
    assert dr.requested_by_id == superadmin.id

    # User NOT deleted
    assert User.objects.filter(email="deletion@test.com").exists()

    # Audit logged
    from apps.audit.models import AuditLog

    assert AuditLog.objects.filter(
        action_code="user.deletion_requested", target_id=str(u.id)
    ).exists()


@pytest.mark.django_db
def test_admin_user_deletion_request_requires_permission(api):
    u = User.objects.create_user(
        email="noperm4@test.com",
        password="StrongPass123!",
        full_name="NoP4",
        role="employee",
    )
    target = User.objects.create_user(
        email="target@test.com",
        password="StrongPass123!",
        full_name="Target",
        role="employee",
    )
    client = APIClient()
    client.force_authenticate(user=u)
    resp = client.post(
        f"/api/v1/admin/users/{target.id}/deletion-request",
        {"reason": "x"},
        format="json",
    )
    assert resp.status_code == 403


@pytest.mark.django_db
def test_admin_user_ban_requires_permission(api):
    admin_u = User.objects.create_user(
        email="baner@test.com",
        password="StrongPass123!",
        full_name="Baner",
        role="employee",
    )
    target = User.objects.create_user(
        email="bantarget@test.com",
        password="StrongPass123!",
        full_name="Target",
        role="employee",
    )
    client = APIClient()
    client.force_authenticate(user=admin_u)
    resp = client.patch(f"/api/v1/admin/users/{target.id}/ban", {}, format="json")
    assert resp.status_code == 403


@pytest.mark.django_db
def test_audit_no_otp_or_password_in_metadata(superadmin_client, superadmin):
    from apps.accounts.services import invite_subadmin
    from apps.audit.models import AuditLog

    raw_otp = invite_subadmin(
        email="auditotp@test.com", full_name="Audit", invited_by=superadmin
    )

    superadmin_client.post(
        "/api/v1/admin/subadmins/invite/verify",
        {
            "email": "auditotp@test.com",
            "otp": raw_otp,
            "password": "SecretPass123!",
            "password2": "SecretPass123!",
            "full_name": "Audit",
        },
        format="json",
    )

    audit = AuditLog.objects.filter(action_code="subadmin.activated").latest(
        "created_at"
    )
    meta_str = str(audit.metadata)
    assert raw_otp not in meta_str
    assert "SecretPass123!" not in meta_str
    assert "otp" not in audit.metadata
    assert "password" not in audit.metadata


# --- TD-USER-MGMT-002: permission-based user management ---


@pytest.mark.django_db
def test_user_groups_assign_and_replace(superadmin_client):
    u = User.objects.create_user(
        email="groups@test.com",
        password="StrongPass123!",
        full_name="Groups",
        role="employee",
    )
    g1 = superadmin_client.post(
        "/api/v1/admin/groups",
        {"name": "G1", "codenames": ["view_users"]},
        format="json",
    )
    assert g1.status_code == 201
    gid1 = g1.data["id"]
    g2 = superadmin_client.post(
        "/api/v1/admin/groups",
        {"name": "G2", "codenames": ["view_employees"]},
        format="json",
    )
    assert g2.status_code == 201
    gid2 = g2.data["id"]

    resp = superadmin_client.patch(
        f"/api/v1/admin/users/{u.id}/groups",
        {"group_ids": [gid1]},
        format="json",
    )
    assert resp.status_code == 200, resp.data
    assert resp.data["group_ids"] == [gid1]
    u.refresh_from_db()
    assert u.has_perm("accounts.view_users")

    # Re-assigning replaces the full set (idempotent replace, not append).
    resp2 = superadmin_client.patch(
        f"/api/v1/admin/users/{u.id}/groups",
        {"group_ids": [gid2]},
        format="json",
    )
    assert resp2.status_code == 200
    assert resp2.data["group_ids"] == [gid2]
    u.refresh_from_db()
    assert u.groups.filter(permissions__codename="view_employees").exists()
    assert not u.groups.filter(permissions__codename="view_users").exists()


@pytest.mark.django_db
def test_user_groups_requires_permission(api):
    caller = User.objects.create_user(
        email="nogroup@test.com",
        password="StrongPass123!",
        full_name="NoGroup",
        role="employee",
    )
    target = User.objects.create_user(
        email="grouptarget@test.com",
        password="StrongPass123!",
        full_name="Target",
        role="employee",
    )
    client = APIClient()
    client.force_authenticate(user=caller)
    resp = client.patch(
        f"/api/v1/admin/users/{target.id}/groups",
        {"group_ids": []},
        format="json",
    )
    assert resp.status_code == 403
    assert resp.data["code"] == "E301"


@pytest.mark.django_db
def test_permissioned_subadmin_cannot_assign_user_groups_or_direct_permissions(
    subadmin_factory,
):
    from django.contrib.auth.models import Group, Permission

    actor = subadmin_factory(
        "user-assignment-subadmin@test.com",
        [("accounts", "manage_users")],
    )
    target = User.objects.create_user(
        email="user-assignment-target@test.com",
        password="StrongPass123!",
        full_name="Target",
        role="employee",
    )
    group = Group.objects.create(name="Assignment target")
    permission = Permission.objects.get(codename="view_users")
    client = APIClient()
    client.force_authenticate(user=actor)

    group_response = client.patch(
        f"/api/v1/admin/users/{target.id}/groups",
        {"group_ids": [group.id]},
        format="json",
    )
    permission_response = client.patch(
        f"/api/v1/admin/users/{target.id}/permissions",
        {"permission_ids": [permission.id]},
        format="json",
    )

    assert group_response.status_code == 403
    assert permission_response.status_code == 403
    target.refresh_from_db()
    assert not target.groups.exists()
    assert not target.user_permissions.exists()


@pytest.mark.django_db
def test_user_groups_not_found(superadmin_client):
    resp = superadmin_client.patch(
        "/api/v1/admin/users/999999/groups", {"group_ids": []}, format="json"
    )
    assert resp.status_code == 404


@pytest.mark.django_db
def test_user_groups_invalid_group_id(superadmin_client):
    u = User.objects.create_user(
        email="gbad@test.com",
        password="StrongPass123!",
        full_name="GBad",
        role="employee",
    )
    resp = superadmin_client.patch(
        f"/api/v1/admin/users/{u.id}/groups", {"group_ids": [999999]}, format="json"
    )
    assert resp.status_code == 400


@pytest.mark.django_db
def test_user_permissions_assign_and_replace(superadmin_client):
    from django.contrib.auth.models import Permission

    u = User.objects.create_user(
        email="perms@test.com",
        password="StrongPass123!",
        full_name="Perms",
        role="employee",
    )
    pu = Permission.objects.get(codename="view_users")
    pe = Permission.objects.get(codename="view_employees")

    resp = superadmin_client.patch(
        f"/api/v1/admin/users/{u.id}/permissions",
        {"permission_ids": [pu.id]},
        format="json",
    )
    assert resp.status_code == 200, resp.data
    assert "view_users" in resp.data["codenames"]
    assert "view_employees" not in resp.data["codenames"]
    u.refresh_from_db()
    assert u.user_permissions.filter(codename="view_users").exists()

    # Re-assigning replaces the full set.
    resp2 = superadmin_client.patch(
        f"/api/v1/admin/users/{u.id}/permissions",
        {"permission_ids": [pe.id]},
        format="json",
    )
    assert resp2.status_code == 200
    assert "view_employees" in resp2.data["codenames"]
    assert "view_users" not in resp2.data["codenames"]
    u.refresh_from_db()
    assert u.user_permissions.filter(codename="view_employees").exists()
    assert not u.user_permissions.filter(codename="view_users").exists()


@pytest.mark.django_db
def test_user_permissions_rejects_non_catalogue(superadmin_client):
    from django.contrib.auth.models import Permission

    u = User.objects.create_user(
        email="pcat@test.com",
        password="StrongPass123!",
        full_name="PCat",
        role="employee",
    )
    # Django default model perms exist but are not in PERMISSION_CATALOGUE.
    not_cat = Permission.objects.get(codename="view_user")
    resp = superadmin_client.patch(
        f"/api/v1/admin/users/{u.id}/permissions",
        {"permission_ids": [not_cat.id]},
        format="json",
    )
    assert resp.status_code == 400, resp.data
    assert "not in catalogue" in resp.data["message"]


@pytest.mark.django_db
def test_user_permissions_requires_permission(api):
    caller = User.objects.create_user(
        email="noperms@test.com",
        password="StrongPass123!",
        full_name="NoPerms",
        role="employee",
    )
    target = User.objects.create_user(
        email="pstarget@test.com",
        password="StrongPass123!",
        full_name="PSTarget",
        role="employee",
    )
    client = APIClient()
    client.force_authenticate(user=caller)
    resp = client.patch(
        f"/api/v1/admin/users/{target.id}/permissions",
        {"permission_ids": []},
        format="json",
    )
    assert resp.status_code == 403
    assert resp.data["code"] == "E301"


@pytest.mark.django_db
def test_user_permissions_not_found(superadmin_client):
    resp = superadmin_client.patch(
        "/api/v1/admin/users/999999/permissions", {"permission_ids": []}, format="json"
    )
    assert resp.status_code == 404


@pytest.mark.django_db
def test_user_activity(superadmin_client):
    from apps.core.audit import record_audit

    u = User.objects.create_user(
        email="activity@test.com",
        password="StrongPass123!",
        full_name="Activity",
        role="employee",
    )
    other = User.objects.create_user(
        email="other@test.com",
        password="StrongPass123!",
        full_name="Other",
        role="employee",
    )

    record_audit(actor=u, action="user.login", target_type="user", target_id=u.id)
    record_audit(
        actor=u, action="user.profile_updated", target_type="user", target_id=u.id
    )
    # An entry acted by a different user must NOT appear in u's activity.
    record_audit(
        actor=other, action="user.login", target_type="user", target_id=other.id
    )

    resp = superadmin_client.get(f"/api/v1/admin/users/{u.id}/activity")
    assert resp.status_code == 200, resp.data
    assert resp.data["count"] == 2
    codes = {r["action_code"] for r in resp.data["results"]}
    assert codes == {"user.login", "user.profile_updated"}
    assert all(r["actor_id"] == u.id for r in resp.data["results"])
    for r in resp.data["results"]:
        assert set(r.keys()) >= {
            "id",
            "action_code",
            "target_type",
            "target_id",
            "metadata",
            "created_at",
        }


@pytest.mark.django_db
def test_user_activity_requires_permission(api):
    caller = User.objects.create_user(
        email="noactivity@test.com",
        password="StrongPass123!",
        full_name="NoActivity",
        role="employee",
    )
    client = APIClient()
    client.force_authenticate(user=caller)
    resp = client.get("/api/v1/admin/users/1/activity")
    assert resp.status_code == 403
    assert resp.data["code"] == "E301"


@pytest.mark.django_db
def test_user_activity_not_found(superadmin_client):
    resp = superadmin_client.get("/api/v1/admin/users/999999/activity")
    assert resp.status_code == 404


@pytest.mark.django_db
def test_me_profile_get_employee(api):
    from apps.employees.models import EmployeeProfile

    u = User.objects.create_user(
        email="meemp@test.com",
        password="StrongPass123!",
        full_name="Me Emp",
        role="employee",
        phone="111",
    )
    EmployeeProfile.objects.create(
        user=u, headline="Dev", summary="Hi", city="NYC", country="US"
    )
    api.force_authenticate(user=u)
    resp = api.get("/api/v1/auth/me/profile")
    assert resp.status_code == 200, resp.data
    assert resp.data["email"] == "meemp@test.com"
    assert resp.data["full_name"] == "Me Emp"
    assert resp.data["role"] == "employee"
    assert resp.data["phone"] == "111"
    assert resp.data["headline"] == "Dev"
    assert resp.data["city"] == "NYC"
    assert resp.data["country"] == "US"


@pytest.mark.django_db
def test_me_profile_get_employer(api):
    from apps.employers.models import EmployerProfile

    u = User.objects.create_user(
        email="meemp2@test.com",
        password="StrongPass123!",
        full_name="Me Emp 2",
        role="employer",
    )
    EmployerProfile.objects.create(user=u, company_name="Acme", contact_person="Alex")
    api.force_authenticate(user=u)
    resp = api.get("/api/v1/auth/me/profile")
    assert resp.status_code == 200, resp.data
    assert resp.data["role"] == "employer"
    assert resp.data["company_name"] == "Acme"
    assert resp.data["contact_person"] == "Alex"


@pytest.mark.django_db
def test_me_profile_requires_auth(api):
    resp = api.get("/api/v1/auth/me/profile")
    assert resp.status_code == 401


@pytest.mark.django_db
def test_me_profile_patch_employee(api):
    from apps.employees.models import EmployeeProfile

    u = User.objects.create_user(
        email="mepatch@test.com",
        password="StrongPass123!",
        full_name="Old",
        role="employee",
        phone="111",
    )
    EmployeeProfile.objects.create(user=u, headline="OldHead", city="OldCity")
    api.force_authenticate(user=u)
    resp = api.patch(
        "/api/v1/auth/me/profile",
        {
            "full_name": "New Name",
            "phone": "222",
            "headline": "NewHeadline",
            "city": "NewCity",
        },
        format="json",
    )
    assert resp.status_code == 200, resp.data
    u.refresh_from_db()
    assert u.full_name == "New Name"
    assert u.phone == "222"
    p = u.employee_profile
    assert p.headline == "NewHeadline"
    assert p.city == "NewCity"


@pytest.mark.django_db
def test_me_profile_patch_employer(api):
    from apps.employers.models import EmployerProfile

    u = User.objects.create_user(
        email="mepatch2@test.com",
        password="StrongPass123!",
        full_name="Old",
        role="employer",
    )
    EmployerProfile.objects.create(user=u, company_name="OldCo", address="OldAddr")
    api.force_authenticate(user=u)
    resp = api.patch(
        "/api/v1/auth/me/profile",
        {"company_name": "NewCo", "address": "NewAddr"},
        format="json",
    )
    assert resp.status_code == 200, resp.data
    u.refresh_from_db()
    p = u.employer_profile
    assert p.company_name == "NewCo"
    assert p.address == "NewAddr"


@pytest.mark.django_db
def test_me_profile_patch_ignores_readonly_fields(api):
    u = User.objects.create_user(
        email="mer@test.com",
        password="StrongPass123!",
        full_name="Readonly",
        role="employee",
    )
    api.force_authenticate(user=u)
    resp = api.patch(
        "/api/v1/auth/me/profile",
        {"email": "hacked@test.com", "role": "superadmin"},
        format="json",
    )
    assert resp.status_code == 200, resp.data
    u.refresh_from_db()
    assert u.email == "mer@test.com"
    assert u.role == "employee"


@pytest.mark.django_db
def test_me_deletion_request(api):
    u = User.objects.create_user(
        email="medel@test.com",
        password="StrongPass123!",
        full_name="Del Me",
        role="employee",
    )
    api.force_authenticate(user=u)
    resp = api.post(
        "/api/v1/auth/me/deletion-request", {"reason": "GDPR request"}, format="json"
    )
    assert resp.status_code == 201, resp.data
    assert resp.data["status"] == "pending"
    from apps.accounts.models import UserDeletionRequest

    dr = UserDeletionRequest.objects.get(user=u)
    assert dr.status == UserDeletionRequest.Status.PENDING
    assert dr.reason == "GDPR request"
    assert dr.requested_by_id == u.id
    # User NOT deleted by this request.
    assert User.objects.filter(email="medel@test.com").exists()
    from apps.audit.models import AuditLog

    assert AuditLog.objects.filter(
        action_code="user.deletion_requested", target_id=str(u.id)
    ).exists()


@pytest.mark.django_db
def test_me_deletion_request_requires_auth(api):
    resp = api.post("/api/v1/auth/me/deletion-request", {"reason": "x"}, format="json")
    assert resp.status_code == 401


@pytest.mark.django_db
def test_me_export_csv(api):
    from apps.employees.models import EmployeeProfile

    u = User.objects.create_user(
        email="mex@test.com",
        password="StrongPass123!",
        full_name="Mex User",
        role="employee",
    )
    EmployeeProfile.objects.create(user=u, city="NYC", country="US")
    api.force_authenticate(user=u)
    resp = api.get("/api/v1/auth/me/export-csv")
    assert resp.status_code == 200, resp.data
    assert "text/csv" in (resp.get("Content-Type") or "")
    assert "attachment" in (resp.get("Content-Disposition") or "")
    content = resp.content.decode()
    assert "mex@test.com" in content
    assert "Mex User" in content
    assert "employee" in content
    assert "NYC" in content
    from apps.audit.models import AuditLog

    assert AuditLog.objects.filter(
        action_code="user.exported", target_id=str(u.id)
    ).exists()


@pytest.mark.django_db
def test_me_export_csv_requires_auth(api):
    resp = api.get("/api/v1/auth/me/export-csv")
    assert resp.status_code == 401


# --- TD-fixall-001: PermissionGroup role/catalogue/atomicity/audit labels ---
# Permission-group and Subadmin management are Superadmin-only. A Subadmin
# remains denied even when a legacy direct/group grant carries the codename.
# Superadmins retain catalogue validation, atomic replacement, and audit logs.


def _group_manager_client(subadmin_factory, email="group-mgr@test.com"):
    """Subadmin whose ONLY catalogue permission is manage_permission_groups."""
    user = subadmin_factory(email, [("accounts", "manage_permission_groups")])
    client = APIClient()
    client.force_authenticate(user=user)
    return client


@pytest.mark.django_db
def test_subadmin_management_is_superadmin_only_even_with_legacy_grant(
    subadmin_factory,
):
    user = subadmin_factory(
        "subadmin-manager@test.com", [("accounts", "manage_subadmins")]
    )
    client = APIClient()
    client.force_authenticate(user=user)

    listed = client.get("/api/v1/admin/subadmins")
    invited = client.post(
        "/api/v1/admin/subadmins/invite",
        {"email": "new-subadmin@test.com", "full_name": "New Subadmin"},
        format="json",
    )
    assert listed.status_code == 403, listed.data
    assert invited.status_code == 403, invited.data


@pytest.mark.django_db
def test_permission_group_subset_denied_for_non_superadmin(subadmin_factory):
    actor_client = _group_manager_client(subadmin_factory)

    # Even a direct permission grant must not elevate this Subadmin's role.
    denied = actor_client.post(
        "/api/v1/admin/groups",
        {"name": "SubsetOk", "codenames": ["manage_permission_groups"]},
        format="json",
    )
    assert denied.status_code == 403, denied.data
    assert denied.data["code"] == "E301"

    denied_escalation = actor_client.post(
        "/api/v1/admin/groups",
        {"name": "Escalation", "codenames": ["manage_categories"]},
        format="json",
    )
    assert denied_escalation.status_code == 403, denied_escalation.data
    assert denied_escalation.data["code"] == "E301"
    from django.contrib.auth.models import Group

    assert not Group.objects.filter(name="SubsetOk").exists()
    assert not Group.objects.filter(name="Escalation").exists()


@pytest.mark.django_db
def test_permission_group_update_subset_denied_and_perms_unchanged(subadmin_factory):
    from django.contrib.auth.models import Group, Permission

    actor_client = _group_manager_client(
        subadmin_factory, email="group-mgr-update@test.com"
    )
    group = Group.objects.create(name="ExistingGroup")
    group.permissions.set(
        Permission.objects.filter(
            content_type__app_label="accounts", codename="view_users"
        )
    )
    audits_before = AuditLog.objects.filter(
        action_code="permission_group.updated", target_id=str(group.id)
    ).count()

    resp = actor_client.patch(
        f"/api/v1/admin/groups/{group.id}",
        {"codenames": ["manage_categories"]},
        format="json",
    )
    assert resp.status_code == 403, resp.data
    assert resp.data["code"] == "E301"
    group.refresh_from_db()
    assert set(group.permissions.values_list("codename", flat=True)) == {"view_users"}
    assert (
        AuditLog.objects.filter(
            action_code="permission_group.updated", target_id=str(group.id)
        ).count()
        == audits_before
    )


@pytest.mark.django_db
def test_permission_group_unknown_codename_is_400(superadmin_client):
    from django.contrib.auth.models import Group

    resp = superadmin_client.post(
        "/api/v1/admin/groups",
        {"name": "BadCodename", "codenames": ["not_a_real_codename"]},
        format="json",
    )
    assert resp.status_code == 400, resp.data
    assert "codenames" in (resp.data.get("fields") or {})
    assert not Group.objects.filter(name="BadCodename").exists()


@pytest.mark.django_db
def test_permission_group_superadmin_create_update_delete_audits(superadmin_client):
    from django.contrib.auth.models import Group

    # Superadmin bypasses the subset check for any catalogue codenames.
    created = superadmin_client.post(
        "/api/v1/admin/groups",
        {"name": "AuditedGroup", "codenames": ["view_users", "manage_categories"]},
        format="json",
    )
    assert created.status_code == 201, created.data
    gid = created.data["id"]
    group = Group.objects.get(pk=gid)
    assert set(group.permissions.values_list("codename", flat=True)) == {
        "view_users",
        "manage_categories",
    }
    assert AuditLog.objects.filter(
        action_code="permission_group.created", target_id=str(gid)
    ).exists()
    assert not AuditLog.objects.filter(
        action_code="permission_group.updated", target_id=str(gid)
    ).exists()

    # Update atomically replaces the permission set and audits .updated.
    updated = superadmin_client.patch(
        f"/api/v1/admin/groups/{gid}",
        {"name": "AuditedGroupRenamed", "codenames": ["view_employees"]},
        format="json",
    )
    assert updated.status_code == 200, updated.data
    group.refresh_from_db()
    assert group.name == "AuditedGroupRenamed"
    assert set(group.permissions.values_list("codename", flat=True)) == {
        "view_employees"
    }
    assert AuditLog.objects.filter(
        action_code="permission_group.updated", target_id=str(gid)
    ).exists()

    # Delete audits .deleted and removes the group.
    deleted = superadmin_client.delete(f"/api/v1/admin/groups/{gid}")
    assert deleted.status_code == 204, deleted.data
    assert not Group.objects.filter(pk=gid).exists()
    assert AuditLog.objects.filter(
        action_code="permission_group.deleted", target_id=str(gid)
    ).exists()


# --- TD-fixall-minors-001: role gate + audit and catalogue regressions -------
# Non-superadmin calls stop at the role gate. Superadmin rename/delete continue
# to exercise truthful audit metadata and catalogue-scoped permission lookups.


def _group_with_codenames(name, codenames):
    """Create a group with the given catalogue codenames (helper for new tests)."""
    from django.contrib.auth.models import Group, Permission

    from apps.core.permissions import PERMISSION_CATALOGUE

    group = Group.objects.create(name=name)
    group.permissions.set(
        [
            Permission.objects.get(
                content_type__app_label=PERMISSION_CATALOGUE[codename][0],
                codename=codename,
            )
            for codename in codenames
        ]
    )
    return group


def _catalogue_permission(codename):
    from django.contrib.auth.models import Permission

    from apps.core.permissions import PERMISSION_CATALOGUE

    return Permission.objects.get(
        content_type__app_label=PERMISSION_CATALOGUE[codename][0],
        codename=codename,
    )


@pytest.mark.django_db
def test_permission_group_rename_only_denied_when_actor_lacks_current_permission(
    subadmin_factory,
):
    """A legacy group-management grant does not allow a Subadmin rename."""
    actor_client = _group_manager_client(
        subadmin_factory, email="group-rename-lacks@test.com"
    )
    # Actor holds only manage_permission_groups; the group also carries view_users.
    group = _group_with_codenames("RenameProtected", ["view_users"])

    resp = actor_client.patch(
        f"/api/v1/admin/groups/{group.id}",
        {"name": "RenameShouldFail"},
        format="json",
    )
    assert resp.status_code == 403, resp.data
    assert resp.data["code"] == "E301"

    group.refresh_from_db()
    assert group.name == "RenameProtected"
    assert set(group.permissions.values_list("codename", flat=True)) == {"view_users"}
    # A denied rename must not emit an update audit.
    assert not AuditLog.objects.filter(
        action_code="permission_group.updated", target_id=str(group.id)
    ).exists()


@pytest.mark.django_db
def test_permission_group_destroy_denied_when_actor_lacks_current_permission(
    subadmin_factory,
):
    """A legacy group-management grant does not allow a Subadmin delete."""
    from django.contrib.auth.models import Group

    actor_client = _group_manager_client(
        subadmin_factory, email="group-destroy-lacks@test.com"
    )
    group = _group_with_codenames("DestroyProtected", ["view_users"])

    resp = actor_client.delete(f"/api/v1/admin/groups/{group.id}")
    assert resp.status_code == 403, resp.data
    assert resp.data["code"] == "E301"

    assert Group.objects.filter(pk=group.id).exists()
    group.refresh_from_db()
    assert set(group.permissions.values_list("codename", flat=True)) == {"view_users"}
    assert not AuditLog.objects.filter(
        action_code="permission_group.deleted", target_id=str(group.id)
    ).exists()


@pytest.mark.django_db
def test_permission_group_actor_with_full_control_can_rename_only(subadmin_factory):
    """A Subadmin cannot rename groups, even with a legacy permission grant."""
    actor_client = _group_manager_client(
        subadmin_factory, email="group-rename-full@test.com"
    )
    created = actor_client.post(
        "/api/v1/admin/groups",
        {"name": "OwnedGroup", "codenames": ["manage_permission_groups"]},
        format="json",
    )
    assert created.status_code == 403, created.data
    from django.contrib.auth.models import Group

    group = Group.objects.create(name="OwnedGroup")

    renamed = actor_client.patch(
        f"/api/v1/admin/groups/{group.id}", {"name": "OwnedGroupRenamed"}, format="json"
    )
    assert renamed.status_code == 403, renamed.data
    group.refresh_from_db()
    assert group.name == "OwnedGroup"


@pytest.mark.django_db
def test_permission_group_actor_with_full_control_can_destroy(subadmin_factory):
    """A Subadmin cannot delete groups, even with a legacy permission grant."""
    from django.contrib.auth.models import Group

    actor_client = _group_manager_client(
        subadmin_factory, email="group-destroy-full@test.com"
    )
    group = Group.objects.create(name="OwnedDeletable")

    deleted = actor_client.delete(f"/api/v1/admin/groups/{group.id}")
    assert deleted.status_code == 403, deleted.data
    assert Group.objects.filter(pk=group.id).exists()


@pytest.mark.django_db
def test_permission_group_superadmin_unaffected_by_current_permission_guard(
    superadmin_client,
):
    """MINOR-2: superadmin bypasses the current-permission guard on rename/delete."""
    from django.contrib.auth.models import Group

    group = _group_with_codenames("SuperProtected", ["view_users", "manage_categories"])

    renamed = superadmin_client.patch(
        f"/api/v1/admin/groups/{group.id}",
        {"name": "SuperRenamed"},
        format="json",
    )
    assert renamed.status_code == 200, renamed.data
    assert renamed.data["name"] == "SuperRenamed"
    assert set(renamed.data["codenames"]) == {"view_users", "manage_categories"}

    deleted = superadmin_client.delete(f"/api/v1/admin/groups/{group.id}")
    assert deleted.status_code == 204, deleted.data
    assert not Group.objects.filter(pk=group.id).exists()


@pytest.mark.django_db
def test_permission_group_rename_only_audits_actual_current_codenames(
    superadmin_client,
):
    """MINOR-3: rename-only PATCH audits the group's ACTUAL current sorted codenames."""
    group = _group_with_codenames(
        "AuditRenameGroup", ["view_users", "manage_categories"]
    )

    resp = superadmin_client.patch(
        f"/api/v1/admin/groups/{group.id}",
        {"name": "AuditRenameGroup2"},
        format="json",
    )
    assert resp.status_code == 200, resp.data

    audit = (
        AuditLog.objects.filter(
            action_code="permission_group.updated", target_id=str(group.id)
        )
        .order_by("-created_at")
        .first()
    )
    assert audit is not None
    # Regression: previously this was [] when "codenames" was absent from the payload.
    assert audit.metadata["codenames"] == ["manage_categories", "view_users"]
    assert audit.metadata["name"] == "AuditRenameGroup2"

    group.refresh_from_db()
    assert set(group.permissions.values_list("codename", flat=True)) == {
        "view_users",
        "manage_categories",
    }


@pytest.mark.django_db
def test_permission_group_update_with_codenames_audits_requested_set(
    superadmin_client,
):
    """MINOR-3: a PATCH including 'codenames' audits the REQUESTED set."""
    group = _group_with_codenames("AuditSetGroup", ["view_users"])
    requested = ["view_employees", "manage_categories"]

    resp = superadmin_client.patch(
        f"/api/v1/admin/groups/{group.id}",
        {"codenames": requested},
        format="json",
    )
    assert resp.status_code == 200, resp.data

    audit = (
        AuditLog.objects.filter(
            action_code="permission_group.updated", target_id=str(group.id)
        )
        .order_by("-created_at")
        .first()
    )
    assert audit is not None
    assert sorted(audit.metadata["codenames"]) == sorted(requested)
    # The audited set is the requested one, not the pre-update actual set.
    assert sorted(audit.metadata["codenames"]) != ["view_users"]


@pytest.mark.django_db
def test_permission_group_create_uses_catalogue_app_for_duplicate_codename(
    superadmin_client,
):
    """MINOR-4: create resolves a duplicate codename to the catalogue app's Permission."""
    from django.contrib.auth.models import Group, Permission
    from django.contrib.contenttypes.models import ContentType

    duplicate_ct = ContentType.objects.get(app_label="auth", model="group")
    duplicate = Permission.objects.create(
        codename="view_users",
        name="View users (synthetic duplicate in auth)",
        content_type=duplicate_ct,
    )
    catalogue_perm = _catalogue_permission("view_users")
    assert Permission.objects.filter(codename="view_users").count() == 2

    created = superadmin_client.post(
        "/api/v1/admin/groups",
        {"name": "DuplicateCodenameCreate", "codenames": ["view_users"]},
        format="json",
    )
    assert created.status_code == 201, created.data

    group = Group.objects.get(pk=created.data["id"])
    assigned = list(group.permissions.filter(codename="view_users"))
    assert [p.pk for p in assigned] == [catalogue_perm.pk]
    assert duplicate.pk not in {p.pk for p in assigned}
    assert created.data["codenames"] == ["view_users"]


@pytest.mark.django_db
def test_permission_group_update_uses_catalogue_app_for_duplicate_codename(
    superadmin_client,
):
    """MINOR-4: update resolves a duplicate codename to the catalogue app's Permission."""
    from django.contrib.auth.models import Group, Permission
    from django.contrib.contenttypes.models import ContentType

    duplicate_ct = ContentType.objects.get(app_label="auth", model="group")
    duplicate = Permission.objects.create(
        codename="view_users",
        name="View users (synthetic duplicate in auth)",
        content_type=duplicate_ct,
    )
    catalogue_perm = _catalogue_permission("view_users")
    assert Permission.objects.filter(codename="view_users").count() == 2

    group = Group.objects.create(name="DuplicateCodenameUpdate")
    resp = superadmin_client.patch(
        f"/api/v1/admin/groups/{group.id}",
        {"codenames": ["view_users"]},
        format="json",
    )
    assert resp.status_code == 200, resp.data

    group.refresh_from_db()
    assigned = list(group.permissions.all())
    assert [p.pk for p in assigned] == [catalogue_perm.pk]
    assert duplicate.pk not in {p.pk for p in assigned}
    assert resp.data["codenames"] == ["view_users"]
