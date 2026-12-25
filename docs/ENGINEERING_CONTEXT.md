# Twodots — Engineering Context

**Status:** verified snapshot (2026-12-17), updated after the Phase 0 remediation pass.
This document summarizes the **verified** implementation state of the repository. It is a
cross-reference summary, not a replacement for the authoritative documents:

- `AGENTS.md` (engineering rules)
- `docs/PROJECT.md`, `docs/BUSINESS_RULES.md`, `docs/ARCHITECTURE.md`,
  `docs/IMPLEMENTATION_PLAN.md`, `docs/OPEN_QUESTIONS.md`
- The design prototype inventory: `docs/design/WIREFRAME_GUIDE.md`, `docs/design/DESIGN_SYSTEM.md`,
  `docs/design/SAAS_UI_POLICY.md`

Where this file and another document disagree, the other document's rule
applies unless this file explicitly marks a verified deviation.

---

## 1. Architecture overview

Verified architectural decisions (see `docs/ARCHITECTURE.md` §2 decision register):

- **D1:** Django REST API + React SPA, one public origin; Vercel rewrites
  `/api/*` to the ALB so session cookies and CSRF stay first-party.
  `client/vercel.json` now also rewrites `/healthz` to the ALB
  (`https://api-origin.twodots.com/healthz`), so the canonical health
  endpoint is reachable through the same proxy.
- **D2:** Django sessions + CSRF (Django session auth is the only
  authentication mechanism; SimpleJWT has been removed from the project).
- **D3:** Custom `accounts.User` with role + Django permission groups;
  deny by default.
- **D8/D9:** PostgreSQL; private S3-compatible storage (MinIO locally,
  AWS S3 in production) with presigned upload/download URLs.
- **D13:** Celery + Redis for background tasks (current tasks are Phase 0
  placeholders).

Explicit non-goals (job listings, ATS, AI ranking, manual/QR payments,
tokens/packages, payment-proof review) are listed in
`docs/PROJECT.md` §6 and must not be reintroduced without an explicit
scope decision.

---

## 2. Repository layout and module responsibilities

| Path | Responsibility |
|---|---|
| `AGENTS.md` | Engineering rules (must be followed by any agent work). |
| `docs/` | Product, business, architecture, plan, open questions, design specs. |
| `docker-compose.yml` | Local stack: postgres 16, redis 7, pinned community `alpine/minio`, minio-init, api, worker, beat, client. |
| `.env.example` | Committed environment template (placeholders only). |
| `client/` | React + Vite + TypeScript starter (see §15). Deployment wiring: `vercel.json`, `Dockerfile`, `nginx.conf`. |
| `server/` | Django project package (`server/`), settings modules, `manage.py`, requirements, pytest/ruff config, Dockerfiles, `init.sql`. |
| `server/server/` | Project package: `urls.py`, `celery.py`, `wsgi.py`, `asgi.py`, `settings/{base,dev,prod,test}.py`. |
| `server/apps/core/` | Shared primitives: models base, role/permission DRF classes, exception envelope, money/paise helpers, CV file validators, S3/MinIO presign helpers, audit hook, health view, API root view, pagination class, `ensure_bucket` command. |
| `server/apps/accounts/` | Custom `User`, `SubadminProfile`, Django admin registration, `seed` command. |
| `server/apps/catalog/` | `Category`, `Subcategory`, `Skill`. |
| `server/apps/pricing/` | `ProfilePrice`. |
| `server/apps/employees/` | `EmployeeProfile` (Phase 1 shell only; full Phase 3 schema deferred). |
| `server/apps/employers/` | `EmployerProfile`. |
| `server/apps/discovery/`, `server/apps/payments/` | Empty directories (target apps, no code). |
| `server/apps/tickets/`, `server/apps/audit/`, `server/apps/ml/` | Do not exist. |
| `tests/` | Phase 0 pytest suite (`test_phase0.py`, `test_core_primitives.py`, `test_phase0_remediation.py`). |
| `graphify-out/` | Generated Graphify output (untracked; ignored). |
| `phase_0_progress.md` | Phase 0 run log. |

The target layout (with `discovery`, `payments`, `tickets`, `audit`, `ml`
apps, serializers, views, services) is described in
`docs/ARCHITECTURE.md` §5. Only part of it exists (see §8).

---

## 3. Django configuration

### 3.1 Settings modules

| Module | Selected by | Purpose |
|---|---|---|
| `server.settings.dev` | `manage.py` default, local shell | `DEBUG=True`, dev-only `SECRET_KEY` fallback, permissive `ALLOWED_HOSTS` default, optional local memory cache via `USE_LOCAL_CACHE=true`, Celery eager opt-in via `CELERY_TASK_ALWAYS_EAGER`. |
| `server.settings.prod` | `server/wsgi.py`, `server/asgi.py`, docker-compose api/worker/beat | `DEBUG=False`; fail-fast on missing `DJANGO_SECRET_KEY`, `DATABASE_URL`, `ALLOWED_HOSTS`; requires `EMAIL_URL` to be SMTP or `ALLOW_CONSOLE_EMAIL=true`; secure cookies, SSL redirect (default on), HSTS. |
| `server.settings.test` | pytest (`pytest.ini`) | In-memory SQLite, locmem cache, MD5 password hasher, `AXES_ENABLED=False`, Celery eager, file storage rooted at `server/test_media`. |

`server/settings/__init__.py` intentionally raises `ImproperlyConfigured` if
`DJANGO_SETTINGS_MODULE` is set to the bare package.

### 3.2 DRF / auth / security settings (verified)

All in `server/server/settings/base.py` unless noted:

- `INSTALLED_APPS`: Django contrib apps; `rest_framework`, `corsheaders`,
  `django_filters`, `django_celery_results`, `axes`; local apps
  `apps.core`, `apps.accounts`, `apps.catalog`, `apps.pricing`,
  `apps.employees`, `apps.employers`. SimpleJWT was removed (see §3.4).
- `MIDDLEWARE`: Security, Cors, Session, Common, Csrf, Auth, Messages,
  XFrameOptions, Axes.
- `REST_FRAMEWORK`:
  - authentication: `SessionAuthentication` only (JWT removed).
  - default permission: `IsAuthenticated`.
  - filter backends: `DjangoFilterBackend`, `SearchFilter`, `OrderingFilter`.
  - pagination: `apps.core.pagination.TwodotsPagination`
    (default page size 20, max 50, `?page_size=` query param clamped to 50).
  - renderer: JSON only; parsers: JSON, MultiPart, Form.
  - `EXCEPTION_HANDLER = apps.core.exceptions.custom_exception_handler`.
- Session/CSRF cookie behavior (base.py): `SESSION_COOKIE_SECURE =
  not DEBUG`, `SESSION_COOKIE_HTTPONLY = True`,
  `SESSION_COOKIE_SAMESITE = "Lax"`; `CSRF_COOKIE_SECURE = not DEBUG`,
  `CSRF_COOKIE_HTTPONLY = False` (the SPA reads the CSRF cookie to send
  the `X-CSRFToken` header; see the decision in §3.6), `CSRF_COOKIE_SAMESITE = "Lax"`.
- Celery config (base.py:186-196): broker/result backend from env,
  JSON serializers, task track-started, soft/hard time limits 25/30 min,
  prefetch multiplier 1, max tasks per child 1000.
- Caches: Redis backend, key prefix `twodots`, timeout 300 (base.py:198-205).
  Dev can switch to locmem via `USE_LOCAL_CACHE=true` (dev.py).
- Storage: `STORAGES["default"]` uses `storages.backends.s3boto3.S3Boto3Storage`
  (base.py:213-231) with private ACL, `querystring_auth=True`,
  `querystring_expire=3600`; staticfiles uses `StaticFilesStorage`.
  `MEDIA_URL` / `MEDIA_ROOT` were removed (vestigial; file access is via
  presigned S3/MinIO URLs).
- Axes (base.py:283-291): failure limit 5, cooloff 1 hour, lockout
  parameters ip_address+user_agent, reset on success; backends:
  `axes.backends.AxesStandaloneBackend`, `ModelBackend`.

### 3.3 Implemented environment variables

From `server/server/settings/base.py` env declarations (base.py:13-35) plus
dev/prod-only toggles:

Core: `DJANGO_SECRET_KEY`, `DEBUG`, `ALLOWED_HOSTS`, `DATABASE_URL`
(default `sqlite:///db.sqlite3`), `CORS_ALLOWED_ORIGINS`,
`CSRF_TRUSTED_ORIGINS`, `EMAIL_URL`, `DEFAULT_FROM_EMAIL`, `SUPPORT_EMAIL`.

Infrastructure: `REDIS_URL`, `CELERY_BROKER_URL`, `CELERY_RESULT_BACKEND`,
`MINIO_ENDPOINT`, `MINIO_ACCESS_KEY`, `MINIO_SECRET_KEY`, `MINIO_BUCKET`,
`MINIO_USE_SSL`.

Secrets (server-side only): `RAZORPAY_KEY_ID`, `RAZORPAY_KEY_SECRET`,
`RAZORPAY_WEBHOOK_SECRET`.

ML: `ML_MODEL_NAME`, `ML_MODEL_CACHE_DIR`.

Dev-only: `USE_LOCAL_CACHE`, `CELERY_TASK_ALWAYS_EAGER`.
Prod-only: `SECURE_SSL_REDIRECT`, `ALLOW_CONSOLE_EMAIL`.


---

## 4. Backend application inventory (verified)

### 4.1 `apps.core`

| File | Contents |
|---|---|
| `server/apps/core/models.py` | Abstract `TimeStampedModel` with `created_at`/`updated_at`. |
| `server/apps/core/permissions.py` | `IsRole`, `IsSuperadmin`, `IsEmployer`, `IsEmployee`, `HasNamedPermission`. |
| `server/apps/core/exceptions.py` | `TwodotsError` hierarchy (`ValidationError`, `NotFoundError`, `PermissionDeniedError`, `ConflictError`, `PaymentError`) and `custom_exception_handler` (current envelope: `{"error": {...}}`; the target envelope is documented in §11.4). |
| `server/apps/core/money.py` | `rupees_to_paise`, `paise_to_rupees`, `format_inr_paise` (integer paise only). |
| `server/apps/core/validators.py` | CV allowlist: `.pdf`/`.docx`, MIME `application/pdf` / OOXML; `validate_file_size`, `validate_cv_extension`, `validate_cv_mime_type`, `sniff_mime_type` (python-magic). |
| `server/apps/core/storage.py` | `get_s3_client`, `generate_presigned_download_url`, `generate_presigned_upload_url` (boto3 against MinIO/S3 settings). |
| `server/apps/core/audit.py` | `record_audit()` — persists `AuditLog` (`server/apps/audit/models.py:5`) best-effort by default (logs a warning and swallows persistence failures); `fail_closed=True` opt-in re-raises so admin writes inside `transaction.atomic` roll back (`server/apps/core/audit.py:9-55`). Called from accounts/catalog/pricing/core views and services. |
| `server/apps/core/pagination.py` | `TwodotsPagination`: default page size 20, max 50, `?page_size=` query param clamped to 50. |
| `server/apps/core/views.py` | `healthz` (plain Django view), `ApiRootView`. |
| `server/apps/core/api_urls.py` | Only `""` → `ApiRootView` (the duplicate `healthz` route under `/api/v1/` was removed; `/healthz` is canonical). |
| `server/apps/core/tasks.py` | Celery tasks: `cleanup_expired_uploads` (no-op placeholder), `send_notification_email`, `health_check_task` (no-op). |
| `server/apps/core/management/commands/ensure_bucket.py` | Idempotently create the configured bucket. |

### 4.2 `apps.accounts`

- `server/apps/accounts/models.py:39` — `User` (custom user; email login,
  `USERNAME_FIELD="email"`; roles `employee`/`employer`/`subadmin`/
  `superadmin`; indexes on `email` and `(role, is_active)`). `create_user`
  defaults to the `employee` role; `create_superuser` forces
  `is_staff`/`is_superuser`/superadmin role. `User.save()` lowercases the
  email and forces staff/superuser flags for the superadmin role.
- `server/apps/accounts/models.py:85` — `SubadminProfile` (user
  OneToOne, `on_delete=PROTECT`, `created_by` PROTECT, null).
- `server/apps/accounts/admin.py` — Django admin for `User` and
  `SubadminProfile`.
- `server/apps/accounts/management/commands/seed.py` — idempotent seed:
  superadmin, subadmin (+ `SubadminProfile`), demo employee, demo employer;
  categories (`engineering`, `design`, `data-science`) with category-scope
  sample prices; subcategories (`backend`, `frontend`, `ui-ux`, `ml`) with
  subcategory-scope sample prices; skills (python, django, react, figma,
  sql, machine-learning).

### 4.3 `apps.catalog` / `apps.pricing`

- `server/apps/catalog/models.py:18` — `Category` (name, unique slug, is_active).
- `server/apps/catalog/models.py:31` — `Subcategory` (name, unique slug, is_active, `category` FK nullable).
- `server/apps/catalog/models.py:49` — `Skill` (name, unique slug, is_active).
- `server/apps/pricing/models.py:7` — `ProfilePrice` with `scope_type`
  (`category`/`subcategory`), `price_paise` (PositiveBigInteger),
  `currency` (default `INR`), `effective_from`, `is_active`, `version`,
  `changed_by`; `clean()` enforces scope/price/currency rules; DB-level
  `CheckConstraint`s enforce the same invariants at the database.

### 4.4 `apps.employees` / `apps.employers`

- `server/apps/employees/models.py:8` — `EmployeeProfile` (Phase 1 shell):
  `user` OneToOne (PROTECT), `headline`, `summary`, `city`, `country`,
  `experience_months`, `expected_salary_paise`, `job_status`
  (choices: `looking`, `open_to_better`, `not_looking`; default
  `looking`). Docstring states the full Phase 3 schema (category/ML fields,
  skills M2M, Experience, Education, EmployeeCV) is deferred.
- `server/apps/employers/models.py:8` — `EmployerProfile`: `user`
  OneToOne (PROTECT), `company_name`, `contact_person`, `email`, `phone`,
  `address`, `website`, `industry`, `description`.
- Cross-model `clean()` guards require the attached user to have the
  matching role (`employees/models.py:41`, `employers/models.py:31`).

### 4.5 URL routing (actual)

`server/server/urls.py:6-9`:

| Route | View | Auth |
|---|---|---|
| `admin/` | Django admin | Django auth |
| `/healthz` | `healthz` (`server/apps/core/views.py:25`) | none (DB probe; 200/503) |
| `/api/v1/` | `ApiRootView` (`server/apps/core/views.py:30`) | none (`AllowAny`) |

No routers, ViewSets, serializers, or per-app URL modules exist. The former
`/api/v1/healthz` duplicate was removed (E-13 resolved).

---

## 5. Actual API surface

Only the routes in §4.5 exist. Everything in the endpoint catalogue of
`docs/ARCHITECTURE.md` §11.2 (auth, employee, catalog, pricing, cart,
checkout, payments, discovery, tickets, admin APIs) is **not implemented**.

---

## 6. Authentication and authorization (current state)

- Authentication: DRF `SessionAuthentication` only (SimpleJWT removed in
  the Phase 0 remediation; there is no login endpoint that issues tokens
  yet).
- Authorization: DRF default `IsAuthenticated`; role helpers exist in
  `server/apps/core/permissions.py` (`IsRole`, `IsSuperadmin`, `IsEmployer`,
  `IsEmployee`, `HasNamedPermission`).
- The documented permission codename catalogue
  (`docs/ARCHITECTURE.md` §7.2) is not declared via `Meta.permissions`
  anywhere; `HasNamedPermission` cannot match any codename. The catalogue
  itself is documented as a Phase 1 readiness decision (§11.3).
- Axes is active for login (standalone backend + middleware).
- Custom user model replaces the default; `AUTH_USER_MODEL = "accounts.User"`.

---

## 7. Implemented business capabilities and gaps

Implemented (verified):

- Custom user model with roles; superadmin role implies Django admin flags.
- Direct employer/employee profile shells (`EmployerProfile`,
  `EmployeeProfile`) with role guards.
- Category, Subcategory, Skill and `ProfilePrice` model layer with
  validation (`clean()`), seed command, and sample data.
- Money helpers (integer paise), CV file validators (extension + MIME
  allowlist, size check, magic-byte sniffing helper), presigned S3/MinIO
  upload/download URL helpers, Celery task wiring (beat schedule for two
  placeholder tasks), bucket bootstrap command, health endpoint, API root.
- Custom error envelope for DRF/Django errors and `TwodotsError` exceptions.

Not implemented (target but absent):

- Auth endpoints (register employee/employer, login, logout, password
  reset, `GET /auth/me`).
- Employee profile update endpoints, CV upload-intent flow, extraction,
  review/confirmation endpoints.
- Catalog/pricing CRUD endpoints, platform settings models.
- Discovery, previews, cart, checkout, Razorpay orders/verify/webhook,
  payments, purchase entitlements, CV download, tickets, audit models/APIs.
- Any use of the Razorpay SDK, ML libraries, or the ML pipeline (only env
  settings exist).


---

## 8. Database and data model (implemented)

Implemented models (one initial migration each; `makemigrations --check`
reports no missing migrations; five additional `AlterField`/constraint
migrations were added by the Phase 0 remediation):

| Model | Table | Key relations | Constraints |
|---|---|---|---|
| `accounts.User` | `accounts_user` | — | `email` unique; indexes on `email`, `(role, is_active)` |
| `accounts.SubadminProfile` | `accounts_subadmin_profile` | `user` OneToOne → User (**PROTECT**), `created_by` → User (PROTECT) | — |
| `catalog.Category` | `catalog_category` | — | `slug` unique |
| `catalog.Subcategory` | `catalog_subcategory` | `category` → Category (nullable; custom `on_delete` deactivates referencing subcategories and severs the FK) | `slug` unique |
| `catalog.Skill` | `catalog_skill` | — | `slug` unique |
| `employees.EmployeeProfile` | `employees_employee_profile` | `user` OneToOne → User (**PROTECT**) | CheckConstraint: `expected_salary_paise` is null or > 0 |
| `employers.EmployerProfile` | `employers_employer_profile` | `user` OneToOne → User (**PROTECT**) | — |
| `pricing.ProfilePrice` | `pricing_profileprice` | `category` → Category (**PROTECT**), `subcategory` → Subcategory (**PROTECT**), `changed_by` → User (SET_NULL) | CheckConstraints: scope_type valid; `price_paise > 0`; `currency = 'INR'`; scope/references consistency (see below) |

Database-level constraints on `pricing.ProfilePrice` (added in the Phase 0
remediation migrations):

- `pricing_profileprice_scope_type_valid`: `scope_type IN ('category', 'subcategory')`.
- `pricing_profileprice_price_positive`: `price_paise > 0`.
- `pricing_profileprice_currency_inr`: `currency = 'INR'`.
- `pricing_profileprice_scope_references`: exactly one of
  `scope_type='category'` (requires `category` not null, `subcategory` null)
  or `scope_type='subcategory'` (requires `subcategory` not null, `category`
  null).

No unique constraints beyond the field-level uniques; no other app model
carries DB constraints yet (future models will, per their phase specs).

### Deletion behavior (Phase 0 remediation decision)

- `Subcategory.category`: the FK is now nullable. Deleting a `Category`
  deactivates (not deletes) the `Subcategory` rows that referenced it
  (`is_active=False`) and severs their `category` FK (set to `NULL`).
  The `Category` row itself is deleted (it is the deletion trigger).
- `ProfilePrice.category` / `ProfilePrice.subcategory`: `on_delete=PROTECT`
  (deleting a referenced catalogue row while prices exist raises
  `ProtectedError`).
- `SubadminProfile.user`, `EmployeeProfile.user`, `EmployerProfile.user`:
  `on_delete=PROTECT` (deleting a `User` with profile history raises
  `ProtectedError`).
- `ProfilePrice.changed_by`: remains `SET_NULL` (the target spec lists it
  as nullable metadata).

---

## 9. Phase 0 remediation audit (A1-A11)

Status of every item from the supplied drift report:

| ID | Area | Status | Notes |
|---|---|---|---|
| A1-1 | FK `on_delete` drift | **Resolved 2026-12-17** | See §8 "Deletion behavior". |
| A2-1 | `EmployeeProfile` shell only | **Deferred to Phase 3** (explicitly out of scope: future-phase models must not be implemented in this task). |
| A2-2 | Missing target models (Cart, Order, Payment, WebhookEvent, RefundRecord, PurchaseEntitlement, Ticket*, AuditLog, PlatformSetting, SettingRevision, UploadIntent, Experience, Education, EmployeeCV) | **Deferred to Phases 4-7** (explicitly out of scope). |
| A3-1 | Error envelope shape mismatch | **Open, documented** | Implemented envelope unchanged ({"error": {...}}); target mapping documented in §11.4. |
| A3-2 | E-code taxonomy missing | **Open, documented** | E-codes documented in §11.4; implementation deferred to Phase 1. |
| A4-1 | Permission codename catalogue declared (23 codenames) | **Open, documented** | Catalogue documented in §11.3; `Meta.permissions` declaration deferred to Phase 1 G1. |
| A4-2 | No permission group model | **Open, deferred to Phase 1 task 1.6** | |
| A5-1 | Audit is a logging hook only | **Open, documented** | AuditLog design documented in §14; model/service deferred to Phase 7. |
| A6-1 | `PlatformSetting` / `SettingRevision` missing | **Deferred to Phase 2 task 2.4** | |
| A6-2 | Pagination max 50 not enforced | **Resolved 2026-12-17** | See §3.2. |
| A7-1 | `CSRF_COOKIE_HTTPONLY=False` vs docs | **Resolved by decision** | Decision documented in §3.2 (SPA needs to read the cookie). |
| A7-2 | Duplicate health endpoints | **Resolved 2026-12-17** | `/healthz` is canonical; `/api/v1/healthz` removed; `/healthz` rewrite added to `client/vercel.json`. |
| A8-1 | SimpleJWT blacklist misconfiguration | **Resolved 2026-12-17** | SimpleJWT removed entirely (session auth is the target). |
| A9-1 | `django-health-check` unused | **Resolved 2026-12-17** | Removed from `server/requirements.txt`. |
| A9-2 | Deprecated `default_app_config` | **Resolved 2026-12-17** | Removed from `apps/accounts/__init__.py` and `apps/core/__init__.py`. |
| A9-3 | No DB-level constraints | **Partially resolved** | Constraints added for `ProfilePrice` and `EmployeeProfile.expected_salary_paise`; other models documented as future work. |
| A9-4 | Local `.env` out of sync | **Resolved 2026-12-17** | `.env` synchronized with `.env.example` (added `USE_LOCAL_CACHE`, `CELERY_TASK_ALWAYS_EAGER`, `CSRF_TRUSTED_ORIGINS`, `ALLOW_CONSOLE_EMAIL`). |
| A9-5 | 0-byte `server/db.sqlite3` | **Resolved 2026-12-17** | Removed (unnecessary). |
| A10-1..A10-5 | MinIO discontinuation, mc image, healthchecks, docs §18.1, §5 target tree, employee/employer scaffolds | **Resolved 2026-12-15** | See `phase_0_progress.md` (2026-12-15 follow-up). |
| A11-1..A11-5 | Phase 0 clean-up issues | **Resolved 2026-12-15** | See `phase_0_progress.md` (2026-12-15 follow-up 2). |

---

## 10. Known drift between target design and implementation

| # | Area | Target (docs) | Verified actual | Evidence | Status |
|---|---|---|---|---|---|
| D-01 | Error envelope | `docs/ARCHITECTURE.md` §11.1: `{"code": ..., "message": ..., "fields": {...}}` | `{"error": {"code": ..., "message": ..., "fields": {...}}}`; DRF-style codes | `server/apps/core/exceptions.py:75-92`; verified by execution | Open (mapping documented in §11.4) |
| D-02 | Error codes | `SAAS_UI_POLICY.md` §8: E-codes `E001`–`E401` | Not implemented (DRF-style codes) | `docs/design/SAAS_UI_POLICY.md` §8 | Open (mapping documented in §11.4) |
| D-03 | EmployeeProfile schema | Full schema: category/ML fields, skills M2M, visibility, completion, Experience, Education, EmployeeCV, UploadIntent | Phase 1 shell only | `server/apps/employees/models.py:8-14` | Deferred to Phase 3 (and later phases for the rest) |
| D-04 | `on_delete` behavior | Catalogue rows deactivate; price/order references `PROTECT` | Resolved 2026-12-17: see §8 "Deletion behavior" | `server/apps/catalog/models.py`, `server/apps/pricing/models.py`, user FKs | Resolved |
| D-05 | Permission catalogue | 23 codenames declared in `Meta.permissions` | Declared in `Meta.permissions`; enforced via `HasNamedPermission` | `server/apps/core/permissions.py:26-45` | Open (catalogue documented in §11.3; declaration deferred to Phase 1 G1) |
| D-06 | Audit | DB `AuditLog` model + transactional writes | `record_audit()` persists `AuditLog` best-effort by default; `fail_closed=True` opt-in re-raises inside `transaction.atomic` for admin writes (e.g. permission-group create/update/destroy) | `server/apps/core/audit.py:9-55`; `server/apps/audit/models.py:5`; `server/apps/accounts/views.py:486-494,542-550,572-580` | Resolved |
| D-07 | Pagination | default 20, max 50 | Resolved 2026-12-17: `TwodotsPagination` (page_size=20, max_page_size=50, `?page_size=` clamped to 50) | `server/apps/core/pagination.py` | Resolved |
| D-08 | CSRF cookie | `Secure`, `HttpOnly` for session | Session cookie HttpOnly=True; CSRF cookie `HttpOnly=False` (SPA reads it for the `X-CSRFToken` header); both `Secure` when not DEBUG, `SameSite=Lax` | `server/server/settings/base.py` (CSRF cookie decision in §3.2) | Resolved by decision (documented) |
| D-09 | Health endpoints | One public infra endpoint | Resolved 2026-12-17: `/healthz` is the only health endpoint; `/api/v1/healthz` removed; `/healthz` rewrite added to `client/vercel.json` | `server/server/urls.py`, `server/apps/core/api_urls.py`, `client/vercel.json` | Resolved |
| D-10 | SimpleJWT blacklist | Needed for `BLACKLIST_AFTER_ROTATION=True` | Removed entirely: SimpleJWT is not installed; session auth is the only mechanism | `server/server/settings/base.py`, `server/requirements.txt` | Resolved |


---

## 11. Phase 1 readiness decisions (G1)

The following decisions were determined from the authoritative docs
(`docs/ARCHITECTURE.md` §11.3 privacy contract, `docs/OPEN_QUESTIONS.md`
OQ-004/OQ-016, `docs/design/SAAS_UI_POLICY.md` §8) and are recorded here.
They are **documentation decisions**; the corresponding Phase 1 features
are not implemented.

### 11.1 OQ-022 — Candidate preview API (recommended decision)

- **Preview field set (whitelist):** anonymous candidate label
  (e.g., `Candidate IT-104`), headline, top skills (from the Skill M2M
  once implemented), total experience (months, from Experience rows once
  implemented), city, category (the confirmed category, if any), and
  the backend-resolved price (INR; paise → rupee string) when a resolvable
  active price exists.
- **Candidate-name display/masking policy (recommended):** the display
  name is masked; only the anonymous label is shown. (OQ-016 records the
  alternative — show the full name in previews — as an open decision;
  the prototype interim behaviour uses the anonymous label.)
- **Fields visible before purchase:** the whitelist above only.
- **Fields protected until purchase (excluded from previews by
  construction):** contact information (email, phone, address, website,
  contact person), CV files and object keys, salary
  (`expected_salary_paise`), and full history (all Experience/Education
  rows).
- **CV and contact-data privacy requirements:** contact, CV, salary, and
  full history must not be exposed through search or preview APIs even if
  the frontend does not display them (BR-CAN-004). The full profile
  serializer is only reachable behind an entitlement check.

### 11.2 OQ-023 — Vercel rewrite, sessions, CSRF and ALB

Routing behavior (from `client/vercel.json`):

- `/api/:path*` → `https://api-origin.twodots.com/api/:path*`.
- `/healthz` → `https://api-origin.twodots.com/healthz` (added in the
  Phase 0 remediation so the canonical health endpoint is reachable).
- Everything else → `/index.html` (SPA fallback).

Expected session/CSRF behavior through the rewrite:

- Requests arrive same-origin at the Vercel domain; Django serves the API
  under `/api/v1/...` and the health endpoint under `/healthz`.
- Session cookies: `Secure`, `HttpOnly`, `SameSite=Lax` (set by Django;
  prod forces `Secure=True`).
- CSRF cookie: intentionally not `HttpOnly` (the SPA reads it to send the
  `X-CSRFToken` header); `Secure` when not DEBUG, `SameSite=Lax`.
- CSRF protection remains enabled: state-changing requests (POST/PUT/
  PATCH/DELETE) require a valid CSRF token from the `X-CSRFToken` header
  or form. `CSRF_TRUSTED_ORIGINS` must include the public origin
  (e.g., `https://twodots.com`); `ALLOWED_HOSTS` must accept the ALB
  host headers.
- ALB access restrictions: the API must be reachable only through the
  ALB; restrict the ALB's security group. The API subdomain is the
  fallback. This has not been verified against a deployed environment.

External verification steps (not performed here): deploy the client to
Vercel, confirm `GET /healthz` returns the JSON payload, confirm a session
login works through the rewritten `/api/*` origin, and confirm a
state-changing request without an `X-CSRFToken` is rejected with 403.

### 11.3 Permission catalogue

Exact codenames (target `docs/ARCHITECTURE.md` §7.2; not yet declared in
`Meta.permissions`):

| Codename | Grants | Owning module |
|---|---|---|
| `view_employers` | View employer records | employers |
| `manage_employers` | Edit/deactivate employer accounts | employers |
| `view_employees` | View employee records | employees |
| `manage_employees` | Edit/deactivate employee accounts | employees |
| `manage_categories` | Manage categories, subcategories, skills | catalog |
| `manage_profile_prices` | Create/update profile prices | pricing |
| `view_orders` | View orders/order items | payments |
| `view_payments` | View payment/webhook records | payments |
| `view_purchases` | View purchase entitlements | discovery |
| `manage_refunds` | Record approved refund corrections | payments |
| `manage_platform_settings` | File limits, support email, general settings | core |
| `view_downloads` | View download history | discovery |
| `manage_permission_groups` | Create/edit permission groups | accounts |
| `manage_subadmins` | Create/edit Subadmin accounts and assignments | accounts |
| `view_audit_logs` | View audit history | audit |
| `view_tickets` | View all tickets (staff) | tickets |
| `manage_tickets` | Reply/update/assign/resolve tickets | tickets |
| `assign_tickets` | Assign tickets to staff | tickets |
| `view_ticket_internal_notes` | View/add internal staff notes | tickets |

Two further capabilities are ownership-scoped and are not assignable via
Subadmin permission groups (per §7.2 "Rules"):

- `create_ticket` — create a support ticket (`IsAuthenticated`; owner
  derived from `request.user`).
- `view_own_tickets` — list/open the caller's own tickets (ownership
  filter on every query).

Rules: Superadmin implicitly holds every assignable codename; only the
codenames above can be attached to Subadmin permission groups through
the application; every mutation is checked at both API and service
boundaries; object ownership is derived from `request.user`;
client-supplied IDs are ignored. Deny by default when permissions are
missing or ambiguous.

### 11.4 E-code error contract mapping

Target (per `docs/ARCHITECTURE.md` §11.1 and `docs/design/SAAS_UI_POLICY.md` §8):

- Top-level envelope: `{"code": "machine_code", "message": "human text", "fields": {...}}`.
- Specific (input) codes are safe to show partially: `E001` (empty field), `E102` (email format), `E103` (password too short), `E104` (password mismatch), `E105` (terms not accepted), `E401` (file type/size).
- Vague codes deliberately hide state: `E201` (sign-in failed), `E202` (account may exist), `E301` (permission denied), `E501` (payment failed).
- API validation returns `{field, code, message}[]`; auth endpoints always return the single E201/E202 shape regardless of cause; denials return E301 with no resource metadata; internal server errors are not part of the user-facing taxonomy (detail only in server logs).

Mapping from the currently implemented envelope (unchanged until Phase 1):

| Implemented behavior | Target mapping |
|---|---|
| DRF field validation errors (`{"error":{"code":"invalid","message":"...","fields":{...}}}`) | Specific E-codes above; `fields` carries the input field errors. |
| Authentication failures (DRF `NotAuthenticated`/`PermissionDenied`) | `E201` / `E202` / `E301`. |
| Payment failures | `E501`. |
| Internal errors | not part of the user-facing taxonomy. |

### 11.5 Design-system token ownership

`docs/design/DESIGN_SYSTEM.md` §11 records: for values where the design
document and the prototype previously differed, `docs/design/pages/wireframe.css` `:root`
is authoritative for the prototype. `docs/design/SAAS_UI_POLICY.md`
governs patterns and behaviour. The React port must map these tokens into
a global CSS file (or Tailwind theme extension) when UI implementation
begins. Frontend implementation requires client design approval first.


---

## 12. OQ decisions (OQ-015, OQ-029, OQ-031)

### 12.1 OQ-015 — Email backend (recommended decision)

- Local development: console backend (`EMAIL_URL=console://`).
- Production: SMTP via environment (`EMAIL_URL` must be an SMTP URL).
- `server.settings.prod` fails fast unless `EMAIL_URL` is an SMTP URL,
  except when `ALLOW_CONSOLE_EMAIL=true` is set explicitly (local
  Compose only).
- No email is sent in this task; password-reset endpoints are Phase 1.

### 12.2 OQ-029 — Terms and Privacy (recommended decision)

Required legal pages: Terms of Service and Privacy Policy.
Requirements: signup links to both; routes planned in Phase 1 (task 1.9);
content requires owner/legal approval; do not write final legal copy in
code or docs.

### 12.3 OQ-031 — Session expiry and saved drafts (recommended decision)

Recommended (aligned with the non-functional defaults in
`docs/OPEN_QUESTIONS.md` §6):

- Session lifetime: 7 days, sliding; idle timeout: 24 hours.
- Expired-session behavior: redirect to login with a safe `next`
  return; no unsaved-form-state guarantee.
- Draft preservation: only server-saved drafts (e.g., a wizard step that
  has been explicitly saved) are promised; no client-side draft
  persistence is promised.

---

## 13. Task-level prerequisites (Phase 1 tasks 1.1-1.12)

| Task | Prerequisite / decision | Recommended contract notes |
|---|---|---|
| 1.1 Registration endpoints (employee + employer; atomic `User`+`EmployerProfile`) | Error contract (11.4), permission catalogue (11.3), AuditLog design (14) | Employee payload: email, password, full_name (+phone). Employer payload: email, password, full_name + employer profile fields; account is active immediately (direct employer registration). Audit entry `employer.registered`. |
| 1.2 Login/logout, session+CSRF, throttling, password change | Session/CSRF behavior (11.2), CSRF cookie decision (§3.2), Axes throttling config | Login throttled (Axes: 5 failures, 1h cooloff). Password rules from `AUTH_PASSWORD_VALIDATORS`. Logout invalidates the session. |
| 1.3 Password reset request/confirm | OQ-015 (email backend decision, §12.1); token model to be designed | Single-use, expiring tokens; email delivery only in configured environments. |
| 1.4 `GET /auth/me` | Permission catalogue (11.3) | Returns role and effective permissions for navigation. |
| 1.5 Central permission catalogue | Catalogue documented (§11.3); sign-off | `Meta.permissions` declaration deferred to this task. |
| 1.6 Permission-group CRUD + Subadmin assignment APIs | Permission catalogue (11.3) | Groups hold only catalogue codenames; Subadmin assignment via `manage_subadmins`. |
| 1.7 Permission helper/DRF permission class + object-ownership checks | Ownership rules from §7.3 of `docs/ARCHITECTURE.md` | Employee rows: `obj.user_id == request.user.id`. Employer rows: filter by `employer=request.user`. Cart/order/payment/entitlement: owner must be the authenticated employer. |
| 1.8 Audit entries for group/assignment changes and employer registration | AuditLog design (§14) | Written in the same transaction as the action. |
| 1.9 Frontend public layout, login, both registration forms, password reset, role routing shell | OQ-029 (§12.2), design approval dependency, design token ownership (11.5) | Prototype sources: landing, login, register, employee-register, employer-register, forgot-password. Missing from prototypes: reset-confirm, reset-email-sent, Terms, Privacy, 404. |
| 1.10 Authorization matrix tests | Endpoints from 1.1-1.8 | Test matrix per endpoint (roles, permissions, ownership). |
| 1.11 Verify sessions/CSRF through the Vercel rewrite | OQ-023 (§11.2); requires deployed environment | External verification; not verifiable from the repo. |
| 1.12 Map backend error envelope to E-codes; extract shared shell/UI kit | E-code contract (11.4), design token ownership (11.5) | Backend envelope change is a Phase 1 task; existing implementation may remain unchanged until then. |

---

## 14. AuditLog proposed design (documentation only)

Target per `docs/ARCHITECTURE.md` §6.10. Not implemented.

- Fields: `actor` (nullable for system/webhook), `action_code`, `target_type`, `target_id`, `metadata` (JSON), `ip_hash`, `user_agent`, `created_at`.
- Action codes: `employer.registered`, `price.updated`, `cart.checkout_started`, `order.created`, `razorpay.order_created`, `payment.signature_verified`, `payment.webhook_verified`, `payment.confirmed`, `payment.failed`, `purchase.entitlement_created`, `candidate.profile_viewed`, `cv.downloaded`, `refund.recorded`, `ticket.updated`, `permission_group.updated`, `account.deactivated`.
- Metadata never contains secrets, CV contents, or protected candidate contact details.
- Append-only: rows are never edited or deleted through the application.


---

## 15. Frontend

The client is still the stock Vite React starter:

- `client/src/main.tsx` mounts `App` from `client/src/App.tsx`.
- `client/src/App.tsx` contains the Vite template counter/demo content; no
  product UI, no routing, no state library, no API calls.
- Dependencies from `client/package.json`: only `react` and `react-dom`
  (plus build tooling: vite, typescript, oxlint, @vitejs/plugin-react).
  No react-router, TanStack Query, react-hook-form, zod, or axios.
- No `import.meta.env` usage, no `VITE_*` variable reads, no fetch/axios
  calls in client source.
- Deployment wiring exists: `client/vercel.json` (`/api/*` and `/healthz`
  rewrites to the ALB, SPA fallback, security headers), `client/Dockerfile`
  + `client/nginx.conf` (nginx runtime, `/api/` proxy to the `api`
  service, `/static/` alias to the shared staticfiles volume, SPA
  fallback, `/health` location proxying to the Django `/healthz`).
- Design prototype: 50 pages + `index.html` hub in `docs/design/pages/`
  (specification only, not imported by the client).

---

## 16. Docker and infrastructure

`docker-compose.yml` services (all on a `twodots_network` bridge):

| Service | Image / build | Purpose |
|---|---|---|
| `postgres` | `postgres:16-alpine` | Database; init via `server/init.sql` (uuid-ossp, pg_trgm, btree_gin, UTC). |
| `redis` | `redis:7-alpine` | Celery broker/cache. |
| `minio` | pinned community `alpine/minio:RELEASE.2025-10-15T17-29-55Z` (digest-pinned) | Local S3-compatible storage (dev only; production uses AWS S3). |
| `minio-init` | build `server/Dockerfile` | `python manage.py ensure_bucket`. |
| `api` | build `server/Dockerfile` | Runs `migrate`, `collectstatic`, then gunicorn (3 workers); prod settings; port 8000. |
| `worker` | build `server/Dockerfile` | `celery -A server worker -l INFO --concurrency=2`. |
| `beat` | build `server/Dockerfile` | `celery -A server beat`. |
| `client` | build `client/Dockerfile` | nginx runtime; port 3000→80; shares staticfiles volume. |

`server/Dockerfile`: multi-stage `python:3.12-slim`; builder installs
build-essential/libpq-dev/libmagic1; runtime installs libpq5, libmagic1,
poppler-utils, tesseract-ocr, libgl1, libglib2.0-0; non-root `appuser`;
gunicorn CMD; `DJANGO_SETTINGS_MODULE=server.settings.prod`.

`client/Dockerfile`: node:22-alpine build (`npm ci`, `npm run build`) →
nginx:alpine.

No `.github/` directory exists (no CI/CD), despite
`docs/ARCHITECTURE.md` §18.3 describing a GitHub Actions → ECR → ECS flow.

---

## 17. Verification performed (executed)

Phase 0 remediation verification (all executed 2026-12-17 unless noted):

- `cd server && .venv/bin/python -m pytest` → **42 passed** (2 pre-existing
  files with updated/removed tests + new `tests/test_phase0_remediation.py`).
- `.venv/bin/python manage.py check` → "System check identified no issues".
- `.venv/bin/python manage.py makemigrations --check --dry-run` →
  "No changes detected".
- `.venv/bin/ruff check apps server tests manage.py` → "All checks passed!".
- New behavior tests (`tests/test_phase0_remediation.py`) cover: subcategory
  nullable + category-delete deactivation, `ProtectedError` for
  `ProfilePrice` scope FKs and user FKs, DB check constraints
  (zero price, non-INR currency, scope/reference mismatch, zero salary),
  pagination default/max, and removal of `/api/v1/healthz`.
- Graphify: refreshed with `graphify update .` on 2026-12-18 (87 files,
  635 nodes, 949 edges, 63 communities; community labels partially
  placeholder because no LLM backend is configured).

Not verified here: Docker Compose (Docker unavailable in this session),
Vercel/ALB (no deployed environment), ML packages (not installed).

---

## 18. Issue register

| ID | Severity | Affected components | Evidence | Recommended resolution | Status |
|---|---|---|---|---|---|
| E-01 | High | All planned API endpoints (auth, employee, employer, catalog, pricing, cart, checkout, payments, discovery, tickets, admin) | Only `/admin/`, `/healthz`, `/api/v1/` are routed | Implement the endpoint catalogue from `docs/ARCHITECTURE.md` §11.2, phase by phase per `docs/IMPLEMENTATION_PLAN.md` | Open |
| E-02 | High | `apps.employees` model | `EmployeeProfile` is a Phase 1 shell; target schema (category/ML fields, skills, visibility, Experience, Education, EmployeeCV, UploadIntent) missing | Phase 3 schema work | Deferred to Phase 3 |
| E-03 | High | `apps/discovery`, `apps/payments`, missing `apps/tickets`, `apps/audit` | Directories `server/apps/discovery/` and `server/apps/payments/` are empty; no models for Cart, CartItem, Order, OrderItem, Payment, WebhookEvent, RefundRecord, PurchaseEntitlement, Ticket*, AuditLog, PlatformSetting, SettingRevision, UploadIntent, CVDownload | Phases 4-7 | Deferred |
| E-04 | High | Error contract | Implemented envelope is `{"error": {...}}`; docs specify `{"code", "message", "fields"}`; E-codes E001-E401 not implemented | Resolve contract; mapping documented in §11.4; implementation deferred to Phase 1 | Open (documented) |
| E-05 | High | Authorization | Permission codename catalogue declared (23 codenames) in `Meta.permissions`; no permission group model; `HasNamedPermission` cannot match any codename | Catalogue documented in §11.3; declaration/registration deferred to Phase 1 G1 task 1.5/1.6 | Open (documented) |
| E-06 | High | `apps/catalog`, `apps/pricing` | **Resolved 2026-12-17:** `Subcategory.category` nullable with custom deactivation `on_delete`; `ProfilePrice.category`/`subcategory` use PROTECT; user FKs on profile models use PROTECT | See §8 "Deletion behavior" | Resolved |
| E-07 | Medium | Audit | `record_audit()` persists `AuditLog` best-effort by default; `fail_closed=True` opt-in for admin writes inside transactions (`server/apps/core/audit.py:9-55`; `server/apps/audit/models.py:5`) | — (implemented) | Resolved |
| E-08 | Medium | Payments | Razorpay SDK pinned in `server/requirements.txt` but no Python code imports `razorpay` | Phase 5 | Open |
| E-09 | Medium | Infrastructure | No `.github/` directory; docs §18.3 describe GitHub Actions → ECR → ECS | Add CI/CD as Phase 8 / explicit infra decision | Open |
| E-10 | Medium | `client/` | Vite starter only; no router, state library, or API client | Port from `docs/design/pages/` via shared components; client design approval required | Open |
| E-11 | Medium | `server/server/settings/base.py` | **Resolved 2026-12-17:** `TwodotsPagination` (default 20, max 50, `?page_size=` clamped to 50) | `server/apps/core/pagination.py` | Resolved |
| E-12 | Low | Settings | **Resolved 2026-12-17:** decision documented in §3.2 (CSRF cookie intentionally not HttpOnly; session cookie is HttpOnly; CSRF protection unchanged) | `server/server/settings/base.py` | Resolved (decision documented) |
| E-13 | Low | Routing | **Resolved 2026-12-17:** duplicate `/api/v1/healthz` removed; `/healthz` is canonical; `/healthz` rewrite added to `client/vercel.json` | `server/apps/core/api_urls.py`, `client/vercel.json` | Resolved |
| E-14 | Low | Dependencies | **Resolved 2026-12-17:** `django-health-check` removed from `server/requirements.txt` | — | Resolved |
| E-15 | Low | JWT | **Resolved 2026-12-17:** SimpleJWT removed (not installed, no JWT authentication class, no `SIMPLE_JWT` settings, removed from requirements) | `server/server/settings/base.py`, `server/requirements.txt` | Resolved |
| E-16 | Low | Models | Partially resolved: constraints added for `ProfilePrice` (scope/price/currency/reference consistency) and `EmployeeProfile.expected_salary_paise`; other models documented as future work | `server/apps/pricing/models.py`, `server/apps/employees/models.py` | Partially resolved |
| E-17 | Low | `server/apps/accounts/__init__.py`, `server/apps/core/__init__.py` | **Resolved 2026-12-17:** `default_app_config` removed | — | Resolved |
| E-18 | Low | Local config | **Resolved 2026-12-17:** `.env` synchronized with `.env.example` | `.env` | Resolved |
| E-19 | Info | Graphify output | Refreshed 2026-12-18 via `graphify update .` (87 files, 635 nodes, 949 edges, 63 communities); community labels partially placeholder (no LLM backend) | `graphify-out/` | Resolved |


---

## 19. Recommended next implementation steps

1. Resolve the remaining open decisions that unblock phases (all recorded
   in §11 and §12): the display-name policy for previews (OQ-016 vs
   OQ-004), Vercel/ALB verification (OQ-023), permission-catalogue
   declaration and sign-off (G1), the E-code mapping implementation
   (Phase 1 task 1.12), OQ-029 legal copy (owner/legal), OQ-031 owner
   confirmation.
2. Phase 1 (per `docs/IMPLEMENTATION_PLAN.md` §5 and the task
   prerequisites in §13): auth/account endpoints, login/logout, password
   reset, `GET /auth/me`, permission catalogue declaration and groups,
   audit entries for registration/group changes, and the Phase 1
   frontend public layout (requires client design approval).
3. Phase 2: catalog/pricing/settings endpoints; the remaining DB
   constraints for future models (if any) via additive migrations.
4. Phase 3: employee profile schema, CV upload-intent flow, extraction,
   review/confirmation.
5. Phase 4-6: discovery, previews, cart, checkout, Razorpay, entitlements,
   protected access, CV downloads.
6. Phase 7: tickets, refunds, audit.
7. Phase 8: hardening, E2E, CI/CD (E-09), deployment docs.
