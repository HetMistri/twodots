# Twodots — Phase 2 Specification: Categories, Skills, Profile Pricing, and Platform Settings

**Document:** `docs/phase2-spec.md`
**Project:** Twodots Recruitment & Talent Discovery Platform
**Status:** Implemented — Phase 2 tasks 2.1–2.8 complete (2026-12-25); see "Implemented deviations" subsection below for accepted deviations/deferrals (B7, P1, `allowed_cv_types` consumption)
**Companion documents:** `docs/PROJECT.md`, `docs/BUSINESS_RULES.md`, `docs/ARCHITECTURE.md`, `docs/IMPLEMENTATION_PLAN.md`, `docs/OPEN_QUESTIONS.md`
**Implementation scope:** `docs/IMPLEMENTATION_PLAN.md` §6, tasks 2.1–2.8, Gate G2
**Author role:** Principal Systems Architect (read-only RFC; implementation by `@coder` under an orchestrator task contract)

---

## Summary

Phase 2 makes all commercial values and master data administrable, validated, versioned, and never hardcoded: categories, subcategories, and skills (with deactivation, not deletion); profile prices with versioning, effective dates, and subcategory-over-category precedence; and a singleton `PlatformSetting` with append-only revisions for upload limits, support email, and other non-secret settings. The data models already exist from Phase 0 (`apps/catalog/models.py`, `apps/pricing/models.py`, `apps/core/models.py`); Phase 2 adds the service layer, CRUD APIs, permission enforcement, price-resolution contract, and admin UI requirements. No business rules are invented here; open decisions (OQ-006 NFR targets, OQ-014 final upload limits, OQ-028 ML confidence/override UX) remain unresolved and are explicitly listed.

---

## Evidence

Repository-specific claims below are backed by direct file reads (file:line). Items marked *unverified* come from documentation only and were not confirmed against running code.

**Approved business requirements (authoritative):**
- `docs/BUSINESS_RULES.md` §5 category/pricing rules BR-CAT-001–007 (lines 183–233): price source, versioning, unpriced-profile guard, subcategory-over-category precedence, no profile-specific overrides.
- `docs/BUSINESS_RULES.md` §6 cart rules BR-CART-001–007 (lines 237–282): cart ownership, eligible profiles only, duplicate idempotency, backend price resolution, price-change handling at checkout, no protected data in cart, already-purchased guard.
- `docs/BUSINESS_RULES.md` §2 BR-GEN-005 (lines 60–64): commercial values configurable, never hardcoded; BR-GEN-002 backend authorization (lines 34–38); BR-GEN-003 auditability (lines 40–42).
- `docs/PROJECT.md` §4.3 (lines 156–166) and §7 (lines 291–346): category-driven pricing, historical purchase integrity, Razorpay fees as platform-side costs.
- `docs/IMPLEMENTATION_PLAN.md` §6 (lines 155–179): Phase 2 tasks 2.1–2.8 and exit criteria (lines 172–178); Gate G2 (line 52) requires OBR-022 and OQ-025 resolved before Phase 2/3 code; OQ-006, OQ-014, OQ-028 remain open.

**Current implementation (verified by reading source):**
- `server/server/settings/base.py:46–67`: `INSTALLED_APPS` includes `apps.core`, `apps.audit`, `apps.accounts`, `apps.catalog`, `apps.pricing`, `apps.employees`, `apps.employers`.
- `server/apps/catalog/models.py:18–96`: `Category`, `Subcategory`, `Skill` models exist with `is_active`, unique slugs, `manage_categories` permission on `Category.Meta`, and `deactivate_subcategories_on_category_delete` custom `on_delete` (deactivate, not delete). Migration `0002_alter_subcategory_category.py` applied this correction. No serializers, views, or URL module exist for `catalog`.
- `server/apps/pricing/models.py:9–145`: `ProfilePrice` model exists with scope_type/category/subcategory, price_paise, currency `INR`, effective_from, is_active, version, changed_by; immutability enforced in `save()`; DB check constraints and scope/version/effective_from uniqueness. Migration `0002_alter_profileprice_category_and_more.py` corrected FKs to `PROTECT` and added constraints. No serializers, views, or URL module exist for `pricing`.
- `server/apps/core/models.py:22–171`: `PlatformSetting` singleton (pk=1) with `cv_max_size_bytes`, `ticket_attachment_max_size_bytes`, `allowed_cv_types`, `support_email`, `ticket_attachments_enabled`, `ticket_sla_note`, `updated_by`; `SettingRevision` append-only snapshot model; `manage_platform_settings` permission; defaults 5 MB CV/ticket limits, range 1–20 MB, allowed types pdf/docx.
- `server/apps/core/permissions.py:1–102`: `PERMISSION_CATALOGUE` (23 codenames incl. `manage_categories`, `manage_profile_prices`, `manage_platform_settings`); `HasNamedPermission`, `IsRole`/`IsSuperadmin`/`IsEmployer`/`IsEmployee`/`IsSubadmin` classes; `assignable_codenames()` gates assignment to existing Django permissions.
- `server/apps/core/api_urls.py:1–8`: only `api-root` and `apps.accounts.urls` wired; no catalog/pricing/platform-settings endpoints.
- `server/server/urls.py:1–10`: `admin/`, `healthz`, `api/v1/` only.

**Unverified (documentation only, not confirmed against code/runtime):**
- Whether `makemigrations --check` is currently clean for catalog/pricing/core after the uncommitted model edits shown in `git status` (*unverified*).
- Whether any tests exist for catalog/pricing/platform-settings (*unverified*; no test files were inspected).
- Frontend state: React client is the Vite starter; no catalog/pricing/settings screens implemented (*unverified*; not inspected).

**Note on provenance:** this spec reconstructs Phase 2 from the approved documents above. The original TD-phase2-spec-001 conversation content was not available in this session; where it would have added detail (e.g., exact serializer field lists, exact test-case enumeration), this spec states the requirement and marks implementation-level detail as an assumption to be confirmed by `@coder`/`@orchestrator`. Nothing here overrides `docs/PROJECT.md`, `docs/BUSINESS_RULES.md`, or `docs/ARCHITECTURE.md`.

---

## RFC — Phase 2 Specification

### 1. Problem & Constraints

**Problem.** Commercial values and master data (categories, subcategories, skills, profile prices, platform settings such as upload limits and support email) are not yet administrable through the API. Phase 0 created the data models but no service layer, CRUD APIs, permission enforcement, price-resolution contract, or admin UI. Without Phase 2, prices cannot be configured without code changes (violating BR-GEN-005), unpriced profiles could leak into carts (violating BR-CAT-006), and category/subcategory deactivation must not cascade-delete referenced data (violating the Phase 0 remediation in `docs/ARCHITECTURE.md` §6.4).

**Hard constraints (non-negotiable):**
- No hardcoded price or default price fallback anywhere in frontend or backend (BR-GEN-005, BR-CAT-006).
- Backend is the sole price authority; the client may display but never compute or authorize the final price (BR-CAT-003).
- Money: integer paise, currency `INR` only; no floats (D7, BR-PAY-001).
- Price precedence: subcategory price overrides active category fallback; if neither applies, the profile is not purchasable (OBR-022, BR-CAT-007).
- Unconfirmed ML category suggestions are never priced (D30, BR-CAT-003) — enforced by the price resolver requiring a confirmed active category on the employee profile.
- Deleting a `Category` deactivates (not deletes) referencing `Subcategory` rows and severs the FK; `ProfilePrice` FKs use `PROTECT` (`docs/ARCHITECTURE.md` §6.4, migrations 0002).
- Every price/category/setting write is audited and revisioned (BR-GEN-003, BR-ADM-007, D10).
- Deny-by-default permissions; Superadmin bypasses groups; Subadmin access is the union of assigned group permissions (BR-PER-005, D3).
- Protected candidate data never appears in catalog/pricing responses (BR-CAN-006, D11).

**Soft constraints (preferences):**
- Timeline: 2 sprints (*assumption*, not an approved schedule).
- Team familiarity: Django/DRF patterns already in use; no new service or infrastructure (architecture goals `docs/ARCHITECTURE.md` §1.1).
- Price resolution is synchronous (no Celery required for Phase 2 reads); asynchronous work (validation/ML) belongs to Phase 3.

**Product decisions needing approval (flagged, not assumed):** none in Phase 2 beyond those already approved (OBR-022 resolved). Pricing rules are approved; do not renegotiate in this spec.

### 2. System Design & Contracts

#### 2.1 Data models

All Phase 2 models already exist from Phase 0; Phase 2 adds no new tables, only API/service surface and (optionally) additive indexes. Verified: `catalog` migrations through `0003`, `pricing` through `0003`, `core` models include `PlatformSetting`/`SettingRevision`.

**Existing models (no schema change required for Phase 2):**

`apps/catalog/models.py:18–96`
- `Category`: `name`, `slug` (unique), `is_active`; `manage_categories` permission; non-blank check constraint; ordering by name.
- `Subcategory`: `name`, `slug` (unique), `is_active`, `category` FK (nullable, custom `on_delete` that deactivates + severs FK); non-blank check constraint.
- `Skill`: `name`, `slug` (unique), `is_active`; non-blank check constraint. (*Assumption:* skill CRUD reuses `manage_categories` per BR-CAT-001 and `ARCHITECTURE.md` §7.2; a separate `manage_skills` codename is not in the catalogue.)

`apps/pricing/models.py:9–145`
- `ProfilePrice`: `scope_type` (`category`/`subcategory`), `category` FK (`PROTECT`), `subcategory` FK (`PROTECT`), `price_paise` (PositiveBigInteger), `currency` (fixed `INR`), `effective_from`, `is_active`, `version`, `changed_by`. Immutability of `price_paise`/`currency`/`scope_type`/`category`/`subcategory`/`version` once a row exists (enforced in `save()`); corrections published as new rows/versions. Constraints: scope_type valid, price > 0, currency = `INR`, scope/references consistency, unique (`scope_type`, `category_id`, `subcategory_id`, `version`) and unique (`scope_type`, `category_id`, `subcategory_id`, `effective_from`).

`apps/core/models.py:22–171`
- `PlatformSetting`: singleton (`pk=1`), `cv_max_size_bytes` (1–20 MB, default 5 MB), `ticket_attachment_max_size_bytes` (1–20 MB, default 5 MB), `allowed_cv_types` (non-empty list, default `["pdf","docx"]`), `support_email`, `ticket_attachments_enabled`, `ticket_sla_note`, `updated_by`.
- `SettingRevision`: append-only snapshot (`revision` unique, `values` JSON, `changed_keys`, `changed_by`, `change_reason`, `changed_at`); `save()`/`delete()` reject updates/deletes.

**Planned additive schema detail (*assumption, to be confirmed in migrations*):**
- Indexes to support price resolution and catalog listing: `catalog_category(is_active, name)`, `catalog_subcategory(category_id, is_active, name)`, `pricing_profileprice(scope_type, category_id, subcategory_id, is_active, effective_from)`. These are additive and backward-compatible.

#### 2.2 API contracts

Base path `/api/v1`. JSON only; session cookie + CSRF (`X-CSRFToken`) for state-changing requests. Errors use the DRF envelope `{"code", "message", "fields"}` pending E-code mapping (`docs/design/SAAS_UI_POLICY.md` §8; alignment still pending from Phase 1).

All write endpoints require the named permission via `HasNamedPermission`; object-level ownership is derived from `request.user`; client-supplied IDs are never trusted for scoping.

| # | Endpoint | Method | Access | Purpose |
|---|---|---|---|---|
| C1 | `/catalog/categories` | GET | authenticated | List active categories (id, name, slug, is_active) |
| C2 | `/catalog/categories` | POST | `manage_categories` | Create category |
| C3 | `/catalog/categories/{id}` | PATCH | `manage_categories` | Update category (name/slug/is_active); deactivation allowed |
| C4 | `/catalog/categories/{id}` | DELETE | `manage_categories` | Hard-delete not supported: deactivate via `is_active=false` (`ARCH §6.4` behavior) |
| S1 | `/catalog/subcategories` | GET | authenticated | List subcategories (id, name, slug, category, is_active) |
| S2 | `/catalog/subcategories` | POST | `manage_categories` | Create subcategory |
| S3 | `/catalog/subcategories/{id}` | PATCH | `manage_categories` | Update subcategory |
| Sk1 | `/catalog/skills` | GET | authenticated | List skills |
| Sk2 | `/catalog/skills` | POST | `manage_categories` | Create skill |
| Sk3 | `/catalog/skills/{id}` | PATCH | `manage_categories` | Update skill |
| P1 | `/pricing/profile-prices` | GET | authenticated | List profile prices with scope filters |
| P2 | `/pricing/profile-prices` | POST | `manage_profile_prices` | Create a new price version |
| P3 | `/pricing/profile-prices/{id}` | PATCH | `manage_profile_prices` | Only `is_active` may toggle (retire); all other fields immutable |
| P4 | `/pricing/profile-prices/{id}` | DELETE | `manage_profile_prices` | Hard-delete not supported: retire via `is_active=false` |
| P5 | `/pricing/resolve/{employee_id}` | GET | employer (cart context) or authenticated admin | Backend-resolved active price for the employee's confirmed category/subcategory; returns `price_paise`, `currency`, `version`, `scope_type`, `category`/`subcategory` labels, or 409 "price unavailable" when none resolvable (BR-CAT-006) |
| ST1 | `/platform/settings` | GET | authenticated | Read singleton PlatformSetting (non-secret fields only) |
| ST2 | `/platform/settings` | PATCH | `manage_platform_settings` | Update singleton; creates a `SettingRevision` snapshot (audited) |
| ST3 | `/platform/settings/revisions` | GET | `manage_platform_settings` | List append-only revisions |

**P2 Create profile price**
Request:
```json
{
  "scope_type": "subcategory",
  "subcategory": 7,
  "price_paise": 100000,
  "effective_from": "2026-12-25T00:00:00Z"
}
```
Response (201): created `ProfilePrice` with `version` assigned by the service (max version + 1 for the scope).
Errors: 400 validation, 403 permission, 409 duplicate scope/version or scope/effective_from.

**P5 Resolve price**
Request: `GET /api/v1/pricing/resolve/{employee_id}/`
Response (200):
```json
{
  "employee": 42,
  "price_paise": 100000,
  "currency": "INR",
  "version": 3,
  "scope_type": "subcategory",
  "category": "IT",
  "subcategory": "Software Developer"
}
```
Response (409): `{"code": "price_unavailable", ...}` when no confirmed active category or no resolvable active price (BR-CAT-006).

**ST2 Update platform setting**
Request:
```json
{
  "cv_max_size_bytes": 5242880,
  "support_email": "support@twodots.com"
}
```
Response (200): updated singleton; a new `SettingRevision` is created in the same transaction.

#### 2.3 Async contracts (Celery)

None required for Phase 2 core scope: catalog CRUD, price creation, and price resolution are synchronous. Price resolution must be fast enough for preview/cart display (proposed NFR target OQ-006: search p95 < 300 ms — *open, not a Phase 2 commitment*).

Future: a Celery task could notify carts of price changes, but that is out of Phase 2 scope; checkout revalidates prices synchronously (Phase 5 task 5.2).

#### 2.4 Permissions & audit

Permission table (deny by default; Superadmin bypasses role-based checks):

| Endpoint group | Required permission | Roles | Object check |
|---|---|---|---|
| Catalog read (C1, S1, Sk1) | none beyond `IsAuthenticated` | all authenticated | none (public master data) |
| Catalog write (C2–C4, S2–S3, Sk2–Sk3) | `manage_categories` | Superadmin; Subadmin with group grant | none (master data, not user-owned) |
| Price read (P1, P5) | none beyond `IsAuthenticated` | all authenticated | P5 scoped to employee context; no protected fields returned |
| Price write (P2, P3) | `manage_profile_prices` | Superadmin; Subadmin with group grant | `changed_by = request.user` recorded |
| Settings read (ST1) | none beyond `IsAuthenticated` | all authenticated | none |
| Settings write/revisions (ST2, ST3) | `manage_platform_settings` | Superadmin; Subadmin with group grant | `updated_by = request.user`; revision actor recorded |

Audit requirements (BR-AUD-001, BR-ADM-007):
- `category.created/updated/deactivated`, `subcategory.created/updated`, `skill.created/updated`
- `price.created`, `price.retired` (`is_active` toggle), with scope/version/price metadata (no CV/contact data)
- `platform_setting.updated` with changed keys; revision snapshot links actor + reason
- Audit metadata never contains secrets, CV contents, or protected candidate contact details (BR-AUD-005, `ARCHITECTURE.md` §6.10)

Object-level enforcement: catalog/pricing/settings are not user-owned resources; authorization is role/permission-level (D3). Where an endpoint references an employee (P5 resolve), the employee row is read-only and no protected data is returned.

### 3. Compatibility

**API backward compatibility:** All Phase 2 endpoints are additive under `/api/v1/catalog/*`, `/api/v1/pricing/*`, `/api/v1/platform/*`. No existing endpoint is modified, renamed, or removed. No version bump required (additive; document as v1 additive).

**Migration sequencing (expand → backfill → contract):** Phase 2 requires no model schema changes (models exist). If additive indexes are added, they are created in a single additive migration per app (`catalog` 0004, `pricing` 0004). No backfill needed (no new required fields; defaults apply). No contract changes.

**Rollback compatibility at each step:** All migrations are reversible (`AddIndex` reversible; no field removals, no `on_delete` changes, no data deletion). Rollback: `python manage.py migrate <app> <previous_migration>`. Data: historical price versions and setting revisions are append-only and never deleted; rolling back code does not remove financial/audit history.

**Feature flags:** None required; endpoints are permission-gated (deny by default), so incomplete work is unreachable without the relevant permission.

### 4. Trade-offs & Rejected Alternatives

| Approach | Latency | Complexity | Maintainability | Migration Risk | Verdict |
|---|---|---|---|---|---|
| A: Service-backed price resolution with subcategory-precedence, version snapshot, unpriced guard; admin CRUD APIs; PlatformSetting singleton + revisions | Low (sync DB lookup) | Medium | High (data-driven, matches BR-CAT/OBR-022) | Low (additive, existing models) | ✅ Chosen |
| B: Hardcoded prices / client-computed price | Low | Low | Low (violates BR-GEN-005, BR-CAT-003) | None | ❌ Rejected — commercial values must be configurable, never hardcoded |
| C: Profile-specific manual price overrides | Low | Low | Low (violates BR-CAT-007 "no profile-specific overrides") | None | ❌ Rejected |
| D: CASCADE delete on Category → Subcategory | Low | Low | Low (violates `ARCH §6.4` deactivation rule; data loss) | High | ❌ Rejected — deactivate, not delete |
| E: Platform settings as environment variables only (no DB singleton) | Low | Low | Medium (requires deploy to change limits) | None | ❌ Rejected — D10 approves typed singleton + `SettingRevision`; upload limits/support email must be administrable without deploys |
| F: Async/Celery price resolution | Higher | Higher | Lower for a sync read path | Low | ❌ Rejected for Phase 2 — resolution is a synchronous DB lookup; Celery belongs to Phase 3 upload/ML |

### 5. Phased Implementation Plan with Ownership

Ownership: `@backend` (Django/Django REST Framework), `@frontend` (React screens), `@database` (migration review), `@integration` (tests). One writer per file. Phases 5.1–5.4 are sequential (each builds on the service/API layer); 5.6 frontend is parallel-safe with 5.1–5.4 (disjoint write sets: `client/` vs `server/`); 5.7 tests depend on 5.1–5.4.

| Phase | Files to create/modify | Owner | Dependencies | Verification |
|---|---|---|---|---|
| 5.1 Task 2.1 — Catalog CRUD | Create: `server/apps/catalog/serializers.py`, `server/apps/catalog/views.py`, `server/apps/catalog/api_urls.py`. Modify: `server/server/urls.py` (include catalog urls); `server/apps/catalog/models.py` (additive indexes only, *assumption*) | `@backend` | catalog models exist (verified) | `makemigrations --check --dry-run`, `pytest apps/catalog/tests/`, permission matrix |
| 5.2 Task 2.2 — ProfilePrice service + CRUD | Create: `server/apps/pricing/services.py` (`resolve_price`, `create_price_version`, retire-by-`is_active`), `server/apps/pricing/serializers.py`, `server/apps/pricing/views.py`, `server/apps/pricing/api_urls.py`. Modify: `server/server/urls.py` (include pricing urls) | `@backend` | pricing model exists (verified); catalog FKs | `pytest apps/pricing/tests/`, price-resolution edge cases (unpriced → 409, subcategory precedence, version immutability via `save()`) |
| 5.3 Task 2.3 — Permission wiring | Modify: wire `HasNamedPermission`/`required_permission` on all Phase 2 views (`server/apps/core/permissions.py` unchanged — codenames `manage_categories`, `manage_profile_prices`, `manage_platform_settings` already declared in model `Meta` and `PERMISSION_CATALOGUE`) | `@backend` | 5.1, 5.2 | Parametrized role×permission matrix tests; deny-by-default; IDOR checks |
| 5.4 Task 2.4 — PlatformSetting service + APIs | Create: `server/apps/core/services.py` (singleton update in `transaction.atomic` creating `SettingRevision`), `server/apps/core/serializers.py` (settings + revisions), `server/apps/core/views.py` (add settings views). Modify: `server/apps/core/api_urls.py` (include settings urls) | `@backend` | PlatformSetting/SettingRevision models exist (verified) | `pytest apps/core/tests/`, singleton enforcement, revision append-only, revision history readable |
| 5.5 Task 2.5 — Price-resolution contract exposure | Covered by P5 endpoint in 5.2; document contract for cart (Phase 4) consumption: `GET /pricing/resolve/{employee_id}/` returns backend-resolved price only | `@backend` | 5.2 | API smoke test: resolved price matches active ProfilePrice version; 409 when unpriced |
| 5.6 Task 2.7 — Frontend admin screens | Create/modify: `client/src/features/catalog/*`, `client/src/features/pricing/*`, `client/src/features/settings/*` (permission-aware; read `manage_categories`/`manage_profile_prices`/`manage_platform_settings` from backend) | `@frontend` | 5.1–5.4 APIs | `npm run build`, `npm run lint` |
| 5.7 Task 2.8 — Tests | Create: `tests/test_phase2_catalog.py`, `tests/test_phase2_pricing.py`, `tests/test_phase2_settings.py` (or add to existing suite) covering: validation bounds, permission splits, revisions, price-version immutability, unpriced-profile guard | `@integration` / `@backend` | 5.1–5.4 | `pytest` phase-2 suite; `ruff check`; `makemigrations --check` |

Sequential phases: 5.1 → 5.2 → 5.3 → 5.4 (each depends on the prior API/service layer). Parallel-safe: 5.6 frontend (`client/`) with any server phase (disjoint write sets); test writing (5.7) depends on all server phases.

### 6. Acceptance Criteria & Rollback

**Acceptance criteria (measurable):**
- [ ] No hardcoded price or default price fallback remains in backend or frontend (verification method to be defined by `@orchestrator`).
- [ ] Unauthorized roles and under-permissioned Subadmins are rejected with 403 on every Phase 2 write endpoint (parametrized tests pass).
- [ ] Price/category/setting changes create audit entries and `SettingRevision` snapshots (audit rows present, revision chain readable).
- [ ] Historical price versions remain readable and immutable (updating a `ProfilePrice` row raises; new version created instead; old version unchanged).
- [ ] `ProfilePrice.save()` immutability holds for `price_paise`, `currency`, `scope_type`, `category`, `subcategory`, `version` (unit test).
- [ ] Unpriced profile returns `price_unavailable` (409) from resolve; never falls back to a hardcoded default (BR-CAT-006).
- [ ] Subcategory price overrides category fallback in resolution (OBR-022).
- [ ] Category deactivation does not delete subcategories (deactivate + sever FK); `ProfilePrice` FKs remain `PROTECT`.
- [ ] `makemigrations --check --dry-run` clean; `ruff check` clean; `manage.py check` no issues.
- [ ] Phase 2 tests executed successfully.

**Rollback strategy:**
- Migration rollback: `python manage.py migrate <app> <previous_migration>` (e.g., `migrate catalog 0003`). All Phase 2 migrations additive/reversible.
- Feature flag: none required; permission-gated endpoints are unreachable without grants.
- Data: no data migration deletes history; price versions and setting revisions are append-only. Rollback of code does not alter `pricing_profileprice` or `core_settingrevision` rows.
- No destructive operations approved; if a destructive migration becomes necessary, explicit approval is required first.

---

## Assumptions

Technical assumptions (not business rules; clearly separated from approved requirements):
- Skill CRUD reuses `manage_categories` (no separate `manage_skills` codename in the catalogue).
- Catalog master-data endpoints are read-available to all authenticated roles; writes are permission-level (not object-level) since categories/subcategories/skills are not user-owned.
- Additive DB indexes (`catalog_category(is_active, name)`, etc.) are proposed but not yet authored.
- Price resolution reads active `ProfilePrice` with `effective_from <= now`, subcategory first then category fallback, assigning `version` as max + 1 per scope on creation.
- P5 resolve endpoint returns 409 (not 404) when unpriced, to distinguish "profile exists but not purchasable" (BR-CAT-006).
- E-code error envelope mapping (`E001`–`E501`) remains pending from Phase 1; Phase 2 responses use DRF-style codes until mapped.
- Timeline estimate (2 sprints) is an assumption, not an approved schedule.

No assumption overrides `docs/PROJECT.md`, `docs/BUSINESS_RULES.md`, or `docs/ARCHITECTURE.md`.

---

## Unresolved / Open items (kept open, not resolved by this spec)

- **OQ-006** Non-functional targets (search API p95 < 300 ms etc. are proposed defaults only, `docs/OPEN_QUESTIONS.md` §6): not a Phase 2 acceptance commitment.
- **OQ-014** Final upload size limits: `PlatformSetting` defaults 5 MB, range 1–20 MB (`apps/core/models.py:9–12`) are interim defaults; OQ-014 status remains Open.
- **OQ-028** ML confidence thresholds / fallback / override UX: Phase 3/G4 concern; not part of Phase 2.
- **OBR-024** Refund/cancellation evidence and approval rules: Phase 7 concern.
- **OQ-004 / OQ-016** Exact candidate preview field set and name masking: Phase 4/G5 concern; Phase 2 price endpoints return no protected data.
- **E-code envelope mapping** (`docs/design/SAAS_UI_POLICY.md` §8): pending from Phase 1; Phase 2 responses use DRF-style codes until mapped.
- Exact serializer field lists and test-case enumeration (would have been in TD-phase2-spec-001; not available in this session) are left to `@coder`/`@orchestrator` to fill in against this contract.

---

## 2.1–2.8 Coverage Matrix

| `IMPLEMENTATION_PLAN.md` §6 task | Spec section | Files | Status in this spec |
|---|---|---|---|
| 2.1 Category/Subcategory/Skill CRUD with deactivation + PROTECT | RFC §2.1 (models), §2.2 (C1–C4, S1–S3, Sk1–Sk3), §5 phase 5.1 | `server/apps/catalog/serializers.py`, `views.py`, `api_urls.py` | **Implemented** — catalog CRUD landed; lists default active-only with `?is_active` filter (`server/apps/catalog/views.py:62-80`); retrieve is auth-only (B4), category slug updatable + empty PATCH → 400 (B5); migration `catalog` 0004 |
| 2.2 ProfilePrice versioning/effective dates/validation/active-scope | RFC §2.1 (`pricing/models.py:9–145`), §2.2 (P1–P5), §5 phase 5.2 | `server/apps/pricing/services.py`, `serializers.py`, `views.py`, `api_urls.py` | **Implemented** — service + CRUD landed (`server/apps/pricing/services.py:32` `resolve_price`); migration `pricing` 0004 |
| 2.3 Field-level permissions for category/price management | RFC §2.4 (permission table), §5 phase 5.3 | `apps/core/permissions.py` wiring | **Implemented** — named permissions enforced on catalog/pricing/settings writes; deny-by-default, Superadmin bypass |
| 2.4 PlatformSetting singleton + SettingRevision | RFC §2.1 (`core/models.py:22–171`), §2.2 (ST1–ST3), §5 phase 5.4 | `apps/core/`, `serializers.py`, `views.py`, `api_urls.py` | **Implemented** — service/APIs landed with `core` 0002 seed/default migration (B2/B3) |
| 2.5 Price-resolution service (subcategory overrides category fallback) | RFC §2.2 (P5), `ARCHITECTURE.md` §9 data integrity, §5 phase 5.5 | `server/apps/pricing/services.py` `resolve_price`; `server/apps/pricing/views.py:187-203` | **Implemented (preview scope)** — `GET /pricing/resolve?category=&subcategory=&at=` resolves subcategory-first with parent-category label (B1); employee-scoped P5 deferred (B7, see below) |
| 2.6 Public/employer endpoints for categories + backend-resolved price | RFC §2.2 (C1, S1, Sk1, P5), §5 phase 5.5 | `server/apps/catalog/views.py`, `server/apps/pricing/views.py` | **Implemented** — authenticated catalog reads + backend-resolved price preview; employee-scoped resolve deferred to Phase 3 (B7/OQ-032) |
| 2.7 Frontend admin screens (categories, skills, prices, settings) | RFC §5 phase 5.6 | `client/src/pages/AdminCategoriesSkills.tsx`, `AdminProfilePrices.tsx`, `AdminPlatformSettings.tsx` | **Implemented** — three admin screens landed (subcategories, slug sends, all settings fields, integer-safe prices, resolve preview, read-only modes); lint/tsc/build PASS, no live E2E run |
| 2.8 Tests (validation bounds, permission splits, revisions, immutability, unpriced guard) | RFC §6 acceptance criteria, §5 phase 5.7 | `server/tests/test_phase2_catalog.py`, `test_phase2_pricing.py`, `test_phase2_settings.py`, `test_phase2_regressions.py` | **Implemented** — 250 tests passed, 0 failed (full suite, verified state 2026-12-25) |

---

## Implemented deviations (recorded 2026-12-25)

Deviations accepted during Phase 2 implementation, against the contracts above:

- **B1 (resolved):** price resolution returns the parent-category label for
  subcategory-scoped prices (resolved through the subcategory), so preview/UI can
  show category context (`client/src/api.ts:99`; `server/apps/pricing/views.py:187-203`).
- **B2/B3 (resolved):** `PlatformSetting`/`SettingRevision` service and APIs landed
  with migration `server/apps/core/migrations/0002_alter_platformsetting_allowed_cv_types.py`
  applying the seed/default for `allowed_cv_types`.
- **B4 (resolved):** catalog retrieve endpoints require authentication only
  (no named permission), matching the read-available master-data rule in §2.4.
- **B5 (resolved):** category `slug` is updatable via PATCH; an empty PATCH is
  rejected with 400.
- **B7 (deferred to Phase 3, tracked as OQ-032):** the employee-scoped endpoint
  `GET /pricing/resolve/{employee_id}/` (P5 above) is **not** implemented. `EmployeeProfile`
  is still a Phase 1 shell with no category/ML fields (`server/apps/employees/models.py:10-15`),
  so an employee-scoped resolve cannot be backed by data yet. Implemented instead:
  preview-scope `GET /pricing/resolve?category=&subcategory=&at=`
  (`server/apps/pricing/views.py:187`, `server/apps/pricing/api_urls.py:28`). The
  employee-scoped variant lands in Phase 3 (task 3.1) once confirmed category fields exist.
- **P1 (accepted):** the profile-price list returns `category_name: null` for
  subcategory-scoped prices, by DB scope design — a subcategory's parent category is
  `subcategory.category`, not the price row's nullable `category` FK.
- **`allowed_cv_types` consumption (deferred to Phase 3, tracked in OQ-032):** the setting
  is stored and validated, but no upload validator consumes it yet —
  `server/apps/core/validators.py:6` hardcodes `ALLOWED_CV_EXTENSIONS = {".pdf", ".docx"}`.
  The Phase 3 CV upload flow must read the setting instead of the hardcoded set.

Reviewer minors deferred outside Phase 2 scope (pre-existing/Phase 1): audit writes
outside the settings transaction, and the `PermissionGroup` codename-subset behaviour.
These are not Phase 2 blockers and are not recorded as OQs here.

---

**Completion note (2026-12-25):** Phase 2 tasks 2.1–2.8 are implemented (see matrix above):
backend catalog/pricing/settings APIs + services, migrations `core` 0001/0002 and
`catalog`/`pricing` 0004, three frontend admin screens (`AdminCategoriesSkills.tsx`,
`AdminProfilePrices.tsx`, `AdminPlatformSettings.tsx`). Verified state: 250 tests passed,
0 failed; frontend lint/typecheck/build PASS. No live browser E2E run has been performed
(Phase 8.1); frontend behaviour is verified by build/lint/typecheck and API contract only.

**Verification:** coverage matrix statuses updated to Implemented with file references; "Implemented deviations" subsection added; stale pre-implementation statements ("Specified" matrix, "no code edits" note) removed. B7 deferral is tracked in `docs/OPEN_QUESTIONS.md` as OQ-032 (§5) with a §7 decision-log entry.
