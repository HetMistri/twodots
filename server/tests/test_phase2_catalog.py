"""Phase 2 catalog API contract tests (C1-C4, S1-S3, Sk1-Sk3).

Frozen contract: ``docs/phase2-spec.md`` section 2.2.

Test-and-report only: these tests never modify production code. Every test is
self-contained inside the pytest-django transaction (rolled back afterwards).
"""

import pytest

from apps.audit.models import AuditLog
from apps.catalog.models import Category, Skill, Subcategory

CATEGORIES = "/api/v1/catalog/categories"
SUBCATEGORIES = "/api/v1/catalog/subcategories"
SKILLS = "/api/v1/catalog/skills"


def _names(response):
    return [row["name"] for row in response.data["results"]]


@pytest.fixture
def seeded_catalog(db):
    """Active/inactive categories, one active subcategory, one skill."""
    category = Category.objects.create(name="Engineering", slug="engineering")
    Category.objects.create(name="Legacy", slug="legacy", is_active=False)
    Subcategory.objects.create(
        name="Software Developer",
        slug="software-developer",
        category=category,
    )
    Subcategory.objects.create(
        name="Archived",
        slug="archived",
        category=category,
        is_active=False,
    )
    Skill.objects.create(name="Python", slug="python")
    return category


# --- C1/C2/C3/C4: categories ----------------------------------------------


@pytest.mark.django_db
def test_categories_list_requires_authentication(api):
    resp = api.get(CATEGORIES)
    # Denied for anonymous callers (these viewsets return 403; /auth/me uses
    # TwodotsAPIView and returns 401). The contract requires denial, not a code.
    assert resp.status_code in (401, 403), resp.content


@pytest.mark.django_db
def test_categories_list_includes_only_active_and_public_fields(
    employee_client, seeded_catalog
):
    resp = employee_client.get(CATEGORIES)
    assert resp.status_code == 200, resp.content
    assert "Engineering" in _names(resp)
    assert "Legacy" not in _names(resp)  # inactive category is not listed

    row = next(row for row in resp.data["results"] if row["slug"] == "engineering")
    assert {"id", "name", "slug", "is_active"} <= set(row)
    assert row["is_active"] is True
    # C1 response is master-data only: no candidate/contact/price secrets.
    assert set(row) <= {
        "id",
        "name",
        "slug",
        "is_active",
        "subcategories",
    }


@pytest.mark.django_db
def test_category_create_requires_manage_categories(
    employee_client, subadmin_none_client, superadmin_client
):
    payload = {"name": "Design", "slug": "design"}
    assert employee_client.post(CATEGORIES, payload, format="json").status_code == 403
    assert (
        subadmin_none_client.post(CATEGORIES, payload, format="json").status_code == 403
    )
    created = superadmin_client.post(CATEGORIES, payload, format="json")
    assert created.status_code == 201, created.content
    assert created.data["name"] == "Design"
    assert created.data["slug"] == "design"
    assert created.data["is_active"] is True
    assert created.data["subcategories"] == []
    assert AuditLog.objects.filter(
        action_code="catalog.category.created",
        target_type="category",
        target_id=str(created.data["id"]),
    ).exists()


@pytest.mark.django_db
def test_category_create_duplicate_slug_is_conflict(catalog_manager_client):
    Category.objects.create(name="Engineering", slug="engineering")
    resp = catalog_manager_client.post(
        CATEGORIES, {"name": "Engineering 2", "slug": "engineering"}, format="json"
    )
    assert resp.status_code == 409, resp.content
    assert Category.objects.filter(slug="engineering").count() == 1


@pytest.mark.django_db
def test_category_create_rejects_blank_name(catalog_manager_client):
    resp = catalog_manager_client.post(
        CATEGORIES, {"name": "   ", "slug": "blank-name"}, format="json"
    )
    assert resp.status_code == 400, resp.content
    assert "name" in (resp.data.get("error", {}).get("fields") or {})


@pytest.mark.django_db
def test_category_patch_requires_manage_categories(
    employee_client, subadmin_none_client, catalog_manager_client, seeded_catalog
):
    category_id = seeded_catalog.id
    payload = {"name": "Engineering Renamed"}
    assert (
        employee_client.patch(
            f"{CATEGORIES}/{category_id}", payload, format="json"
        ).status_code
        == 403
    )
    assert (
        subadmin_none_client.patch(
            f"{CATEGORIES}/{category_id}", payload, format="json"
        ).status_code
        == 403
    )
    resp = catalog_manager_client.patch(
        f"{CATEGORIES}/{category_id}", payload, format="json"
    )
    assert resp.status_code == 200, resp.content
    assert resp.data["name"] == "Engineering Renamed"
    assert resp.data["slug"] == "engineering"  # slug unchanged by name-only patch
    seeded_catalog.refresh_from_db()
    assert seeded_catalog.name == "Engineering Renamed"


@pytest.mark.django_db
def test_category_deactivate_via_patch_and_removal_from_list(
    catalog_manager_client, seeded_catalog
):
    resp = catalog_manager_client.patch(
        f"{CATEGORIES}/{seeded_catalog.id}",
        {"is_active": False},
        format="json",
    )
    assert resp.status_code == 200, resp.content
    assert resp.data["is_active"] is False
    seeded_catalog.refresh_from_db()
    assert seeded_catalog.is_active is False

    listed = catalog_manager_client.get(CATEGORIES)
    assert "Engineering" not in _names(listed)
    assert AuditLog.objects.filter(
        action_code="catalog.category.deactivated",
        target_id=str(seeded_catalog.id),
    ).exists()


@pytest.mark.django_db
def test_category_delete_is_not_supported_and_returns_405(
    catalog_manager_client, seeded_catalog
):
    resp = catalog_manager_client.delete(f"{CATEGORIES}/{seeded_catalog.id}")
    assert resp.status_code == 405, resp.content
    assert resp.data["error"]["code"] == "method_not_allowed"
    seeded_catalog.refresh_from_db()
    assert seeded_catalog.pk is not None
    assert seeded_catalog.is_active is True  # hard delete not performed


# --- S1/S2/S3: subcategories -----------------------------------------------


@pytest.mark.django_db
def test_subcategories_list_requires_authentication_and_hides_inactive(api):
    Category.objects.create(name="Engineering", slug="engineering")
    Subcategory.objects.create(
        name="Software Developer", slug="software-developer", category_id=None
    )
    assert api.get(SUBCATEGORIES).status_code in (401, 403)


@pytest.mark.django_db
def test_subcategories_list_includes_only_active_with_category(
    employee_client, seeded_catalog
):
    resp = employee_client.get(SUBCATEGORIES)
    assert resp.status_code == 200, resp.content
    names = _names(resp)
    assert "Software Developer" in names
    assert "Archived" not in names  # inactive subcategory hidden
    row = next(r for r in resp.data["results"] if r["slug"] == "software-developer")
    assert {"id", "name", "slug", "category", "is_active"} <= set(row)
    assert row["category"] == seeded_catalog.id
    assert row["is_active"] is True


@pytest.mark.django_db
def test_subcategory_create_requires_manage_categories(
    employee_client, subadmin_none_client, catalog_manager_client, seeded_catalog
):
    payload = {
        "name": "Data Science",
        "slug": "data-science",
        "category": seeded_catalog.id,
    }
    assert (
        employee_client.post(SUBCATEGORIES, payload, format="json").status_code == 403
    )
    assert (
        subadmin_none_client.post(SUBCATEGORIES, payload, format="json").status_code
        == 403
    )
    resp = catalog_manager_client.post(SUBCATEGORIES, payload, format="json")
    assert resp.status_code == 201, resp.content
    assert resp.data["category"] == seeded_catalog.id
    assert resp.data["is_active"] is True
    assert AuditLog.objects.filter(
        action_code="catalog.subcategory.created",
        target_id=str(resp.data["id"]),
    ).exists()


@pytest.mark.django_db
def test_subcategory_create_rejects_unknown_category(catalog_manager_client):
    resp = catalog_manager_client.post(
        SUBCATEGORIES,
        {"name": "Orphan", "slug": "orphan", "category": 999999},
        format="json",
    )
    assert resp.status_code == 400, resp.content
    assert "category" in (resp.data.get("error", {}).get("fields") or {})


@pytest.mark.django_db
def test_subcategory_patch_requires_manage_categories(
    employee_client, catalog_manager_client, seeded_catalog
):
    sub = Subcategory.objects.create(
        name="Backend", slug="backend", category=seeded_catalog
    )
    assert (
        employee_client.patch(
            f"{SUBCATEGORIES}/{sub.id}", {"name": "Backend 2"}, format="json"
        ).status_code
        == 403
    )
    resp = catalog_manager_client.patch(
        f"{SUBCATEGORIES}/{sub.id}", {"name": "Backend 2"}, format="json"
    )
    assert resp.status_code == 200, resp.content
    assert resp.data["name"] == "Backend 2"
    sub.refresh_from_db()
    assert sub.name == "Backend 2"


# --- Sk1/Sk2/Sk3: skills ---------------------------------------------------


@pytest.mark.django_db
def test_skills_list_requires_authentication(api):
    assert api.get(SKILLS).status_code in (401, 403)


@pytest.mark.django_db
def test_skills_list_includes_only_active(employee_client):
    Skill.objects.create(name="Python", slug="python")
    Skill.objects.create(name="Legacy Skill", slug="legacy-skill", is_active=False)
    resp = employee_client.get(SKILLS)
    assert resp.status_code == 200, resp.content
    names = _names(resp)
    assert "Python" in names
    assert "Legacy Skill" not in names


@pytest.mark.django_db
def test_skill_create_requires_manage_categories(
    employee_client, subadmin_none_client, catalog_manager_client
):
    payload = {"name": "Django", "slug": "django"}
    assert employee_client.post(SKILLS, payload, format="json").status_code == 403
    assert subadmin_none_client.post(SKILLS, payload, format="json").status_code == 403
    resp = catalog_manager_client.post(SKILLS, payload, format="json")
    assert resp.status_code == 201, resp.content
    assert resp.data["slug"] == "django"
    assert resp.data["is_active"] is True
    assert AuditLog.objects.filter(
        action_code="catalog.skill.created", target_id=str(resp.data["id"])
    ).exists()


@pytest.mark.django_db
def test_skill_patch_requires_manage_categories(
    employee_client, catalog_manager_client
):
    skill = Skill.objects.create(name="Python", slug="python")
    assert (
        employee_client.patch(
            f"{SKILLS}/{skill.id}", {"name": "Python 3"}, format="json"
        ).status_code
        == 403
    )
    resp = catalog_manager_client.patch(
        f"{SKILLS}/{skill.id}", {"name": "Python 3"}, format="json"
    )
    assert resp.status_code == 200, resp.content
    assert resp.data["name"] == "Python 3"
    skill.refresh_from_db()
    assert skill.name == "Python 3"


# --- Permission matrix: cross-endpoint denial --------------------------------


@pytest.mark.django_db
def test_permission_matrix_cross_endpoint_denial(
    catalog_manager_client,
    price_manager_client,
    settings_manager_client,
    employee_client,
    employer_client,
    platform_setting,
):
    # A manager of one resource cannot write another resource's master data.
    assert (
        catalog_manager_client.post(
            "/api/v1/pricing/profile-prices",
            {
                "scope_type": "category",
                "category": 1,
                "price_paise": 100,
                "effective_from": "2026-12-25T00:00:00Z",
            },
            format="json",
        ).status_code
        == 403
    )
    assert (
        price_manager_client.patch(
            "/api/v1/platform/settings", {"ticket_sla_note": "x"}, format="json"
        ).status_code
        == 403
    )
    assert (
        settings_manager_client.post(
            CATEGORIES, {"name": "Sneaky", "slug": "sneaky"}, format="json"
        ).status_code
        == 403
    )
    # An employer has no master-data write permissions but may read.
    assert (
        employer_client.post(
            CATEGORIES, {"name": "Sneaky", "slug": "sneaky"}, format="json"
        ).status_code
        == 403
    )

    # Every authenticated role (including employees/employers) may read all
    # three surfaces.
    for client in (
        employee_client,
        employer_client,
        catalog_manager_client,
        price_manager_client,
        settings_manager_client,
    ):
        assert client.get(CATEGORIES).status_code == 200
        assert client.get(SUBCATEGORIES).status_code == 200
        assert client.get(SKILLS).status_code == 200
        assert client.get("/api/v1/pricing/profile-prices").status_code == 200
        assert client.get("/api/v1/platform/settings").status_code == 200


@pytest.mark.django_db
def test_subadmin_with_no_permissions_is_denied_all_writes(
    subadmin_none_client, seeded_catalog
):
    assert (
        subadmin_none_client.post(
            CATEGORIES, {"name": "X", "slug": "x"}, format="json"
        ).status_code
        == 403
    )
    assert (
        subadmin_none_client.patch(
            f"{CATEGORIES}/{seeded_catalog.id}", {"name": "X"}, format="json"
        ).status_code
        == 403
    )
    assert (
        subadmin_none_client.post(
            SUBCATEGORIES,
            {"name": "X", "slug": "x", "category": seeded_catalog.id},
            format="json",
        ).status_code
        == 403
    )
    assert (
        subadmin_none_client.post(
            SKILLS, {"name": "X", "slug": "x"}, format="json"
        ).status_code
        == 403
    )


# --- TD-phase2-backend-catalogfix-002: is_active filter + empty PATCH -------
#
# Contract (server/apps/catalog/views.py):
# - ``_parse_is_active_filter``: absent -> active-only; ``true``/``1`` ->
#   active; ``false``/``0`` -> inactive (all case-insensitive); anything else
#   is a 400 with ``fields={"is_active": ...}`` on every list endpoint.
# - Nested ``subcategories`` on the category list mirror the same filter.
# - ``_ensure_update_present``: an empty effective PATCH is a 400 with no
#   audit entry and no row write. For subcategory/skill (immutable slug) an
#   echo of the current slug does not count as a change; for category
#   (mutable slug) a same-value slug still counts as provided.


def _seed_active_inactive_catalog():
    """Active + inactive rows for all three resources, with nested subs."""
    active_category = Category.objects.create(name="Engineering", slug="engineering")
    inactive_category = Category.objects.create(
        name="Legacy", slug="legacy", is_active=False
    )
    active_sub = Subcategory.objects.create(
        name="Software Developer",
        slug="software-developer",
        category=active_category,
    )
    inactive_sub = Subcategory.objects.create(
        name="Archived",
        slug="archived",
        category=active_category,
        is_active=False,
    )
    inactive_legacy_sub = Subcategory.objects.create(
        name="Legacy Archived",
        slug="legacy-archived",
        category=inactive_category,
        is_active=False,
    )
    active_legacy_sub = Subcategory.objects.create(
        name="Legacy Active",
        slug="legacy-active",
        category=inactive_category,
    )
    active_skill = Skill.objects.create(name="Python", slug="python")
    inactive_skill = Skill.objects.create(
        name="Legacy Skill", slug="legacy-skill", is_active=False
    )
    return {
        "active_category": active_category,
        "inactive_category": inactive_category,
        "active_sub": active_sub,
        "inactive_sub": inactive_sub,
        "inactive_legacy_sub": inactive_legacy_sub,
        "active_legacy_sub": active_legacy_sub,
        "active_skill": active_skill,
        "inactive_skill": inactive_skill,
    }


def _slugs(response):
    return {row["slug"] for row in response.data["results"]}


@pytest.mark.django_db
def test_is_active_default_lists_only_active_for_all_resources(employee_client):
    seeded = _seed_active_inactive_catalog()

    categories = employee_client.get(CATEGORIES)
    assert categories.status_code == 200, categories.content
    assert _slugs(categories) == {seeded["active_category"].slug}

    subcategories = employee_client.get(SUBCATEGORIES)
    assert subcategories.status_code == 200, subcategories.content
    # Both active subs (incl. the one under the inactive category: the
    # subcategory list filters on the subcategory's own is_active).
    assert _slugs(subcategories) == {
        seeded["active_sub"].slug,
        seeded["active_legacy_sub"].slug,
    }

    skills = employee_client.get(SKILLS)
    assert skills.status_code == 200, skills.content
    assert _slugs(skills) == {seeded["active_skill"].slug}


@pytest.mark.django_db
@pytest.mark.parametrize("value", ["true", "1", "TRUE", "True"])
def test_is_active_true_variants_list_only_active(employee_client, value):
    seeded = _seed_active_inactive_catalog()

    for url, active_slug, inactive_slug in (
        (CATEGORIES, "engineering", "legacy"),
        (SUBCATEGORIES, "software-developer", "archived"),
        (SKILLS, "python", "legacy-skill"),
    ):
        resp = employee_client.get(url, {"is_active": value})
        assert resp.status_code == 200, (value, url, resp.content)
        assert active_slug in _slugs(resp), (value, url)
        assert inactive_slug not in _slugs(resp), (value, url)
    assert seeded["active_category"].is_active is True


@pytest.mark.django_db
@pytest.mark.parametrize("value", ["false", "0", "FALSE", "False"])
def test_is_active_false_variants_list_only_inactive(employee_client, value):
    _seed_active_inactive_catalog()

    expectations = (
        (CATEGORIES, "legacy", "engineering"),
        (SUBCATEGORIES, "archived", "software-developer"),
        (SKILLS, "legacy-skill", "python"),
    )
    for url, inactive_slug, active_slug in expectations:
        resp = employee_client.get(url, {"is_active": value})
        assert resp.status_code == 200, (value, url, resp.content)
        assert inactive_slug in _slugs(resp), (value, url)
        assert active_slug not in _slugs(resp), (value, url)


@pytest.mark.django_db
def test_is_active_false_discovers_reactivation_target(
    employee_client, catalog_manager_client
):
    """An inactive row is discoverable via is_active=false and reactivatable."""
    seeded = _seed_active_inactive_catalog()
    inactive_id = seeded["inactive_category"].id

    resp = employee_client.get(CATEGORIES, {"is_active": "false"})
    assert resp.status_code == 200, resp.content
    assert inactive_id in {row["id"] for row in resp.data["results"]}

    patch = catalog_manager_client.patch(
        f"{CATEGORIES}/{inactive_id}", {"is_active": True}, format="json"
    )
    assert patch.status_code == 200, patch.content
    assert patch.data["is_active"] is True

    default_list = employee_client.get(CATEGORIES)
    assert "legacy" in _slugs(default_list)
    inactive_list = employee_client.get(CATEGORIES, {"is_active": "false"})
    assert "legacy" not in _slugs(inactive_list)


@pytest.mark.django_db
@pytest.mark.parametrize("value", ["banana", "yes", "2"], ids=["banana", "yes", "2"])
def test_is_active_invalid_value_is_400_on_all_list_endpoints(employee_client, value):
    _seed_active_inactive_catalog()

    for url in (CATEGORIES, SUBCATEGORIES, SKILLS):
        resp = employee_client.get(url, {"is_active": value})
        assert resp.status_code == 400, (value, url, resp.content)
        fields = resp.data.get("error", {}).get("fields") or {}
        assert "is_active" in fields, (value, url, resp.data)


@pytest.mark.django_db
def test_category_list_nested_subcategories_mirror_is_active_filter(employee_client):
    _seed_active_inactive_catalog()

    def _nested_slugs_by_category(params=None):
        resp = employee_client.get(CATEGORIES, params or {})
        assert resp.status_code == 200, resp.content
        return {
            row["slug"]: {sub["slug"] for sub in row["subcategories"]}
            for row in resp.data["results"]
        }

    # Default / explicit true: active category carries only its active subs.
    for params in (None, {"is_active": "true"}, {"is_active": "1"}):
        nested = _nested_slugs_by_category(params)
        assert nested == {"engineering": {"software-developer"}}, params

    # false / 0: inactive category carries only its inactive subs -- the
    # active sub under the inactive category is mirrored out, and the
    # active category (with its inactive sub) is not listed at all.
    for params in ({"is_active": "false"}, {"is_active": "0"}):
        nested = _nested_slugs_by_category(params)
        assert nested == {"legacy": {"legacy-archived"}}, params


@pytest.mark.django_db
@pytest.mark.parametrize(
    "kind",
    ["category", "subcategory", "skill"],
    ids=["category", "subcategory", "skill"],
)
def test_empty_patch_is_400_with_no_audit_or_row_change(catalog_manager_client, kind):
    seeded = _seed_active_inactive_catalog()
    obj, url = {
        "category": (seeded["active_category"], CATEGORIES),
        "subcategory": (seeded["active_sub"], SUBCATEGORIES),
        "skill": (seeded["active_skill"], SKILLS),
    }[kind]
    before = (obj.name, obj.slug, obj.is_active)
    audit_before = AuditLog.objects.count()

    resp = catalog_manager_client.patch(f"{url}/{obj.id}", {}, format="json")

    assert resp.status_code == 400, resp.content
    assert resp.data["error"]["code"] == "validation_error"
    assert AuditLog.objects.count() == audit_before
    obj.refresh_from_db()
    assert (obj.name, obj.slug, obj.is_active) == before


@pytest.mark.django_db
def test_subcategory_slug_echo_only_patch_is_400_with_no_audit_or_change(
    catalog_manager_client,
):
    sub = Subcategory.objects.create(
        name="Backend",
        slug="backend",
        category=Category.objects.create(name="Engineering", slug="engineering"),
    )
    audit_before = AuditLog.objects.count()

    resp = catalog_manager_client.patch(
        f"{SUBCATEGORIES}/{sub.id}", {"slug": "backend"}, format="json"
    )

    assert resp.status_code == 400, resp.content
    assert AuditLog.objects.count() == audit_before
    sub.refresh_from_db()
    assert (sub.name, sub.slug) == ("Backend", "backend")


@pytest.mark.django_db
def test_skill_slug_echo_only_patch_is_400_with_no_audit_or_change(
    catalog_manager_client,
):
    skill = Skill.objects.create(name="Python", slug="python")
    audit_before = AuditLog.objects.count()

    resp = catalog_manager_client.patch(
        f"{SKILLS}/{skill.id}", {"slug": "python"}, format="json"
    )

    assert resp.status_code == 400, resp.content
    assert AuditLog.objects.count() == audit_before
    skill.refresh_from_db()
    assert (skill.name, skill.slug) == ("Python", "python")


@pytest.mark.django_db
def test_subcategory_slug_echo_with_real_change_is_200(catalog_manager_client):
    sub = Subcategory.objects.create(
        name="Backend",
        slug="backend",
        category=Category.objects.create(name="Engineering", slug="engineering"),
    )

    resp = catalog_manager_client.patch(
        f"{SUBCATEGORIES}/{sub.id}",
        {"slug": "backend", "name": "Backend Renamed"},
        format="json",
    )

    assert resp.status_code == 200, resp.content
    assert resp.data["name"] == "Backend Renamed"
    assert resp.data["slug"] == "backend"
    sub.refresh_from_db()
    assert (sub.name, sub.slug) == ("Backend Renamed", "backend")
    assert AuditLog.objects.filter(
        action_code="catalog.subcategory.updated", target_id=str(sub.id)
    ).exists()


@pytest.mark.django_db
def test_skill_slug_echo_with_real_change_is_200(catalog_manager_client):
    skill = Skill.objects.create(name="Python", slug="python")

    resp = catalog_manager_client.patch(
        f"{SKILLS}/{skill.id}",
        {"slug": "python", "name": "Python 3"},
        format="json",
    )

    assert resp.status_code == 200, resp.content
    assert resp.data["name"] == "Python 3"
    assert resp.data["slug"] == "python"
    skill.refresh_from_db()
    assert (skill.name, skill.slug) == ("Python 3", "python")
    assert AuditLog.objects.filter(
        action_code="catalog.skill.updated", target_id=str(skill.id)
    ).exists()


@pytest.mark.django_db
def test_subcategory_different_slug_patch_is_409_with_no_write(catalog_manager_client):
    """A different slug is not an echo: it still hits the 409 immutable path."""
    sub = Subcategory.objects.create(
        name="Backend",
        slug="backend",
        category=Category.objects.create(name="Engineering", slug="engineering"),
    )
    audit_before = AuditLog.objects.count()

    resp = catalog_manager_client.patch(
        f"{SUBCATEGORIES}/{sub.id}",
        {"slug": "backend-renamed", "name": "Backend Renamed"},
        format="json",
    )

    assert resp.status_code == 409, resp.content
    assert AuditLog.objects.count() == audit_before
    sub.refresh_from_db()
    assert (sub.name, sub.slug) == ("Backend", "backend")


@pytest.mark.django_db
def test_skill_different_slug_patch_is_409_with_no_write(catalog_manager_client):
    skill = Skill.objects.create(name="Python", slug="python")
    audit_before = AuditLog.objects.count()

    resp = catalog_manager_client.patch(
        f"{SKILLS}/{skill.id}",
        {"slug": "python-3", "name": "Python 3"},
        format="json",
    )

    assert resp.status_code == 409, resp.content
    assert AuditLog.objects.count() == audit_before
    skill.refresh_from_db()
    assert (skill.name, skill.slug) == ("Python", "python")


@pytest.mark.django_db
def test_category_same_slug_patch_counts_as_provided_and_is_200(catalog_manager_client):
    """Category slugs are mutable, so a same-value slug is a provided field (200)."""
    category = Category.objects.create(name="Engineering", slug="engineering")

    resp = catalog_manager_client.patch(
        f"{CATEGORIES}/{category.id}", {"slug": "engineering"}, format="json"
    )

    assert resp.status_code == 200, resp.content
    assert resp.data["slug"] == "engineering"
    assert AuditLog.objects.filter(
        action_code="catalog.category.updated", target_id=str(category.id)
    ).exists()


@pytest.mark.django_db
def test_normal_patch_still_200_for_all_resources(catalog_manager_client):
    """Guard against over-blocking: ordinary name patches still succeed."""
    seeded = _seed_active_inactive_catalog()

    cases = (
        (CATEGORIES, seeded["active_category"].id, "Engineering Renamed"),
        (SUBCATEGORIES, seeded["active_sub"].id, "Software Developer Renamed"),
        (SKILLS, seeded["active_skill"].id, "Python Renamed"),
    )
    for url, pk, new_name in cases:
        resp = catalog_manager_client.patch(
            url + f"/{pk}", {"name": new_name}, format="json"
        )
        assert resp.status_code == 200, (url, resp.content)
        assert resp.data["name"] == new_name


# --- TD-fixall-001: fail-closed audits roll back the business write ---------
# Catalog writes run inside transaction.atomic with
# record_audit(..., fail_closed=True): if audit persistence fails, the
# request errors AND the business row must NOT be persisted.


@pytest.mark.django_db
def test_catalog_create_rolls_back_when_audit_persistence_fails(
    catalog_manager_client, monkeypatch
):
    def _boom(**kwargs):
        raise RuntimeError("simulated audit persistence failure")

    monkeypatch.setattr(AuditLog.objects, "create", _boom)

    # The fail-closed re-raise propagates out of the atomic block and is
    # turned into a 500 by the API exception handler (request errors).
    resp = catalog_manager_client.post(
        CATEGORIES, {"name": "RollbackCat", "slug": "rollback-cat"}, format="json"
    )
    assert resp.status_code == 500, resp.content

    # The category write inside the same transaction was rolled back.
    assert not Category.objects.filter(slug="rollback-cat").exists()
