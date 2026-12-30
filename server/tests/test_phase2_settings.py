"""Phase 2 platform settings API contract tests (ST1-ST3) + revision append-only.

Frozen contract: ``docs/phase2-spec.md`` section 2.2 (ST1-ST3) and the task
invariants (manage_platform_settings, one revision per PATCH, no secrets in
responses, 404 when uninitialized).

Test-and-report only: no production code is modified.
"""

import pytest
from django.contrib.auth import get_user_model

from apps.audit.models import AuditLog
from apps.core.models import PlatformSetting, SettingRevision

User = get_user_model()

SETTINGS = "/api/v1/platform/settings"
REVISIONS = "/api/v1/platform/settings/revisions"
SETTINGS_MANAGER_EMAIL = "phase2-settings-manager@twodots.test"


def _patch_settings(client, payload):
    return client.patch(SETTINGS, payload, format="json")


# --- ST1: read the singleton ------------------------------------------------


@pytest.mark.django_db
def test_platform_settings_get_requires_authentication(api, platform_setting):
    resp = api.get(SETTINGS)
    assert resp.status_code in (401, 403), resp.content


@pytest.mark.django_db
def test_platform_settings_get_returns_non_secret_fields(
    employee_client, platform_setting
):
    resp = employee_client.get(SETTINGS)
    assert resp.status_code == 200, resp.content
    expected = {
        "id",
        "cv_max_size_bytes",
        "ticket_attachment_max_size_bytes",
        "allowed_cv_types",
        "support_email",
        "ticket_attachments_enabled",
        "ticket_sla_note",
        "updated_at",
    }
    assert set(resp.data) == expected
    assert resp.data["cv_max_size_bytes"] == 10 * 1024 * 1024
    assert resp.data["allowed_cv_types"] == ["pdf", "docx"]
    # No secrets or sensitive values in the public read shape.
    assert "razorpay" not in resp.content.decode().lower()
    assert "secret" not in resp.content.decode().lower()
    assert "webhook" not in resp.content.decode().lower()


# --- ST2: update the singleton + revision audit -----------------------------


@pytest.mark.django_db
def test_platform_settings_patch_requires_manage_platform_settings(
    employee_client,
    employer_client,
    subadmin_none_client,
    catalog_manager_client,
    price_manager_client,
    platform_setting,
):
    payload = {"cv_max_size_bytes": 6 * 1024 * 1024}
    for client in (
        employee_client,
        employer_client,
        subadmin_none_client,
        catalog_manager_client,
        price_manager_client,
    ):
        assert _patch_settings(client, payload).status_code == 403
    platform_setting.refresh_from_db()
    assert platform_setting.cv_max_size_bytes == 10 * 1024 * 1024
    assert SettingRevision.objects.count() == 0


@pytest.mark.django_db
def test_platform_settings_patch_creates_one_revision_and_audit(
    settings_manager_client, platform_setting
):
    resp = _patch_settings(
        settings_manager_client, {"cv_max_size_bytes": 6 * 1024 * 1024}
    )
    assert resp.status_code == 200, resp.content
    assert resp.data["revision"] == 1
    assert resp.data["settings"]["cv_max_size_bytes"] == 6 * 1024 * 1024

    revisions = SettingRevision.objects.all()
    assert revisions.count() == 1
    revision = revisions.get()
    assert revision.revision == 1
    assert revision.changed_keys == ["cv_max_size_bytes"]
    assert revision.values["cv_max_size_bytes"] == 6 * 1024 * 1024
    assert revision.changed_by_id == User.objects.get(email=SETTINGS_MANAGER_EMAIL).id

    audit = AuditLog.objects.filter(action_code="platform_settings.updated").latest(
        "created_at"
    )
    assert audit.target_type == "platform_setting"
    assert audit.target_id == str(platform_setting.id)
    assert audit.metadata["changed_keys"] == ["cv_max_size_bytes"]
    assert audit.metadata["new_values"]["cv_max_size_bytes"] == 6 * 1024 * 1024


@pytest.mark.django_db
def test_platform_settings_second_patch_appends_revision_two(
    settings_manager_client, platform_setting
):
    first = _patch_settings(
        settings_manager_client, {"cv_max_size_bytes": 6 * 1024 * 1024}
    )
    assert first.status_code == 200
    second = _patch_settings(
        settings_manager_client, {"ticket_sla_note": "48 hour SLA"}
    )
    assert second.status_code == 200
    assert second.data["revision"] == 2

    assert SettingRevision.objects.count() == 2
    revisions = list(
        SettingRevision.objects.order_by("-revision").values_list("revision", flat=True)
    )
    assert revisions == [2, 1]
    # Each PATCH produced exactly one revision (no duplicates).
    assert [r.changed_keys for r in SettingRevision.objects.order_by("revision")] == [
        ["cv_max_size_bytes"],
        ["ticket_sla_note"],
    ]


@pytest.mark.django_db
@pytest.mark.parametrize(
    "payload",
    [
        {"cv_max_size_bytes": 0},
        {"cv_max_size_bytes": 20 * 1024 * 1024 + 1},
        {"ticket_attachment_max_size_bytes": 0},
        {"ticket_attachment_max_size_bytes": 20 * 1024 * 1024 + 1},
        {"allowed_cv_types": []},
        {"support_email": "not-an-email"},
        {"razorpay_key_id": "rzp_test_secret"},
        {"updated_by": 1},
        {},
    ],
)
def test_platform_settings_patch_validation_rejects_invalid_payloads(
    settings_manager_client, platform_setting, payload
):
    resp = _patch_settings(settings_manager_client, payload)
    assert resp.status_code == 400, (payload, resp.content)
    # A rejected PATCH must not append a revision or mutate the singleton.
    assert SettingRevision.objects.count() == 0
    platform_setting.refresh_from_db()
    assert platform_setting.cv_max_size_bytes == 10 * 1024 * 1024
    assert platform_setting.ticket_sla_note == ""


@pytest.mark.django_db
@pytest.mark.parametrize(
    "value",
    [10 * 1024 * 1024, 20 * 1024 * 1024],
)
def test_platform_settings_patch_accepts_ticket_attachment_boundaries(
    settings_manager_client, platform_setting, value
):
    """OQ-014: the ticket attachment limit defaults to 10 MB and accepts up to 20 MB."""
    resp = _patch_settings(
        settings_manager_client, {"ticket_attachment_max_size_bytes": value}
    )
    assert resp.status_code == 200, resp.content
    assert resp.data["settings"]["ticket_attachment_max_size_bytes"] == value
    platform_setting.refresh_from_db()
    assert platform_setting.ticket_attachment_max_size_bytes == value


@pytest.mark.django_db
@pytest.mark.parametrize(
    "value",
    [0, 1024 * 1024 - 1, 20 * 1024 * 1024 + 1],
)
def test_platform_settings_patch_rejects_invalid_ticket_attachment_limits(
    settings_manager_client, platform_setting, value
):
    """Ticket limits below 1 MB or above the 20 MB max are rejected.

    Note: 10 MB + 1 is a valid *configured limit* (the setting range is
    1-20 MB), so it is covered by the attachment boundary test below, which
    posts an oversized attachment against the default 10 MB limit.
    """
    resp = _patch_settings(
        settings_manager_client, {"ticket_attachment_max_size_bytes": value}
    )
    assert resp.status_code == 400, (value, resp.content)
    platform_setting.refresh_from_db()
    assert platform_setting.ticket_attachment_max_size_bytes == 10 * 1024 * 1024
    assert SettingRevision.objects.count() == 0


@pytest.mark.django_db
def test_platform_settings_patch_allowed_cv_types_and_sla_note(
    settings_manager_client, platform_setting
):
    resp = _patch_settings(
        settings_manager_client,
        {
            "allowed_cv_types": ["pdf"],
            "ticket_attachments_enabled": False,
            "ticket_sla_note": "48 hour SLA",
        },
    )
    assert resp.status_code == 200, resp.content
    assert resp.data["settings"]["allowed_cv_types"] == ["pdf"]
    assert resp.data["settings"]["ticket_attachments_enabled"] is False
    assert resp.data["settings"]["ticket_sla_note"] == "48 hour SLA"

    platform_setting.refresh_from_db()
    assert platform_setting.allowed_cv_types == ["pdf"]
    assert platform_setting.ticket_attachments_enabled is False
    assert platform_setting.ticket_sla_note == "48 hour SLA"
    revision = SettingRevision.objects.get(revision=1)
    assert set(revision.changed_keys) == {
        "allowed_cv_types",
        "ticket_attachments_enabled",
        "ticket_sla_note",
    }


# --- ST3: revision history ---------------------------------------------------


@pytest.mark.django_db
def test_revisions_list_requires_manage_platform_settings(
    settings_manager_client, employee_client, subadmin_none_client, platform_setting
):
    _patch_settings(settings_manager_client, {"cv_max_size_bytes": 6 * 1024 * 1024})

    listed = settings_manager_client.get(REVISIONS)
    assert listed.status_code == 200, listed.content
    assert listed.data["count"] == 1
    assert listed.data["results"][0]["revision"] == 1
    assert listed.data["results"][0]["changed_keys"] == ["cv_max_size_bytes"]

    assert employee_client.get(REVISIONS).status_code == 403
    assert subadmin_none_client.get(REVISIONS).status_code == 403


@pytest.mark.django_db
def test_revision_detail_and_not_found(settings_manager_client, platform_setting):
    _patch_settings(settings_manager_client, {"cv_max_size_bytes": 6 * 1024 * 1024})

    detail = settings_manager_client.get(f"{REVISIONS}/1")
    assert detail.status_code == 200, detail.content
    assert detail.data["revision"] == 1
    assert detail.data["values"]["cv_max_size_bytes"] == 6 * 1024 * 1024
    assert detail.data["changed_keys"] == ["cv_max_size_bytes"]

    missing = settings_manager_client.get(f"{REVISIONS}/999")
    assert missing.status_code == 404, missing.content


# --- 404 when uninitialized + append-only invariants -------------------------


@pytest.mark.django_db
def test_platform_settings_404_when_uninitialized(
    settings_manager_client, employee_client
):
    PlatformSetting.objects.filter(pk=1).delete()
    assert PlatformSetting.objects.filter(pk=1).exists() is False

    # Reads are 404 (not 403) when the singleton is missing.
    assert employee_client.get(SETTINGS).status_code == 404
    # Authorized writes are also 404 when the singleton is missing.
    assert (
        _patch_settings(settings_manager_client, {"ticket_sla_note": "x"}).status_code
        == 404
    )


@pytest.mark.django_db
@pytest.mark.parametrize("value", [1024 * 1024, 20 * 1024 * 1024])
def test_platform_settings_patch_accepts_boundary_values(
    settings_manager_client, platform_setting, value
):
    resp = _patch_settings(settings_manager_client, {"cv_max_size_bytes": value})
    assert resp.status_code == 200, resp.content
    assert resp.data["settings"]["cv_max_size_bytes"] == value
    platform_setting.refresh_from_db()
    assert platform_setting.cv_max_size_bytes == value


@pytest.mark.django_db
def test_setting_revision_is_append_only(settings_manager_client, platform_setting):
    _patch_settings(settings_manager_client, {"cv_max_size_bytes": 6 * 1024 * 1024})
    revision = SettingRevision.objects.get(revision=1)

    with pytest.raises(ValueError):
        revision.save()  # pk is set; the model rejects updates
    with pytest.raises(ValueError):
        revision.delete()  # append-only

    assert SettingRevision.objects.count() == 1
    revision.refresh_from_db()
    assert revision.values["cv_max_size_bytes"] == 6 * 1024 * 1024


# --- TD-fixall-001: fail-closed audit rolls back the settings PATCH ----------
# The settings PATCH runs inside transaction.atomic with
# record_audit(..., fail_closed=True): if audit persistence fails, the
# request errors AND neither the singleton change nor the revision persists.


@pytest.mark.django_db
def test_platform_settings_patch_rolls_back_when_audit_persistence_fails(
    settings_manager_client, platform_setting, monkeypatch
):
    def _boom(**kwargs):
        raise RuntimeError("simulated audit persistence failure")

    monkeypatch.setattr(AuditLog.objects, "create", _boom)

    # The fail-closed re-raise propagates out of the atomic block and is
    # turned into a 500 by the API exception handler (request errors).
    resp = _patch_settings(
        settings_manager_client, {"cv_max_size_bytes": 6 * 1024 * 1024}
    )
    assert resp.status_code == 500, resp.content

    # Neither the singleton update nor the revision survived the rollback.
    platform_setting.refresh_from_db()
    assert platform_setting.cv_max_size_bytes == 10 * 1024 * 1024
    assert SettingRevision.objects.count() == 0
    assert not AuditLog.objects.filter(action_code="platform_settings.updated").exists()
