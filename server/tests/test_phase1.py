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
    assert resp.status_code == 201, resp.data
    assert resp.data["user"]["role"] == "employee"
    assert User.objects.filter(email="priya@test.com").exists()
    assert User.objects.get(email="priya@test.com").employee_profile is not None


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
    assert resp.status_code == 201, resp.data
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
    assert resp.data["error"]["code"] == "E202"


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
def test_password_reset_confirm_success(api):
    import hashlib
    import secrets

    from django.utils import timezone
    from django.utils.encoding import force_bytes
    from django.utils.http import urlsafe_base64_encode

    from apps.accounts.models import PasswordResetToken

    u = User.objects.create_user(
        email="r2@test.com", password="StrongPass123!", full_name="R2", role="employee"
    )
    raw = secrets.token_urlsafe(32)
    PasswordResetToken.objects.create(
        user=u,
        token_hash=hashlib.sha256(raw.encode()).hexdigest(),
        expires_at=timezone.now() + __import__("datetime").timedelta(hours=2),
    )
    uid = urlsafe_base64_encode(force_bytes(u.id))
    resp = api.post(
        "/api/v1/auth/password-reset/confirm",
        {
            "uid": uid,
            "token": raw,
            "password": "NewStrongPass123!",
            "password2": "NewStrongPass123!",
        },
        format="json",
    )
    assert resp.status_code == 200, resp.data
    u.refresh_from_db()
    assert u.check_password("NewStrongPass123!")


@pytest.mark.django_db
def test_password_reset_invalid_token(api):
    from django.utils.encoding import force_bytes
    from django.utils.http import urlsafe_base64_encode

    u = User.objects.create_user(
        email="r3@test.com", password="StrongPass123!", full_name="R3", role="employee"
    )
    uid = urlsafe_base64_encode(force_bytes(u.id))
    resp = api.post(
        "/api/v1/auth/password-reset/confirm",
        {
            "uid": uid,
            "token": "bogus",
            "password": "NewStrongPass123!",
            "password2": "NewStrongPass123!",
        },
        format="json",
    )
    assert resp.status_code == 401
    assert resp.data["error"]["code"] == "E201"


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
