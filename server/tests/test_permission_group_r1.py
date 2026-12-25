"""Regression test for reviewer MINOR R-1.

``PermissionGroupSerializer.validate_codenames`` must scope each codename's
existence check to its catalogue app, matching the Permission lookup used by
``PermissionGroupViewSet``. A codename that exists only in a non-catalogue app
(e.g. ``auth``) must be rejected; otherwise the group would be created (or
updated) with zero permissions assigned -- a silent under-grant.
"""

import pytest
from django.contrib.auth.models import Group, Permission
from django.contrib.contenttypes.models import ContentType

from apps.core.permissions import PERMISSION_CATALOGUE

# A catalogue codename whose owning-app permission is removed and replaced by a
# synthetic duplicate in the non-catalogue "auth" app (same shape as default
# Django Group permissions).
R1_CODENAME = "view_users"
R1_OWNING_APP = PERMISSION_CATALOGUE[R1_CODENAME][0]


def _install_non_catalogue_duplicate():
    """Leave R1_CODENAME existing only outside its catalogue app."""
    auth_ct = ContentType.objects.get(app_label="auth", model="group")
    Permission.objects.create(
        codename=R1_CODENAME,
        name="View users (synthetic duplicate in auth)",
        content_type=auth_ct,
    )
    Permission.objects.filter(
        content_type__app_label=R1_OWNING_APP,
        codename=R1_CODENAME,
    ).delete()


@pytest.fixture
def r1_scenario(superadmin_client):
    """Auth holds R1_CODENAME; its catalogue-app permission does not exist."""
    _install_non_catalogue_duplicate()
    assert Permission.objects.filter(codename=R1_CODENAME).count() == 1
    assert not Permission.objects.filter(
        codename=R1_CODENAME,
        content_type__app_label=R1_OWNING_APP,
    ).exists()
    return superadmin_client


@pytest.mark.django_db
def test_permission_group_create_rejects_codename_missing_from_catalogue_app(
    r1_scenario,
):
    """POST must reject instead of creating a group with zero permissions."""
    resp = r1_scenario.post(
        "/api/v1/admin/groups",
        {"name": "R1MissingCataloguePerm", "codenames": [R1_CODENAME]},
        format="json",
    )
    assert resp.status_code == 400, resp.data
    assert "codenames" in (resp.data.get("error", {}).get("fields") or {})
    assert not Group.objects.filter(name="R1MissingCataloguePerm").exists()


@pytest.mark.django_db
def test_permission_group_update_rejects_codename_missing_from_catalogue_app(
    r1_scenario,
):
    """PATCH must reject instead of assigning zero permissions to the group."""
    group = Group.objects.create(name="R1UpdateMissingCataloguePerm")
    resp = r1_scenario.patch(
        f"/api/v1/admin/groups/{group.id}",
        {"codenames": [R1_CODENAME]},
        format="json",
    )
    assert resp.status_code == 400, resp.data
    assert "codenames" in (resp.data.get("error", {}).get("fields") or {})
    group.refresh_from_db()
    assert list(group.permissions.all()) == []
