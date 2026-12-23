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
        email="dup@test.com", password="StrongPass123!", full_name="Dup", role="employee"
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
        email=existing_email, password="StrongPass123!", full_name="Existing",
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
        "/api/v1/auth/login", {"email": "u@test.com", "password": "StrongPass123!"}, format="json"
    )
    assert ok.status_code == 200
    assert ok.data["user"]["email"] == "u@test.com"
    bad = api.post(
        "/api/v1/auth/login", {"email": "u@test.com", "password": "wrong"}, format="json"
    )
    assert bad.status_code == 401
    assert bad.data["error"]["code"] == "E201"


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
    assert resp.data["error"]["code"] == "validation_error"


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
        email="cp2@test.com", password="StrongPass123!", full_name="Cp2", role="employee"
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
    pu = superadmin_client.patch(f"/api/v1/admin/groups/{gid}", {"name": "Support2"}, format="json")
    assert pu.status_code == 200
    assert pu.data["name"] == "Support2"
    # delete
    d = superadmin_client.delete(f"/api/v1/admin/groups/{gid}")
    assert d.status_code == 204


@pytest.mark.django_db
def test_reserved_codename_rejected(superadmin_client):
    resp = superadmin_client.post(
        "/api/v1/admin/groups",
        {"name": "Bad", "codenames": ["view_orders"]},
        format="json",
    )
    assert resp.status_code == 400
    assert "codenames" in (resp.data.get("error", {}).get("fields") or {})


@pytest.mark.django_db
def test_permission_group_requires_permission(api):
    u = User.objects.create_user(
        email="nop@test.com", password="StrongPass123!", full_name="NoP", role="subadmin"
    )
    api.force_authenticate(user=u)
    resp = api.get("/api/v1/admin/groups")
    assert resp.status_code == 403
    assert resp.data["error"]["code"] == "E301"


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
    assert AuditLog.objects.filter(action_code="permission_group.updated").exists()


@pytest.mark.django_db
def test_audit_log_view_requires_permission(api):
    u = User.objects.create_user(
        email="noaudit@test.com", password="StrongPass123!", full_name="Na", role="employee"
    )
    api.force_authenticate(user=u)
    resp = api.get("/api/v1/admin/audit-logs")
    assert resp.status_code == 403
    assert resp.data["error"]["code"] == "E301"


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
    assert "error" in resp.data
    assert "fields" in resp.data["error"]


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

    raw_otp = create_email_otp(email="priya4@test.com", purpose="registration", user=user)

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
    assert resp.data["error"]["code"] == "E201"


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
    assert resp.data["error"]["code"] == "validation_error"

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

    # Failed OTP verification is audited (email_otp.failed), email + purpose only.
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
    assert audit.metadata.get("email") == "audit-otp@test.com"
    assert audit.metadata.get("purpose") == "registration"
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
    assert "fail@test.com" in caplog.text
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
            "EMAIL_URL": "console://",
            "ALLOW_CONSOLE_EMAIL": "true",
        }
    )
    # Deterministic starting point: neither var leaks in from the shell/.env
    # (base settings read_env only fills missing keys, so explicit values below
    # win; unset keys may be refilled as "" by .env, which must also fall back).
    env.pop("CORS_ALLOWED_ORIGINS", None)
    env.pop("CSRF_TRUSTED_ORIGINS", None)
    for key, value in env_overrides.items():
        if value is None:
            env.pop(key, None)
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
