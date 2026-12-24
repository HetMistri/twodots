from datetime import timedelta

import pytest
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group, Permission
from django.utils import timezone
from django.utils.dateparse import parse_datetime
from rest_framework.test import APIClient

from apps.accounts import services, tasks
from apps.accounts.models import EmailOTP, UserDeletionRequest
from apps.audit.models import AuditLog
from apps.core.permissions import PERMISSION_CATALOGUE
from apps.employees.models import EmployeeProfile
from apps.employers.models import EmployerProfile

User = get_user_model()
PASSWORD = "StrongPass123!"
DELETION_REQUEST_URL = "/api/v1/auth/me/deletion-request"
DELETION_CANCEL_URL = "/api/v1/auth/me/deletion-request/cancel"
DELETION_STATUS_URL = "/api/v1/auth/me/deletion-status"
OTP_VERIFY_URL = "/api/v1/auth/otp/verify"


@pytest.fixture
def api():
    return APIClient()


@pytest.fixture
def superadmin_client(db):
    admin = User.objects.create_superuser(
        email="sa-del@twodots.test", password="DevPass123!", full_name="Super Admin"
    )
    client = APIClient()
    client.force_authenticate(user=admin)
    return client


@pytest.fixture
def sent_otps(monkeypatch):
    sent = []

    def fake_send_otp_email(*, email, otp, purpose):
        sent.append({"email": email, "otp": otp, "purpose": purpose})

    monkeypatch.setattr(services, "send_otp_email", fake_send_otp_email)
    return sent


@pytest.fixture
def deterministic_otps(monkeypatch):
    state = {"n": 111110}

    def fake_generate_otp():
        state["n"] += 1
        return str(state["n"])

    monkeypatch.setattr(services, "generate_otp", fake_generate_otp)


def _make_user(email, *, role="employee", full_name="Test User", **extra):
    return User.objects.create_user(
        email=email, password=PASSWORD, full_name=full_name, role=role, **extra
    )


def _auth_client(user):
    client = APIClient()
    client.force_authenticate(user=user)
    return client


def _verify_otp(*, email, otp, purpose="account_deletion"):
    client = APIClient()
    return client.post(
        OTP_VERIFY_URL,
        {"email": email, "otp": otp, "purpose": purpose},
        format="json",
    )


def _request_deletion(client, reason):
    return client.post(DELETION_REQUEST_URL, {"reason": reason}, format="json")


def _assert_generic_otp_failure(resp):
    assert resp.status_code == 400
    assert resp.data == {
        "error": {
            "code": "validation_error",
            "message": "Invalid or expired verification code.",
        }
    }


@pytest.mark.django_db
def test_deletion_request_creates_pending_request_otp_and_audit(
    api, sent_otps, deterministic_otps
):
    user = _make_user("delreq@test.com", full_name="Delete Me")
    client = _auth_client(user)

    resp = _request_deletion(client, "Moving abroad")

    assert resp.status_code == 201, resp.data
    assert resp.data["status"] == "pending"
    assert "detail" in resp.data
    assert UserDeletionRequest.objects.filter(user=user).count() == 1
    deletion_request = UserDeletionRequest.objects.get(user=user)
    assert deletion_request.status == UserDeletionRequest.Status.PENDING
    assert deletion_request.reason == "Moving abroad"
    assert deletion_request.requested_by_id == user.id
    assert deletion_request.processed_at is None

    otp_records = EmailOTP.objects.filter(
        email=user.email,
        purpose=EmailOTP.Purpose.ACCOUNT_DELETION,
        used_at__isnull=True,
    )
    assert otp_records.count() == 1
    assert otp_records.get().user_id == user.id
    assert len(sent_otps) == 1
    assert sent_otps[0]["email"] == user.email
    assert sent_otps[0]["purpose"] == EmailOTP.Purpose.ACCOUNT_DELETION
    raw_otp = sent_otps[0]["otp"]
    assert raw_otp == "111111"
    assert raw_otp not in resp.content.decode()

    audit = AuditLog.objects.get(
        action_code="user.deletion_requested", target_id=str(user.id)
    )
    assert audit.actor_id == user.id
    assert audit.metadata == {"deletion_request_id": deletion_request.id}
    assert raw_otp not in str(audit.metadata)

    user.refresh_from_db()
    assert user.is_active is True
    assert user.deletion_scheduled_at is None
    assert user.deletion_reason == ""
    assert client.get("/api/v1/auth/me").status_code == 200


@pytest.mark.django_db
def test_otp_verify_wrong_code_does_not_schedule(api, sent_otps, deterministic_otps):
    user = _make_user("wrongotp@test.com")
    client = _auth_client(user)
    assert _request_deletion(client, "Cleanup").status_code == 201
    raw_otp = sent_otps[0]["otp"]
    wrong_otp = "000000" if raw_otp != "000000" else "111111"

    resp = _verify_otp(email=user.email, otp=wrong_otp)

    _assert_generic_otp_failure(resp)
    user.refresh_from_db()
    assert user.deletion_scheduled_at is None
    assert user.deletion_reason == ""
    deletion_request = UserDeletionRequest.objects.get(user=user)
    assert deletion_request.status == UserDeletionRequest.Status.PENDING
    assert not AuditLog.objects.filter(action_code="user.deletion_scheduled").exists()
    otp_record = EmailOTP.objects.get(
        email=user.email, purpose=EmailOTP.Purpose.ACCOUNT_DELETION
    )
    assert otp_record.used_at is None
    assert otp_record.attempts == 1


@pytest.mark.django_db
def test_otp_verify_valid_schedules_31_day_grace(api, sent_otps, deterministic_otps):
    user = _make_user("scheduled@test.com")
    client = _auth_client(user)
    assert _request_deletion(client, "Relocate").status_code == 201
    raw_otp = sent_otps[0]["otp"]
    before = timezone.now()

    resp = _verify_otp(email=user.email, otp=raw_otp)

    after = timezone.now()
    assert resp.status_code == 200, resp.data
    assert "scheduled" in resp.data["detail"].lower()
    assert raw_otp not in resp.content.decode()

    user.refresh_from_db()
    assert services.DELETION_GRACE_DAYS == 31
    assert user.deletion_scheduled_at is not None
    earliest = before + timedelta(days=services.DELETION_GRACE_DAYS)
    latest = after + timedelta(days=services.DELETION_GRACE_DAYS)
    assert earliest <= user.deletion_scheduled_at <= latest
    assert user.deletion_reason == "Relocate"
    assert user.is_active is True
    assert user.check_password(PASSWORD)

    deletion_request = UserDeletionRequest.objects.get(user=user)
    assert deletion_request.status == UserDeletionRequest.Status.SCHEDULED
    assert deletion_request.processed_at is not None
    assert deletion_request.processed_by_id == user.id

    otp_record = EmailOTP.objects.get(
        email=user.email, purpose=EmailOTP.Purpose.ACCOUNT_DELETION
    )
    assert otp_record.used_at is not None

    audit = AuditLog.objects.get(
        action_code="user.deletion_scheduled", target_id=str(user.id)
    )
    assert audit.actor_id == user.id
    assert audit.metadata["deletion_request_id"] == deletion_request.id
    assert "deletion_scheduled_at" in audit.metadata
    all_audit_metadata = str(list(AuditLog.objects.values_list("metadata", flat=True)))
    assert raw_otp not in all_audit_metadata

    login = APIClient().post(
        "/api/v1/auth/login",
        {"email": user.email, "password": PASSWORD},
        format="json",
    )
    assert login.status_code == 200


@pytest.mark.django_db
def test_deletion_request_rejected_when_already_scheduled(
    sent_otps, deterministic_otps
):
    user = _make_user("alreadysched@test.com")
    client = _auth_client(user)
    assert _request_deletion(client, "First").status_code == 201
    verify = _verify_otp(email=user.email, otp=sent_otps[0]["otp"])
    assert verify.status_code == 200, verify.data
    user.refresh_from_db()
    scheduled_at = user.deletion_scheduled_at
    otp_count = EmailOTP.objects.count()

    resp = _request_deletion(client, "Again")

    assert resp.status_code == 400
    assert resp.data["error"]["code"] == "validation_error"
    assert "already scheduled" in resp.data["error"]["message"]
    assert UserDeletionRequest.objects.filter(user=user).count() == 1
    deletion_request = UserDeletionRequest.objects.get(user=user)
    assert deletion_request.status == UserDeletionRequest.Status.SCHEDULED
    assert EmailOTP.objects.count() == otp_count
    assert len(sent_otps) == 1
    user.refresh_from_db()
    assert user.deletion_scheduled_at == scheduled_at


@pytest.mark.django_db
def test_pending_rerequest_supersedes_previous_and_issues_new_otp(
    sent_otps, deterministic_otps
):
    user = _make_user("rereq@test.com")
    client = _auth_client(user)
    assert _request_deletion(client, "first").status_code == 201
    first_request = UserDeletionRequest.objects.get(user=user)
    old_otp = sent_otps[0]["otp"]
    assert old_otp == "111111"

    second = _request_deletion(client, "second")

    assert second.status_code == 201, second.data
    assert second.data["status"] == "pending"
    assert len(sent_otps) == 2
    assert sent_otps[1]["otp"] == "111112"
    assert old_otp != sent_otps[1]["otp"]

    first_request.refresh_from_db()
    assert first_request.status == UserDeletionRequest.Status.CANCELLED
    assert first_request.processed_at is not None
    assert first_request.processed_by_id == user.id
    new_request = (
        UserDeletionRequest.objects.filter(user=user).exclude(id=first_request.id).get()
    )
    assert new_request.status == UserDeletionRequest.Status.PENDING
    assert new_request.reason == "second"

    otp_records = list(
        EmailOTP.objects.filter(
            email=user.email, purpose=EmailOTP.Purpose.ACCOUNT_DELETION
        ).order_by("id")
    )
    assert len(otp_records) == 2
    old_record, new_record = otp_records
    assert old_record.used_at is not None
    assert new_record.used_at is None
    assert new_record.user_id == user.id

    old_attempt = _verify_otp(email=user.email, otp=old_otp)
    _assert_generic_otp_failure(old_attempt)
    user.refresh_from_db()
    assert user.deletion_scheduled_at is None
    new_record.refresh_from_db()
    assert new_record.attempts == 1
    assert new_record.used_at is None

    ok = _verify_otp(email=user.email, otp=sent_otps[1]["otp"])
    assert ok.status_code == 200, ok.data
    user.refresh_from_db()
    assert user.deletion_scheduled_at is not None
    assert user.deletion_reason == "second"
    new_request.refresh_from_db()
    assert new_request.status == UserDeletionRequest.Status.SCHEDULED


@pytest.mark.django_db
def test_deletion_status_transitions_none_pending_scheduled_cancelled(
    sent_otps, deterministic_otps
):
    user = _make_user("status@test.com")
    client = _auth_client(user)
    expected_keys = {
        "status",
        "scheduled",
        "deletion_scheduled_at",
        "deletion_reason",
        "days_remaining",
        "can_cancel",
    }

    none_resp = client.get(DELETION_STATUS_URL)
    assert none_resp.status_code == 200, none_resp.data
    assert set(none_resp.data.keys()) == expected_keys
    assert none_resp.data == {
        "status": "none",
        "scheduled": False,
        "deletion_scheduled_at": None,
        "deletion_reason": "",
        "days_remaining": None,
        "can_cancel": False,
    }

    assert _request_deletion(client, "Pending reason").status_code == 201
    pending_resp = client.get(DELETION_STATUS_URL)
    assert pending_resp.status_code == 200
    assert set(pending_resp.data.keys()) == expected_keys
    assert pending_resp.data["status"] == "pending"
    assert pending_resp.data["scheduled"] is False
    assert pending_resp.data["deletion_scheduled_at"] is None
    assert pending_resp.data["deletion_reason"] == "Pending reason"
    assert pending_resp.data["days_remaining"] is None
    assert pending_resp.data["can_cancel"] is True

    verify = _verify_otp(email=user.email, otp=sent_otps[0]["otp"])
    assert verify.status_code == 200, verify.data
    user.refresh_from_db()
    scheduled_resp = _auth_client(user).get(DELETION_STATUS_URL)
    assert scheduled_resp.status_code == 200
    assert set(scheduled_resp.data.keys()) == expected_keys
    assert scheduled_resp.data["status"] == "scheduled"
    assert scheduled_resp.data["scheduled"] is True
    assert scheduled_resp.data["deletion_scheduled_at"] is not None
    assert scheduled_resp.data["deletion_reason"] == "Pending reason"
    assert 30 <= scheduled_resp.data["days_remaining"] <= 31
    assert scheduled_resp.data["can_cancel"] is True

    cancel = _auth_client(user).post(DELETION_CANCEL_URL, {}, format="json")
    assert cancel.status_code == 200
    assert cancel.data["status"] == "none"
    after = _auth_client(User.objects.get(pk=user.pk)).get(DELETION_STATUS_URL)
    assert after.status_code == 200
    assert after.data == {
        "status": "none",
        "scheduled": False,
        "deletion_scheduled_at": None,
        "deletion_reason": "",
        "days_remaining": None,
        "can_cancel": False,
    }


@pytest.mark.django_db
def test_cancel_scheduled_deletion_clears_fields_cancels_request_and_audits(
    sent_otps, deterministic_otps
):
    user = _make_user("cancel@test.com")
    client = _auth_client(user)
    assert _request_deletion(client, "Leaving").status_code == 201
    verify = _verify_otp(email=user.email, otp=sent_otps[0]["otp"])
    assert verify.status_code == 200, verify.data
    deletion_request = UserDeletionRequest.objects.get(user=user)

    resp = _auth_client(user).post(
        DELETION_CANCEL_URL, {"reason": "Changed mind"}, format="json"
    )

    assert resp.status_code == 200, resp.data
    assert resp.data["status"] == "none"
    assert resp.data["scheduled"] is False
    assert resp.data["deletion_scheduled_at"] is None
    assert resp.data["deletion_reason"] == ""
    assert resp.data["days_remaining"] is None
    assert resp.data["can_cancel"] is False
    user.refresh_from_db()
    assert user.deletion_scheduled_at is None
    assert user.deletion_reason == ""
    assert user.is_active is True
    deletion_request.refresh_from_db()
    assert deletion_request.status == UserDeletionRequest.Status.CANCELLED
    assert deletion_request.processed_at is not None
    assert deletion_request.processed_by_id == user.id

    audit = AuditLog.objects.get(
        action_code="user.deletion_cancelled", target_id=str(user.id)
    )
    assert audit.actor_id == user.id
    assert audit.metadata == {
        "deletion_request_ids": [deletion_request.id],
        "reason": "Changed mind",
    }

    second = _auth_client(user).post(DELETION_CANCEL_URL, {}, format="json")
    assert second.status_code == 400
    assert second.data["error"]["code"] == "validation_error"
    assert AuditLog.objects.filter(action_code="user.deletion_cancelled").count() == 1


@pytest.mark.django_db
def test_cancel_pending_deletion_and_old_otp_cannot_schedule(
    sent_otps, deterministic_otps
):
    user = _make_user("cancelpending@test.com")
    client = _auth_client(user)
    assert _request_deletion(client, "Wait").status_code == 201
    raw_otp = sent_otps[0]["otp"]
    deletion_request = UserDeletionRequest.objects.get(user=user)
    user.refresh_from_db()

    resp = _auth_client(user).post(DELETION_CANCEL_URL, {}, format="json")

    assert resp.status_code == 200, resp.data
    assert resp.data["status"] == "none"
    deletion_request.refresh_from_db()
    assert deletion_request.status == UserDeletionRequest.Status.CANCELLED
    assert AuditLog.objects.filter(
        action_code="user.deletion_cancelled", target_id=str(user.id)
    ).exists()
    user.refresh_from_db()
    assert user.deletion_scheduled_at is None
    assert user.deletion_reason == ""

    verify = _verify_otp(email=user.email, otp=raw_otp)
    _assert_generic_otp_failure(verify)
    user.refresh_from_db()
    assert user.deletion_scheduled_at is None
    assert not AuditLog.objects.filter(action_code="user.deletion_scheduled").exists()


@pytest.mark.django_db
def test_account_deletion_otp_without_pending_request_rejected(deterministic_otps):
    user = _make_user("nopending@test.com")
    raw_otp = services.create_email_otp(
        email=user.email, purpose=EmailOTP.Purpose.ACCOUNT_DELETION, user=user
    )
    assert raw_otp == "111111"

    resp = _verify_otp(email=user.email, otp=raw_otp)

    _assert_generic_otp_failure(resp)
    user.refresh_from_db()
    assert user.deletion_scheduled_at is None
    assert user.deletion_reason == ""
    assert not UserDeletionRequest.objects.filter(user=user).exists()
    assert not AuditLog.objects.filter(action_code="user.deletion_scheduled").exists()
    record = EmailOTP.objects.get(
        email=user.email, purpose=EmailOTP.Purpose.ACCOUNT_DELETION
    )
    assert record.used_at is not None


@pytest.mark.django_db
def test_deletion_otp_cannot_schedule_another_user(sent_otps, deterministic_otps):
    user_a = _make_user("a-del@test.com", full_name="A")
    user_b = _make_user("b-del@test.com", full_name="B")
    client_a = _auth_client(user_a)
    client_b = _auth_client(user_b)
    assert _request_deletion(client_a, "A leaves").status_code == 201
    assert _request_deletion(client_b, "B leaves").status_code == 201
    otp_a = sent_otps[0]["otp"]
    otp_b = sent_otps[1]["otp"]
    assert otp_a != otp_b

    # A's OTP paired with B's email does not schedule either user.
    misuse = _verify_otp(email=user_b.email, otp=otp_a)
    _assert_generic_otp_failure(misuse)
    user_a.refresh_from_db()
    user_b.refresh_from_db()
    assert user_a.deletion_scheduled_at is None
    assert user_b.deletion_scheduled_at is None
    request_b = UserDeletionRequest.objects.get(user=user_b)
    assert request_b.status == UserDeletionRequest.Status.PENDING
    record_b = EmailOTP.objects.get(
        email=user_b.email, purpose=EmailOTP.Purpose.ACCOUNT_DELETION
    )
    assert record_b.attempts == 1
    assert record_b.used_at is None

    # A's OTP for A's own email schedules only A; B stays pending and untouched.
    ok = _verify_otp(email=user_a.email, otp=otp_a)
    assert ok.status_code == 200, ok.data
    user_a.refresh_from_db()
    user_b.refresh_from_db()
    assert user_a.deletion_scheduled_at is not None
    assert user_a.deletion_reason == "A leaves"
    assert user_b.deletion_scheduled_at is None
    assert user_b.deletion_reason == ""
    request_b.refresh_from_db()
    assert request_b.status == UserDeletionRequest.Status.PENDING
    assert UserDeletionRequest.objects.filter(user=user_a).count() == 1
    assert (
        UserDeletionRequest.objects.get(user=user_a).status
        == UserDeletionRequest.Status.SCHEDULED
    )
    record_b.refresh_from_db()
    assert record_b.used_at is None


@pytest.mark.django_db
def test_wrong_purpose_otp_cannot_schedule_deletion(sent_otps, deterministic_otps):
    user = _make_user("wrongpurpose@test.com")
    client = _auth_client(user)
    assert _request_deletion(client, "Leaving").status_code == 201
    registration_otp = services.create_email_otp(
        email=user.email, purpose=EmailOTP.Purpose.REGISTRATION, user=user
    )
    assert registration_otp == "111112"

    resp = _verify_otp(
        email=user.email, otp=registration_otp, purpose="account_deletion"
    )

    _assert_generic_otp_failure(resp)
    user.refresh_from_db()
    assert user.deletion_scheduled_at is None
    assert UserDeletionRequest.objects.get(user=user).status == (
        UserDeletionRequest.Status.PENDING
    )
    assert not AuditLog.objects.filter(action_code="user.deletion_scheduled").exists()


@pytest.mark.django_db
def test_execute_due_deletions_only_deletes_due_users_and_audits():
    now = timezone.now()
    due_employee = _make_user("due-emp@test.com", role="employee")
    due_employee_id = due_employee.id
    EmployeeProfile.objects.create(user=due_employee, headline="Old")
    due_employee.deletion_scheduled_at = now - timedelta(seconds=1)
    due_employee.deletion_reason = "grace elapsed"
    due_employee.save(update_fields=["deletion_scheduled_at", "deletion_reason"])
    due_request = UserDeletionRequest.objects.create(
        user=due_employee,
        requested_by=due_employee,
        status=UserDeletionRequest.Status.SCHEDULED,
        reason="grace elapsed",
    )
    boundary_due = _make_user("boundary-due@test.com", role="employer")
    boundary_due_id = boundary_due.id
    EmployerProfile.objects.create(user=boundary_due, company_name="Boundary Co")
    boundary_due.deletion_scheduled_at = now
    boundary_due.save(update_fields=["deletion_scheduled_at"])
    future = _make_user("future-del@test.com")
    future_id = future.id
    future_scheduled_at = now + timedelta(seconds=1)
    future.deletion_scheduled_at = future_scheduled_at
    future.save(update_fields=["deletion_scheduled_at"])
    cancelled = _make_user("cancelled-del@test.com")
    cancelled_id = cancelled.id
    UserDeletionRequest.objects.create(
        user=cancelled,
        requested_by=cancelled,
        status=UserDeletionRequest.Status.CANCELLED,
        reason="never",
    )

    count = services.execute_due_deletions(now=now)

    assert count == 2
    assert not User.objects.filter(pk__in=[due_employee_id, boundary_due_id]).exists()
    assert not EmployeeProfile.objects.filter(user_id=due_employee_id).exists()
    assert not EmployerProfile.objects.filter(user_id=boundary_due_id).exists()
    assert not UserDeletionRequest.objects.filter(pk=due_request.id).exists()
    assert User.objects.filter(pk__in=[future_id, cancelled_id]).count() == 2
    future.refresh_from_db()
    cancelled.refresh_from_db()
    assert future.deletion_scheduled_at == future_scheduled_at
    assert cancelled.deletion_scheduled_at is None

    completed = AuditLog.objects.filter(action_code="user.deletion_completed")
    assert completed.count() == 2
    assert set(completed.values_list("target_id", flat=True)) == {
        str(due_employee_id),
        str(boundary_due_id),
    }
    for audit in completed:
        assert audit.actor_id is None
        assert set(audit.metadata.keys()) == {"deletion_scheduled_at", "deleted_at"}
        assert audit.metadata["deleted_at"] == now.isoformat()

    assert services.execute_due_deletions(now=now) == 0
    assert AuditLog.objects.filter(action_code="user.deletion_completed").count() == 2


@pytest.mark.django_db
def test_cancelled_user_is_not_deleted_after_original_schedule(
    sent_otps, deterministic_otps
):
    user = _make_user("cancelledflow@test.com")
    client = _auth_client(user)
    assert _request_deletion(client, "Leaving").status_code == 201
    verify = _verify_otp(email=user.email, otp=sent_otps[0]["otp"])
    assert verify.status_code == 200, verify.data
    user.refresh_from_db()
    original_schedule = user.deletion_scheduled_at
    assert original_schedule is not None
    cancel = _auth_client(user).post(DELETION_CANCEL_URL, {}, format="json")
    assert cancel.status_code == 200

    count = services.execute_due_deletions(now=original_schedule + timedelta(seconds=1))

    assert count == 0
    assert User.objects.filter(pk=user.pk).exists()
    user.refresh_from_db()
    assert user.deleted_at is None
    assert not AuditLog.objects.filter(action_code="user.deletion_completed").exists()


@pytest.mark.django_db
def test_execute_due_deletions_respects_exact_schedule_boundary_end_to_end(
    sent_otps, deterministic_otps
):
    user = _make_user("grace@test.com")
    user_id = user.id
    client = _auth_client(user)
    assert _request_deletion(client, "grace").status_code == 201
    verify = _verify_otp(email=user.email, otp=sent_otps[0]["otp"])
    assert verify.status_code == 200, verify.data
    user.refresh_from_db()
    scheduled_at = user.deletion_scheduled_at
    assert scheduled_at is not None

    assert services.execute_due_deletions(now=scheduled_at - timedelta(seconds=1)) == 0
    assert User.objects.filter(pk=user_id).exists()
    assert services.execute_due_deletions(now=scheduled_at) == 1
    assert not User.objects.filter(pk=user_id).exists()
    audit = AuditLog.objects.get(
        action_code="user.deletion_completed", target_id=str(user_id)
    )
    assert audit.actor_id is None


@pytest.mark.django_db
def test_process_scheduled_deletions_task_executes_due_deletions():
    now = timezone.now()
    due_one = _make_user("task-due1@test.com")
    due_one_id = due_one.id
    due_one.deletion_scheduled_at = now - timedelta(seconds=1)
    due_one.save(update_fields=["deletion_scheduled_at"])
    future = _make_user("task-future@test.com")
    future_id = future.id
    future.deletion_scheduled_at = now + timedelta(days=1)
    future.save(update_fields=["deletion_scheduled_at"])

    assert tasks.process_scheduled_deletions() == 1
    assert not User.objects.filter(pk=due_one_id).exists()
    assert User.objects.filter(pk=future_id).exists()

    due_two = _make_user("task-due2@test.com")
    due_two_id = due_two.id
    due_two.deletion_scheduled_at = now - timedelta(seconds=1)
    due_two.save(update_fields=["deletion_scheduled_at"])
    eager_result = tasks.process_scheduled_deletions.delay()
    assert eager_result.get() == 1
    assert not User.objects.filter(pk=due_two_id).exists()
    assert User.objects.filter(pk=future_id).exists()
    assert tasks.process_scheduled_deletions() == 0


def test_celery_beat_schedule_includes_scheduled_deletions():
    from server.celery import app

    entry = app.conf.beat_schedule.get("accounts-process-scheduled-deletions")
    assert entry is not None
    assert entry["task"] == "apps.accounts.tasks.process_scheduled_deletions"


@pytest.mark.django_db
def test_admin_user_detail_includes_additive_fields_and_preserves_existing(
    superadmin_client,
):
    user = _make_user("admindetail@test.com", full_name="Detail Emp", phone="555-0100")
    EmployeeProfile.objects.create(
        user=user,
        headline="Engineer",
        summary="Builds",
        city="Pune",
        country="IN",
        experience_months=24,
        expected_salary_paise=1000000,
        job_status="open",
    )
    group = Group.objects.create(name="Detail Group")
    user.groups.add(group)
    permission = Permission.objects.get(codename="view_users")
    user.user_permissions.add(permission)
    scheduled_at = timezone.now() + timedelta(days=31)
    user.deletion_scheduled_at = scheduled_at
    user.deletion_reason = "Scheduled reason"
    user.save(update_fields=["deletion_scheduled_at", "deletion_reason"])

    resp = superadmin_client.get(f"/api/v1/admin/users/{user.id}")

    assert resp.status_code == 200, resp.data
    data = resp.data
    assert data["id"] == user.id
    assert data["email"] == "admindetail@test.com"
    assert data["full_name"] == "Detail Emp"
    assert data["phone"] == "555-0100"
    assert data["role"] == "employee"
    assert data["is_active"] is True
    assert data["date_joined"] is not None
    assert "last_login" in data
    assert data["headline"] == "Engineer"
    assert data["summary"] == "Builds"
    assert data["city"] == "Pune"
    assert data["country"] == "IN"
    assert data["experience_months"] == 24
    assert data["expected_salary_paise"] == 1000000
    assert data["job_status"] == "open"
    assert data["group_ids"] == [group.id]
    assert data["direct_permission_ids"] == [permission.id]
    assert data["deletion_reason"] == "Scheduled reason"
    assert parse_datetime(data["deletion_scheduled_at"]) == scheduled_at

    permissions = data["available_permissions"]
    assert isinstance(permissions, list)
    assert permissions
    codenames = [entry["codename"] for entry in permissions]
    assert codenames == sorted(codenames)
    for entry in permissions:
        assert set(entry.keys()) == {"id", "codename", "description"}
        assert isinstance(entry["id"], int)
        assert entry["description"]
    by_codename = {entry["codename"]: entry for entry in permissions}
    assert by_codename["view_users"]["id"] == permission.id
    assert by_codename["view_users"]["description"] == (
        PERMISSION_CATALOGUE["view_users"][1]
    )
    assert "password" not in data


@pytest.mark.django_db
def test_admin_user_detail_additive_defaults(superadmin_client):
    user = _make_user("detaildefaults@test.com")

    resp = superadmin_client.get(f"/api/v1/admin/users/{user.id}")

    assert resp.status_code == 200, resp.data
    assert resp.data["group_ids"] == []
    assert resp.data["direct_permission_ids"] == []
    assert resp.data["deletion_scheduled_at"] is None
    assert resp.data["deletion_reason"] == ""
    assert isinstance(resp.data["available_permissions"], list)


@pytest.mark.django_db
def test_self_deletion_endpoints_require_auth():
    client = APIClient()

    status_resp = client.get(DELETION_STATUS_URL)
    request_resp = client.post(DELETION_REQUEST_URL, {"reason": "anon"}, format="json")
    cancel_resp = client.post(DELETION_CANCEL_URL, {}, format="json")

    assert status_resp.status_code == 401
    assert request_resp.status_code == 401
    assert cancel_resp.status_code == 401
    assert not UserDeletionRequest.objects.exists()


@pytest.mark.django_db
def test_self_deletion_endpoints_only_affect_request_user(
    sent_otps, deterministic_otps
):
    user_a = _make_user("self-a@test.com", full_name="A")
    user_b = _make_user("self-b@test.com", full_name="B")
    scheduled_b = timezone.now() + timedelta(days=31)
    user_b.deletion_scheduled_at = scheduled_b
    user_b.deletion_reason = "B reason"
    user_b.save(update_fields=["deletion_scheduled_at", "deletion_reason"])
    request_b = UserDeletionRequest.objects.create(
        user=user_b,
        requested_by=user_b,
        status=UserDeletionRequest.Status.SCHEDULED,
        reason="B reason",
    )
    client_a = _auth_client(user_a)

    status_resp = client_a.get(
        DELETION_STATUS_URL,
        {"user_id": user_b.id, "user": user_b.id, "pk": user_b.id},
    )
    assert status_resp.status_code == 200
    assert status_resp.data["status"] == "none"
    assert status_resp.data["deletion_reason"] == ""

    request_resp = client_a.post(
        DELETION_REQUEST_URL,
        {
            "reason": "A reason",
            "user_id": user_b.id,
            "user": user_b.id,
            "pk": user_b.id,
        },
        format="json",
    )
    assert request_resp.status_code == 201
    assert UserDeletionRequest.objects.filter(user=user_a).count() == 1
    assert UserDeletionRequest.objects.get(user=user_a).reason == "A reason"
    user_b.refresh_from_db()
    assert user_b.deletion_scheduled_at == scheduled_b
    assert user_b.deletion_reason == "B reason"
    request_b.refresh_from_db()
    assert request_b.status == UserDeletionRequest.Status.SCHEDULED

    cancel_resp = client_a.post(
        DELETION_CANCEL_URL,
        {
            "reason": "cancel A",
            "user_id": user_b.id,
            "user": user_b.id,
            "pk": user_b.id,
        },
        format="json",
    )
    assert cancel_resp.status_code == 200
    assert cancel_resp.data["status"] == "none"
    user_a_request = UserDeletionRequest.objects.get(user=user_a)
    assert user_a_request.status == UserDeletionRequest.Status.CANCELLED
    user_b.refresh_from_db()
    assert user_b.deletion_scheduled_at == scheduled_b
    request_b.refresh_from_db()
    assert request_b.status == UserDeletionRequest.Status.SCHEDULED
    cancel_audit = AuditLog.objects.get(action_code="user.deletion_cancelled")
    assert cancel_audit.target_id == str(user_a.id)
    assert cancel_audit.metadata["deletion_request_ids"] == [user_a_request.id]

    second = client_a.post(DELETION_CANCEL_URL, {}, format="json")
    assert second.status_code == 400
    user_b.refresh_from_db()
    assert user_b.deletion_scheduled_at == scheduled_b
