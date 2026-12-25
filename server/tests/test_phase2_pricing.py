"""Phase 2 pricing API contract tests (P1-P5) and price service invariants.

Frozen contract: ``docs/phase2-spec.md`` section 2.2 (P1-P5) plus the task
invariants for version assignment, retire-only updates, re-activation, 405
deletes, and resolution precedence/unavailability.

Test-and-report only: no production code is modified.
"""

from datetime import timedelta

import pytest
from django.contrib.auth import get_user_model
from django.utils import timezone

from apps.audit.models import AuditLog
from apps.catalog.models import Category, Subcategory
from apps.pricing.models import ProfilePrice

User = get_user_model()

PRICES = "/api/v1/pricing/profile-prices"
RESOLVE = "/api/v1/pricing/resolve"
PRICE_MANAGER_EMAIL = "phase2-price-manager@twodots.test"


def _iso(moment):
    return moment.isoformat()


def _create_price(
    *,
    scope_type,
    category=None,
    subcategory=None,
    price_paise,
    effective_from,
    version=1,
    is_active=True,
):
    return ProfilePrice.objects.create(
        scope_type=scope_type,
        category=category,
        subcategory=subcategory,
        price_paise=price_paise,
        currency="INR",
        effective_from=effective_from,
        version=version,
        is_active=is_active,
    )


@pytest.fixture
def scope(db):
    """A category/subcategory pair with no prices yet."""
    category = Category.objects.create(name="Engineering", slug="engineering")
    subcategory = Subcategory.objects.create(
        name="Software Developer",
        slug="software-developer",
        category=category,
    )
    return category, subcategory


@pytest.fixture
def priced(db, scope):
    """Multiple versions and an inactive version for list/precedence tests."""
    category, subcategory = scope
    now = timezone.now()
    _create_price(
        scope_type="category",
        category=category,
        price_paise=50000,
        effective_from=now - timedelta(days=2),
        version=1,
    )
    _create_price(
        scope_type="category",
        category=category,
        price_paise=60000,
        effective_from=now - timedelta(days=1),
        version=2,
    )
    _create_price(
        scope_type="subcategory",
        subcategory=subcategory,
        price_paise=80000,
        effective_from=now - timedelta(days=2),
        version=1,
    )
    _create_price(
        scope_type="subcategory",
        subcategory=subcategory,
        price_paise=90000,
        effective_from=now - timedelta(days=3),
        version=2,
        is_active=False,
    )
    return {
        "category": category,
        "subcategory": subcategory,
        "now": now,
    }


# --- P1: list ---------------------------------------------------------------


@pytest.mark.django_db
def test_price_list_requires_authentication(api):
    assert api.get(PRICES).status_code in (401, 403)


@pytest.mark.django_db
def test_price_list_returns_all_versions_with_scope_labels(employee_client, priced):
    resp = employee_client.get(PRICES)
    assert resp.status_code == 200, resp.content
    rows = resp.data["results"]
    # All versions (including retired) are listed; the fixture has 4 rows.
    assert len(rows) == 4
    required = {
        "id",
        "scope_type",
        "category",
        "subcategory",
        "category_name",
        "subcategory_name",
        "price_paise",
        "currency",
        "effective_from",
        "is_active",
        "version",
    }
    assert required <= set(rows[0])
    assert all(row["currency"] == "INR" for row in rows)
    # No candidate/contact/payment secrets in a price listing.
    assert "employee" not in rows[0]
    assert "contact" not in str(rows[0]).lower()


@pytest.mark.django_db
def test_price_list_scope_filters(priced, employee_client):
    category = priced["category"]
    subcategory = priced["subcategory"]

    by_scope = employee_client.get(PRICES, {"scope_type": "subcategory"})
    assert by_scope.status_code == 200
    assert {row["scope_type"] for row in by_scope.data["results"]} == {"subcategory"}

    by_category = employee_client.get(PRICES, {"category": category.id})
    assert by_category.status_code == 200
    assert {row["scope_type"] for row in by_category.data["results"]} == {"category"}

    by_subcategory = employee_client.get(PRICES, {"subcategory": subcategory.id})
    assert by_subcategory.status_code == 200
    assert {row["scope_type"] for row in by_subcategory.data["results"]} == {
        "subcategory"
    }

    inactive = employee_client.get(PRICES, {"is_active": "false"})
    assert inactive.status_code == 200
    assert len(inactive.data["results"]) == 1
    assert inactive.data["results"][0]["is_active"] is False


@pytest.mark.django_db
def test_price_list_rejects_non_integer_scope_filter(priced, employee_client):
    resp = employee_client.get(PRICES, {"category": "not-a-number"})
    assert resp.status_code == 400, resp.content
    assert "category" in (resp.data.get("error", {}).get("fields") or {})


@pytest.mark.django_db
def test_price_list_subcategory_row_resolves_parent_category_name(
    priced, employee_client
):
    """TD-fixall-001: subcategory-scoped list rows carry the parent category name.

    Such rows have ``category=NULL`` by design, so ``category_name`` must be
    resolved through ``subcategory.category`` (non-null), matching the
    resolve serializer; category-scoped rows are unchanged.
    """
    category = priced["category"]
    resp = employee_client.get(PRICES, {"scope_type": "subcategory"})
    assert resp.status_code == 200, resp.content
    rows = resp.data["results"]
    assert rows  # the priced fixture seeds two subcategory rows
    for row in rows:
        assert row["category"] is None
        assert row["category_name"] is not None
        assert row["category_name"] == category.name
        assert row["subcategory_name"] == "Software Developer"

    cat_resp = employee_client.get(PRICES, {"scope_type": "category"})
    assert cat_resp.status_code == 200, cat_resp.content
    for row in cat_resp.data["results"]:
        assert row["category"] == category.id
        assert row["category_name"] == category.name
        assert row["subcategory_name"] is None


# --- P2: create a new price version -----------------------------------------


@pytest.mark.django_db
def test_price_create_assigns_version_one_and_records_actor(
    price_manager_client,
):
    category = Category.objects.create(name="Engineering", slug="engineering")
    payload = {
        "scope_type": "category",
        "category": category.id,
        "price_paise": 12345,
        "effective_from": _iso(timezone.now() + timedelta(days=30)),
    }
    resp = price_manager_client.post(PRICES, payload, format="json")
    assert resp.status_code == 201, resp.content
    assert resp.data["version"] == 1
    assert resp.data["currency"] == "INR"
    assert resp.data["price_paise"] == 12345
    assert resp.data["is_active"] is True
    assert resp.data["changed_by"] == User.objects.get(email=PRICE_MANAGER_EMAIL).id
    assert AuditLog.objects.filter(
        action_code="pricing.price.created",
        target_id=str(resp.data["id"]),
    ).exists()


@pytest.mark.django_db
def test_price_create_second_version_is_max_plus_one_and_history_immutable(
    price_manager_client, scope
):
    category, _ = scope
    first_effective = timezone.now() + timedelta(days=30)
    first = price_manager_client.post(
        PRICES,
        {
            "scope_type": "category",
            "category": category.id,
            "price_paise": 100000,
            "effective_from": _iso(first_effective),
        },
        format="json",
    )
    assert first.status_code == 201, first.content
    assert first.data["version"] == 1
    first_id = first.data["id"]

    second = price_manager_client.post(
        PRICES,
        {
            "scope_type": "category",
            "category": category.id,
            "price_paise": 125000,
            "effective_from": _iso(first_effective + timedelta(days=1)),
        },
        format="json",
    )
    assert second.status_code == 201, second.content
    assert second.data["version"] == 2

    first_row = ProfilePrice.objects.get(pk=first_id)
    assert first_row.version == 1
    assert first_row.price_paise == 100000  # historical row unchanged
    assert second.data["price_paise"] == 125000


@pytest.mark.django_db
def test_price_create_duplicate_effective_from_is_conflict(price_manager_client, scope):
    category, _ = scope
    effective = timezone.now() + timedelta(days=30)
    payload = {
        "scope_type": "category",
        "category": category.id,
        "price_paise": 100000,
        "effective_from": _iso(effective),
    }
    assert price_manager_client.post(PRICES, payload, format="json").status_code == 201
    duplicate = price_manager_client.post(PRICES, payload, format="json")
    assert duplicate.status_code == 409, duplicate.content
    assert duplicate.data["error"]["code"] == "duplicate_effective_from"


@pytest.mark.django_db
def test_price_create_validates_scope_shape_and_bounds(price_manager_client, scope):
    category, subcategory = scope
    effective = _iso(timezone.now() + timedelta(days=30))

    # price_paise must be > 0
    zero = price_manager_client.post(
        PRICES,
        {
            "scope_type": "category",
            "category": category.id,
            "price_paise": 0,
            "effective_from": effective,
        },
        format="json",
    )
    assert zero.status_code == 400, zero.content

    # category scope must not carry a subcategory
    mixed = price_manager_client.post(
        PRICES,
        {
            "scope_type": "category",
            "category": category.id,
            "subcategory": subcategory.id,
            "price_paise": 1000,
            "effective_from": effective,
        },
        format="json",
    )
    assert mixed.status_code == 400, mixed.content

    # subcategory scope must not carry a category
    mixed_sub = price_manager_client.post(
        PRICES,
        {
            "scope_type": "subcategory",
            "category": category.id,
            "subcategory": subcategory.id,
            "price_paise": 1000,
            "effective_from": effective,
        },
        format="json",
    )
    assert mixed_sub.status_code == 400, mixed_sub.content

    # missing effective_from
    missing_effective = price_manager_client.post(
        PRICES,
        {
            "scope_type": "category",
            "category": category.id,
            "price_paise": 1000,
        },
        format="json",
    )
    assert missing_effective.status_code == 400, missing_effective.content

    # invalid scope type
    invalid_scope = price_manager_client.post(
        PRICES,
        {
            "scope_type": "portfolio",
            "category": category.id,
            "price_paise": 1000,
            "effective_from": effective,
        },
        format="json",
    )
    assert invalid_scope.status_code == 400, invalid_scope.content


@pytest.mark.django_db
def test_price_create_subcategory_scope_assigns_version_one(
    price_manager_client, scope
):
    _, subcategory = scope
    payload = {
        "scope_type": "subcategory",
        "subcategory": subcategory.id,
        "price_paise": 90000,
        "effective_from": _iso(timezone.now() + timedelta(days=30)),
    }
    resp = price_manager_client.post(PRICES, payload, format="json")
    assert resp.status_code == 201, resp.content
    assert resp.data["scope_type"] == "subcategory"
    assert resp.data["category"] is None
    assert resp.data["subcategory"] == subcategory.id
    assert resp.data["version"] == 1
    row = ProfilePrice.objects.get(pk=resp.data["id"])
    # Scope/reference consistency: a subcategory price carries no category FK.
    assert row.category_id is None
    assert row.subcategory_id == subcategory.id


@pytest.mark.django_db
def test_price_create_requires_manage_profile_prices(
    employee_client,
    employer_client,
    subadmin_none_client,
    catalog_manager_client,
    scope,
):
    category, _ = scope
    payload = {
        "scope_type": "category",
        "category": category.id,
        "price_paise": 1000,
        "effective_from": _iso(timezone.now() + timedelta(days=30)),
    }
    for client in (
        employee_client,
        employer_client,
        subadmin_none_client,
        catalog_manager_client,
    ):
        assert client.post(PRICES, payload, format="json").status_code == 403


# --- P3: retire-only update / re-activation ---------------------------------


@pytest.mark.django_db
def test_price_patch_retire_is_allowed_and_audited(price_manager_client, scope):
    category, _ = scope
    price = _create_price(
        scope_type="category",
        category=category,
        price_paise=100000,
        effective_from=timezone.now() + timedelta(days=30),
        version=1,
    )
    resp = price_manager_client.patch(
        f"{PRICES}/{price.id}", {"is_active": False}, format="json"
    )
    assert resp.status_code == 200, resp.content
    assert resp.data["is_active"] is False
    price.refresh_from_db()
    assert price.is_active is False
    assert price.price_paise == 100000  # untouched
    assert AuditLog.objects.filter(
        action_code="pricing.price.retired",
        target_id=str(price.id),
    ).exists()


@pytest.mark.django_db
def test_price_patch_reactivate_is_conflict(price_manager_client, scope):
    category, _ = scope
    price = _create_price(
        scope_type="category",
        category=category,
        price_paise=100000,
        effective_from=timezone.now() + timedelta(days=30),
        version=1,
    )
    assert (
        price_manager_client.patch(
            f"{PRICES}/{price.id}", {"is_active": False}, format="json"
        ).status_code
        == 200
    )
    resp = price_manager_client.patch(
        f"{PRICES}/{price.id}", {"is_active": True}, format="json"
    )
    assert resp.status_code == 409, resp.content
    assert resp.data["error"]["code"] == "use_new_version"
    price.refresh_from_db()
    assert price.is_active is False


@pytest.mark.django_db
def test_price_patch_immutable_fields_return_400(price_manager_client, scope):
    category, _ = scope
    price = _create_price(
        scope_type="category",
        category=category,
        price_paise=100000,
        effective_from=timezone.now() + timedelta(days=30),
        version=1,
    )
    for payload in (
        {"price_paise": 1},
        {"currency": "USD"},
        {"scope_type": "subcategory"},
        {"category": category.id},
        {"subcategory": None},
        {"version": 2},
        {"effective_from": _iso(timezone.now() + timedelta(days=31))},
    ):
        resp = price_manager_client.patch(
            f"{PRICES}/{price.id}", payload, format="json"
        )
        assert resp.status_code == 400, (payload, resp.content)
    price.refresh_from_db()
    assert price.price_paise == 100000
    assert price.version == 1
    assert price.is_active is True


@pytest.mark.django_db
def test_price_delete_is_not_supported_and_returns_405(price_manager_client, scope):
    category, _ = scope
    price = _create_price(
        scope_type="category",
        category=category,
        price_paise=100000,
        effective_from=timezone.now() + timedelta(days=30),
        version=1,
    )
    resp = price_manager_client.delete(f"{PRICES}/{price.id}")
    assert resp.status_code == 405, resp.content
    assert resp.data["error"]["code"] == "price_immutable"
    price.refresh_from_db()
    assert price.pk is not None
    assert price.is_active is True


@pytest.mark.django_db
def test_price_patch_and_delete_require_manage_profile_prices(
    employee_client, subadmin_none_client, catalog_manager_client, scope
):
    category, _ = scope
    price = _create_price(
        scope_type="category",
        category=category,
        price_paise=100000,
        effective_from=timezone.now() + timedelta(days=30),
        version=1,
    )
    url = f"{PRICES}/{price.id}"
    for client in (employee_client, subadmin_none_client, catalog_manager_client):
        assert client.patch(url, {"is_active": False}, format="json").status_code == 403
        assert client.delete(url).status_code == 403


# --- P5: resolve (subcategory precedence / category fallback / 409) ----------


@pytest.mark.django_db
def test_resolve_prefers_subcategory_over_category(price_manager_client, scope):
    category, subcategory = scope
    now = timezone.now()
    _create_price(
        scope_type="category",
        category=category,
        price_paise=50000,
        effective_from=now - timedelta(days=1),
        version=1,
    )
    _create_price(
        scope_type="subcategory",
        subcategory=subcategory,
        price_paise=80000,
        effective_from=now - timedelta(days=1),
        version=1,
    )
    resp = price_manager_client.get(
        RESOLVE, {"category": category.id, "subcategory": subcategory.id}
    )
    assert resp.status_code == 200, resp.content
    assert resp.data["price_paise"] == 80000
    assert resp.data["scope_type"] == "subcategory"
    assert resp.data["currency"] == "INR"
    assert resp.data["subcategory"] == subcategory.id
    assert resp.data["subcategory_name"] == "Software Developer"


@pytest.mark.django_db
def test_resolve_falls_back_to_category_price(price_manager_client, scope):
    category, subcategory = scope
    _create_price(
        scope_type="category",
        category=category,
        price_paise=55000,
        effective_from=timezone.now() - timedelta(days=1),
        version=1,
    )
    resp = price_manager_client.get(
        RESOLVE, {"category": category.id, "subcategory": subcategory.id}
    )
    assert resp.status_code == 200, resp.content
    assert resp.data["price_paise"] == 55000
    assert resp.data["scope_type"] == "category"


@pytest.mark.django_db
def test_resolve_with_subcategory_only(price_manager_client, scope):
    _, subcategory = scope
    _create_price(
        scope_type="subcategory",
        subcategory=subcategory,
        price_paise=81000,
        effective_from=timezone.now() - timedelta(days=1),
        version=1,
    )
    resp = price_manager_client.get(RESOLVE, {"subcategory": subcategory.id})
    assert resp.status_code == 200, resp.content
    assert resp.data["price_paise"] == 81000
    assert resp.data["scope_type"] == "subcategory"
    assert resp.data["subcategory"] == subcategory.id


@pytest.mark.django_db
def test_resolve_with_category_only(price_manager_client, scope):
    category, _ = scope
    _create_price(
        scope_type="category",
        category=category,
        price_paise=52000,
        effective_from=timezone.now() - timedelta(days=1),
        version=1,
    )
    resp = price_manager_client.get(RESOLVE, {"category": category.id})
    assert resp.status_code == 200, resp.content
    assert resp.data["price_paise"] == 52000
    assert resp.data["scope_type"] == "category"
    assert resp.data["category"] == category.id


@pytest.mark.django_db
def test_resolve_returns_409_when_nothing_is_resolvable(price_manager_client, scope):
    category, subcategory = scope
    resp = price_manager_client.get(
        RESOLVE, {"category": category.id, "subcategory": subcategory.id}
    )
    assert resp.status_code == 409, resp.content
    assert resp.data["error"]["code"] == "price_unavailable"


@pytest.mark.django_db
def test_resolve_ignores_future_effective_until_effective(price_manager_client, scope):
    category, subcategory = scope
    now = timezone.now()
    _create_price(
        scope_type="category",
        category=category,
        price_paise=70000,
        effective_from=now + timedelta(days=1),
        version=1,
    )
    before = price_manager_client.get(
        RESOLVE,
        {"category": category.id, "subcategory": subcategory.id, "at": _iso(now)},
    )
    assert before.status_code == 409, before.content
    assert before.data["error"]["code"] == "price_unavailable"

    after = price_manager_client.get(
        RESOLVE,
        {
            "category": category.id,
            "subcategory": subcategory.id,
            "at": _iso(now + timedelta(days=2)),
        },
    )
    assert after.status_code == 200, after.content
    assert after.data["price_paise"] == 70000
    assert after.data["scope_type"] == "category"
