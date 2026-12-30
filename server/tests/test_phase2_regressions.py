"""Regression tests for the Phase 2 landed defect fixes B1, B3, B4 and B5.

Frozen contract: ``docs/phase2-spec.md`` (P5 resolve labels, ST1 settings read,
C3 category slug update) plus the Phase 2 defect list:

- B1: a subcategory-scoped price resolves through its parent category, so
  ``/pricing/resolve`` returns the parent category id/name (not null).
- B3: ``PlatformSetting`` defaults to ``["pdf", "docx"]`` and migration 0002
  seeds the pk=1 singleton with the documented non-secret defaults; the OQ-014
  data migration 0005 corrects the seeded CV limit to 10 MB and data migration
  0006 corrects the seeded ticket attachment limit to 10 MB.
- B4: catalog detail reads (``GET /categories/{id}``,
  ``/subcategories/{id}``, ``/skills/{id}``) are ``IsAuthenticated`` only;
  writes still require ``manage_categories``.
- B5: category slug is updatable via PATCH, unique, and a duplicate slug is a
  409 with no partial write.

Test-and-report only: no production code is modified.  Every test is
self-contained inside the pytest-django transaction and rolled back afterwards.
"""

from datetime import timedelta

import pytest
from django.utils import timezone

from apps.catalog.models import Category, Skill, Subcategory
from apps.core.models import PlatformSetting
from apps.pricing.models import ProfilePrice

CATEGORIES = "/api/v1/catalog/categories"
SUBCATEGORIES = "/api/v1/catalog/subcategories"
SKILLS = "/api/v1/catalog/skills"
RESOLVE = "/api/v1/pricing/resolve"
SETTINGS = "/api/v1/platform/settings"

TEN_MB = 10 * 1024 * 1024


def _create_price(
    *,
    scope_type,
    category=None,
    subcategory=None,
    price_paise,
    effective_from=None,
    version=1,
):
    """Create a ProfilePrice directly (mirrors the helper in test_phase2_pricing)."""
    return ProfilePrice.objects.create(
        scope_type=scope_type,
        category=category,
        subcategory=subcategory,
        price_paise=price_paise,
        currency="INR",
        effective_from=effective_from or timezone.now() - timedelta(days=1),
        version=version,
    )


def _catalog_fixture():
    """One active category, one subcategory under it, one skill."""
    category = Category.objects.create(name="Engineering", slug="engineering")
    subcategory = Subcategory.objects.create(
        name="Software Developer",
        slug="software-developer",
        category=category,
    )
    skill = Skill.objects.create(name="Python", slug="python")
    return category, subcategory, skill


# --- Fixture collision: migration 0002 seeds pk=1, the fixture must not create a second row


@pytest.mark.django_db
def test_platform_setting_fixture_reuses_migrated_singleton_row(platform_setting):
    """The fixture must reuse the pk=1 row instead of colliding with the 0002 seed.

    With the old ``PlatformSetting.objects.create(...)`` fixture this raised
    ``sqlite3.IntegrityError: UNIQUE constraint failed: core_platformsetting.id``
    (21 collection/setup errors across the full suite).
    """
    assert platform_setting.pk == 1
    assert PlatformSetting.objects.filter(pk=1).count() == 1
    assert PlatformSetting.objects.count() == 1
    # The 0002 seed is corrected to 10 MB by the OQ-014 data migration 0005,
    # so the migrated singleton is the effective CV limit (not a 5 MB legacy
    # value). allowed_cv_types is unchanged by 0005.
    assert platform_setting.allowed_cv_types == ["pdf", "docx"]
    assert platform_setting.cv_max_size_bytes == TEN_MB


# --- B3: PlatformSetting defaults + 0002 seed/0005 correction ----------------


def test_b3_platform_setting_orm_default_allowed_cv_types():
    """``PlatformSetting()`` without an explicit value defaults to pdf/docx.

    OQ-014 approved a 10 MB CV limit (1-20 MB configurable); the ORM default
    and migrations 0004/0005 both use TEN_MB.
    """
    setting = PlatformSetting()
    assert setting.allowed_cv_types == ["pdf", "docx"]
    assert setting.cv_max_size_bytes == TEN_MB
    assert setting.ticket_attachment_max_size_bytes == TEN_MB


@pytest.mark.django_db
def test_b3_migrated_database_seed_serves_platform_settings_read(
    settings_manager_client,
):
    """GET /platform/settings on a migrated DB (no manual row creation) returns
    the effective singleton: allowed_cv_types ["pdf", "docx"], a 10 MB CV
    limit (OQ-014, seeded by 0002 and corrected by the data migration 0005)
    and the 10 MB ticket-attachment limit (corrected by data migration 0006).

    Only the ``settings_manager_client``/``db`` fixtures are used -- the
    ``platform_setting`` fixture is deliberately NOT requested, so this fails
    if the migrations stop seeding/correcting the singleton.
    """
    assert PlatformSetting.objects.filter(pk=1).exists()

    resp = settings_manager_client.get(SETTINGS)
    assert resp.status_code == 200, resp.content
    assert resp.data["allowed_cv_types"] == ["pdf", "docx"]
    assert resp.data["cv_max_size_bytes"] == TEN_MB
    assert resp.data["ticket_attachment_max_size_bytes"] == TEN_MB


# --- B1: resolve labels for subcategory-scoped prices ------------------------


@pytest.mark.django_db
def test_b1_resolve_subcategory_scope_returns_parent_category_label(
    price_manager_client,
):
    """Subcategory-scoped resolve exposes the parent category id/name (B1)."""
    category, subcategory, _ = _catalog_fixture()
    _create_price(scope_type="subcategory", subcategory=subcategory, price_paise=80000)

    resp = price_manager_client.get(RESOLVE, {"subcategory": subcategory.id})
    assert resp.status_code == 200, resp.content
    assert resp.data["scope_type"] == "subcategory"
    assert resp.data["subcategory"] == subcategory.id
    assert resp.data["subcategory_name"] == "Software Developer"
    # The regression: previously this was null/None because a subcategory-scoped
    # price carries no category FK; the parent must be resolved via subcategory.category.
    assert resp.data["category"] == category.id
    assert resp.data["category_name"] == "Engineering"


@pytest.mark.django_db
def test_b1_resolve_subcategory_wins_with_both_params_and_still_labels_parent(
    price_manager_client,
):
    """P5 precedence unchanged: subcategory price wins, parent label still present."""
    category, subcategory, _ = _catalog_fixture()
    _create_price(scope_type="category", category=category, price_paise=50000)
    _create_price(scope_type="subcategory", subcategory=subcategory, price_paise=80000)

    resp = price_manager_client.get(
        RESOLVE, {"category": category.id, "subcategory": subcategory.id}
    )
    assert resp.status_code == 200, resp.content
    assert resp.data["price_paise"] == 80000
    assert resp.data["scope_type"] == "subcategory"
    assert resp.data["category"] == category.id
    assert resp.data["category_name"] == "Engineering"


@pytest.mark.django_db
def test_b1_resolve_category_scope_response_unchanged(price_manager_client):
    """Category-scoped resolve keeps the category set and subcategory null (B1)."""
    category, _, _ = _catalog_fixture()
    _create_price(scope_type="category", category=category, price_paise=55000)

    resp = price_manager_client.get(RESOLVE, {"category": category.id})
    assert resp.status_code == 200, resp.content
    assert resp.data["scope_type"] == "category"
    assert resp.data["category"] == category.id
    assert resp.data["category_name"] == "Engineering"
    assert resp.data["subcategory"] is None
    assert resp.data["subcategory_name"] is None


# --- B4: authenticated reads, permission-gated writes ------------------------


@pytest.mark.django_db
def test_b4_authenticated_non_manager_can_read_catalog_details(
    employee_client,
    employer_client,
    subadmin_none_client,
    catalog_manager_client,
):
    """B4: detail reads are IsAuthenticated-only for every authenticated role;
    writes still require manage_categories (403 otherwise)."""
    category, subcategory, skill = _catalog_fixture()
    readers = (employee_client, employer_client, subadmin_none_client)
    reads = (
        (f"{CATEGORIES}/{category.id}", "Engineering"),
        (f"{SUBCATEGORIES}/{subcategory.id}", "Software Developer"),
        (f"{SKILLS}/{skill.id}", "Python"),
    )

    for client in readers:
        for url, expected_name in reads:
            resp = client.get(url)
            assert resp.status_code == 200, (client, url, resp.content)
            assert resp.data["name"] == expected_name

    for client in readers:
        for url in (
            f"{CATEGORIES}/{category.id}",
            f"{SUBCATEGORIES}/{subcategory.id}",
            f"{SKILLS}/{skill.id}",
        ):
            resp = client.patch(url, {"name": "Hacked"}, format="json")
            assert resp.status_code == 403, (client, url, resp.content)

    # Control: a manage_categories holder still writes (403 is not accidental).
    for url in (
        f"{CATEGORIES}/{category.id}",
        f"{SUBCATEGORIES}/{subcategory.id}",
        f"{SKILLS}/{skill.id}",
    ):
        resp = catalog_manager_client.patch(url, {"name": "Updated"}, format="json")
        assert resp.status_code == 200, (url, resp.content)


# --- B5: category slug updatable, unique, 409 on duplicate, 400 on blank ----


@pytest.mark.django_db
def test_b5_category_patch_updates_slug(catalog_manager_client):
    """B5: PATCH category slug changes the value in the response and the DB."""
    category = Category.objects.create(name="Engineering", slug="engineering")

    resp = catalog_manager_client.patch(
        f"{CATEGORIES}/{category.id}",
        {"slug": "software-engineering"},
        format="json",
    )
    assert resp.status_code == 200, resp.content
    assert resp.data["slug"] == "software-engineering"
    assert resp.data["name"] == "Engineering"

    category.refresh_from_db()
    assert category.slug == "software-engineering"
    # The old slug is free and the new slug is unique.
    assert not Category.objects.filter(slug="engineering").exists()
    assert Category.objects.filter(slug="software-engineering").count() == 1


@pytest.mark.django_db
def test_b5_category_patch_duplicate_slug_is_conflict_and_atomic(
    catalog_manager_client,
):
    """B5: PATCH to a duplicate slug is 409 and writes nothing (no partial update)."""
    Category.objects.create(name="Engineering", slug="engineering")
    second = Category.objects.create(name="Product", slug="product")

    resp = catalog_manager_client.patch(
        f"{CATEGORIES}/{second.id}",
        {"name": "Product Renamed", "slug": "engineering"},
        format="json",
    )
    assert resp.status_code == 409, resp.content

    second.refresh_from_db()
    assert second.slug == "product"
    # The atomic block rolled back the name change too.
    assert second.name == "Product"
    assert Category.objects.filter(slug="engineering").count() == 1
    assert Category.objects.filter(slug="product").count() == 1


@pytest.mark.django_db
@pytest.mark.parametrize(
    ("payload", "expected_fields"),
    [
        ({"name": "   "}, {"name"}),
        ({"slug": "   "}, {"slug"}),
        ({"name": "", "slug": ""}, {"name", "slug"}),
    ],
    ids=["blank-name", "blank-slug", "both-blank"],
)
def test_b5_category_patch_blank_name_or_slug_is_400_with_fields(
    catalog_manager_client, payload, expected_fields
):
    """B5: blank name/slug on PATCH is 400 with per-field errors and no write."""
    category = Category.objects.create(name="Engineering", slug="engineering")

    resp = catalog_manager_client.patch(
        f"{CATEGORIES}/{category.id}", payload, format="json"
    )
    assert resp.status_code == 400, resp.content
    fields = resp.data["fields"]
    assert expected_fields <= set(fields), (payload, fields)

    category.refresh_from_db()
    assert category.name == "Engineering"
    assert category.slug == "engineering"


# --- TD-fixall-001: record_audit fail_closed semantics ------------------------
# Default (fail_closed=False) audit failures are logged and swallowed so
# non-transactional callers never break; fail_closed=True re-raises so the
# surrounding transaction.atomic rolls back (proved end-to-end for catalog
# create and settings PATCH in their own test modules).


@pytest.mark.django_db
def test_record_audit_default_swallows_persistence_failure(monkeypatch):
    from apps.audit.models import AuditLog
    from apps.core.audit import record_audit

    def _boom(**kwargs):
        raise RuntimeError("simulated audit persistence failure")

    monkeypatch.setattr(AuditLog.objects, "create", _boom)

    # No fail_closed flag: must not raise, and nothing is persisted.
    record_audit(action="td_fixall.swallowed")
    assert not AuditLog.objects.filter(action_code="td_fixall.swallowed").exists()


@pytest.mark.django_db
def test_record_audit_fail_closed_reraises_persistence_failure(monkeypatch):
    from apps.audit.models import AuditLog
    from apps.core.audit import record_audit

    def _boom(**kwargs):
        raise RuntimeError("simulated audit persistence failure")

    monkeypatch.setattr(AuditLog.objects, "create", _boom)

    with pytest.raises(RuntimeError, match="simulated audit persistence failure"):
        record_audit(action="td_fixall.fail_closed", fail_closed=True)
