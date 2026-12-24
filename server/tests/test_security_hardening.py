import pytest
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group, Permission
from rest_framework.test import APIClient

from apps.accounts import services
from apps.audit.models import AuditLog
from apps.employers.models import EmployerProfile

User = get_user_model()
PASSWORD = "StrongPass123!"


@pytest.fixture
def api():
    return APIClient()


@pytest.fixture
def superadmin(db):
    return User.objects.create_superuser(
        email="sa-sh@twodots.test", password="DevPass123!", full_name="Super Admin"
    )


@pytest.fixture
def superadmin_client(api, superadmin):
    api.force_authenticate(user=superadmin)
    return api


def _make_user(email, *, role="employee", full_name="Test User", **extra):
    return User.objects.create_user(
        email=email, password=PASSWORD, full_name=full_name, role=role, **extra
    )


def _client(user):
    c = APIClient()
    c.force_authenticate(user=user)
    return c


def _group_with_codenames(name, codenames):
    g = Group.objects.create(name=name)
    perms = Permission.objects.filter(codename__in=codenames)
    g.permissions.set(perms)
    return g


def _assign_group_via_api(client, user, group):
    return client.patch(
        f"/api/v1/admin/users/{user.id}/groups",
        {"group_ids": [group.id]},
        format="json",
    )


def _assign_perms_via_api(client, user, perm_ids):
    return client.patch(
        f"/api/v1/admin/users/{user.id}/permissions",
        {"permission_ids": perm_ids},
        format="json",
    )


# --- 1/2/3/4/5 authz guards for groups/permissions ---


@pytest.mark.django_db
def test_non_superadmin_cannot_self_modify_groups(superadmin_client):
    # create a non-superadmin user with manage_users
    u = _make_user("selfmod@t.com")
    g = _group_with_codenames("mu", ["manage_users"])
    u.groups.add(g)
    client = _client(u)
    resp = client.patch(
        f"/api/v1/admin/users/{u.id}/groups", {"group_ids": []}, format="json"
    )
    assert resp.status_code == 403, resp.data
    assert resp.data["error"]["code"] == "permission_denied"


@pytest.mark.django_db
def test_non_superadmin_cannot_self_modify_permissions(superadmin_client):
    u = _make_user("selfmodp@t.com")
    g = _group_with_codenames("mu2", ["manage_users"])
    u.groups.add(g)
    client = _client(u)
    resp = client.patch(
        f"/api/v1/admin/users/{u.id}/permissions", {"permission_ids": []}, format="json"
    )
    assert resp.status_code == 403, resp.data
    assert resp.data["error"]["code"] == "permission_denied"


@pytest.mark.django_db
def test_non_superadmin_cannot_target_superadmin(superadmin, superadmin_client):
    u = _make_user("actor@t.com")
    g = _group_with_codenames("mu3", ["manage_users"])
    u.groups.add(g)
    client = _client(u)
    # groups
    resp = client.patch(
        f"/api/v1/admin/users/{superadmin.id}/groups", {"group_ids": []}, format="json"
    )
    assert resp.status_code == 403, resp.data
    assert resp.data["error"]["code"] == "permission_denied"
    # permissions
    resp = client.patch(
        f"/api/v1/admin/users/{superadmin.id}/permissions",
        {"permission_ids": []},
        format="json",
    )
    assert resp.status_code == 403, resp.data
    assert resp.data["error"]["code"] == "permission_denied"


@pytest.mark.django_db
def test_non_superadmin_cannot_grant_unheld_permission(superadmin_client):
    actor = _make_user("actor2@t.com")
    target = _make_user("target2@t.com")
    g = _group_with_codenames("subset", ["manage_users", "view_users"])
    actor.groups.add(g)
    client = _client(actor)
    # find permission id for a codename actor does not hold, e.g. export_user_data
    perm = Permission.objects.get(codename="export_user_data")
    resp = client.patch(
        f"/api/v1/admin/users/{target.id}/permissions",
        {"permission_ids": [perm.id]},
        format="json",
    )
    assert resp.status_code == 403, resp.data
    assert resp.data["error"]["code"] == "permission_denied"


@pytest.mark.django_db
def test_non_superadmin_cannot_grant_via_group_exceeding_actor(superadmin_client):
    actor = _make_user("actor3@t.com")
    target = _make_user("target3@t.com")
    actor_g = _group_with_codenames("subset2", ["manage_users", "view_users"])
    actor.groups.add(actor_g)
    # create a group with more perms than actor holds
    big_group = _group_with_codenames(
        "big", ["manage_users", "view_users", "export_user_data"]
    )
    # assign via groups endpoint using big_group id
    client = _client(actor)
    resp = client.patch(
        f"/api/v1/admin/users/{target.id}/groups",
        {"group_ids": [big_group.id]},
        format="json",
    )
    assert resp.status_code == 403, resp.data
    assert resp.data["error"]["code"] == "permission_denied"


@pytest.mark.django_db
def test_non_superadmin_can_assign_subset(superadmin_client):
    actor = _make_user("actor4@t.com")
    target = _make_user("target4@t.com")
    actor_g = _group_with_codenames("subset3", ["manage_users", "view_users"])
    actor.groups.add(actor_g)
    client = _client(actor)
    perm = Permission.objects.get(codename="view_users")
    AuditLog.objects.count()
    resp = client.patch(
        f"/api/v1/admin/users/{target.id}/permissions",
        {"permission_ids": [perm.id]},
        format="json",
    )
    assert resp.status_code == 200, resp.data
    assert AuditLog.objects.filter(action_code="user.permissions_assigned").exists()


@pytest.mark.django_db
def test_superadmin_can_assign_any(superadmin_client):
    target = _make_user("target5@t.com")
    perm = Permission.objects.get(codename="export_user_data")
    resp = superadmin_client.patch(
        f"/api/v1/admin/users/{target.id}/permissions",
        {"permission_ids": [perm.id]},
        format="json",
    )
    assert resp.status_code == 200, resp.data
    # self assignment smoke
    sa = User.objects.get(email="sa-sh@twodots.test")
    resp2 = superadmin_client.patch(
        f"/api/v1/admin/users/{sa.id}/groups",
        {"group_ids": []},
        format="json",
    )
    assert resp2.status_code == 200, resp2.data


# --- 6 execute_due_deletions PROTECT ---


@pytest.mark.django_db
def test_execute_due_deletions_nulls_created_by(superadmin_client):
    from datetime import timedelta

    from django.utils import timezone

    from apps.accounts.models import SubadminProfile

    creator = _make_user("creator@t.com", role="subadmin")
    created = _make_user("created@t.com", role="subadmin")
    # subadmin profile created_by = creator
    sp = SubadminProfile.objects.create(user=created, created_by=creator)
    assert sp.created_by_id == creator.id

    creator.deletion_scheduled_at = timezone.now() - timedelta(days=1)
    creator.save(update_fields=["deletion_scheduled_at"])

    count = services.execute_due_deletions(now=timezone.now())
    assert count >= 1
    sp.refresh_from_db()
    assert sp.created_by is None
    assert AuditLog.objects.filter(action_code="user.deletion_completed").exists()


# --- 7 superadmin self-deletion guard ---


@pytest.mark.django_db
def test_superadmin_self_deletion_guarded(superadmin_client, monkeypatch):
    sent = []

    def fake_send(*, email, otp, purpose):
        sent.append(otp)

    monkeypatch.setattr(services, "send_otp_email", fake_send)
    sa = User.objects.get(email="sa-sh@twodots.test")
    resp = superadmin_client.post(
        "/api/v1/auth/me/deletion-request", {"reason": "x"}, format="json"
    )
    # request_own_deletion is called inside MeDeletionRequestView? check
    assert resp.status_code in (403,), resp.data
    assert resp.data["error"]["code"] == "permission_denied"
    from apps.accounts.models import EmailOTP, UserDeletionRequest

    assert not UserDeletionRequest.objects.filter(user=sa).exists()
    assert not EmailOTP.objects.filter(user=sa, purpose="account_deletion").exists()


# --- 8 UserActivityView authz + pagination ---


@pytest.mark.django_db
def test_user_activity_requires_view_audit_logs(superadmin_client):
    u = _make_user("actuser@t.com")
    # caller with only view_users
    g = _group_with_codenames("vu", ["view_users"])
    caller = _make_user("caller@t.com")
    caller.groups.add(g)
    client = _client(caller)
    resp = client.get(f"/api/v1/admin/users/{u.id}/activity")
    assert resp.status_code == 403, resp.data


@pytest.mark.django_db
def test_user_activity_with_audit_logs(superadmin_client):
    u = _make_user("actuser2@t.com")
    g = _group_with_codenames("val", ["view_audit_logs"])
    caller = _make_user("caller2@t.com")
    caller.groups.add(g)
    client = _client(caller)
    # create an audit log by actor u? Use superadmin to record? Just count
    resp = client.get(f"/api/v1/admin/users/{u.id}/activity")
    assert resp.status_code == 200, resp.data
    assert "count" in resp.data and "results" in resp.data


@pytest.mark.django_db
def test_user_activity_pagination_invalid(superadmin_client):
    u = _make_user("actuser3@t.com")
    for qs in ["page=abc", "page=0", "page_size=0"]:
        resp = superadmin_client.get(f"/api/v1/admin/users/{u.id}/activity?{qs}")
        assert resp.status_code == 400, (qs, resp.data)
        assert resp.data["error"]["code"] == "validation_error"


@pytest.mark.django_db
def test_audit_logs_pagination_invalid(superadmin_client):
    for qs in ["page=abc", "page=0", "page_size=0"]:
        resp = superadmin_client.get(f"/api/v1/admin/audit-logs?{qs}")
        assert resp.status_code == 400, (qs, resp.data)
        assert resp.data["error"]["code"] == "validation_error"


@pytest.mark.django_db
def test_pagination_clamp(superadmin_client):
    u = _make_user("actuser4@t.com")
    resp = superadmin_client.get(f"/api/v1/admin/users/{u.id}/activity?page_size=51")
    assert resp.status_code == 200, resp.data
    # page_size=50 accepted
    resp2 = superadmin_client.get(f"/api/v1/admin/users/{u.id}/activity?page_size=50")
    assert resp2.status_code == 200, resp2.data


# --- 9 employer profile PATCH ---


@pytest.mark.django_db
def test_employer_profile_patch(superadmin_client):
    u = _make_user("emp@t.com", role="employer", full_name="Emp")
    EmployerProfile.objects.create(user=u, company_name="Co")
    client = _client(u)
    resp = client.patch(
        "/api/v1/auth/me/profile",
        {"contact_email": "new@co.com", "phone_profile": "999"},
        format="json",
    )
    assert resp.status_code == 200, resp.data
    g = client.get("/api/v1/auth/me/profile")
    assert g.status_code == 200
    assert g.data["contact_email"] == "new@co.com"
    assert g.data["phone_profile"] == "999"


# --- 10 OTP verify atomicity smoke ---


@pytest.mark.django_db
def test_otp_verify_once(monkeypatch):
    from rest_framework.test import APIClient

    from apps.accounts.models import EmailOTP

    sent = []

    def fake_send(*, email, otp, purpose):
        sent.append({"email": email, "otp": otp, "purpose": purpose})

    monkeypatch.setattr(services, "send_otp_email", fake_send)
    state = {"n": 300000}

    def fake_gen():
        state["n"] += 1
        return str(state["n"])

    monkeypatch.setattr(services, "generate_otp", fake_gen)

    u = _make_user("otpuser@t.com")
    services.request_own_deletion(user=u, reason="x")
    assert sent, "OTP email not sent"
    code = sent[0]["otp"]

    c = APIClient()
    resp1 = c.post(
        "/api/v1/auth/otp/verify",
        {"email": u.email, "otp": code, "purpose": "account_deletion"},
        format="json",
    )
    assert resp1.status_code == 200, resp1.data

    resp2 = c.post(
        "/api/v1/auth/otp/verify",
        {"email": u.email, "otp": code, "purpose": "account_deletion"},
        format="json",
    )
    assert resp2.status_code in (400, 404), resp2.data

    otp_obj = EmailOTP.objects.filter(user=u, purpose="account_deletion").first()
    assert otp_obj is not None
    assert otp_obj.used_at is not None
