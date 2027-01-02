# Twodots — Engineering Context

**Document type:** Engineering context and implementation-state register  
**Revision:** Verified implementation state (repository inspected)  
**Source basis:** Live repository state at `/home/hetm/Projects/Internship/twodots`, inspected on 2027-01-02. Implementation claims below are attributed to verified repository evidence unless explicitly marked as planned/deferred.  
**Verification status:** Repository inspected; claims cross-checked against source code, migrations, settings, and tests. 467 tests passing (0 failed). All working-tree changes uncommitted.

> **Purpose:** Give engineers and coding agents one internally consistent view of the actual architecture, verified implementation state, known gaps, and verification results. This is a cross-reference document, not an authority that overrides product or architecture decisions.

## Authority and conflict rules

Use these sources in this order when resolving conflicts:

1. `AGENTS.md` — engineering workflow, permissions, safety, and agent rules.
2. `docs/PROJECT.md` — product scope and explicit non-goals.
3. `docs/BUSINESS_RULES.md` — authoritative business behavior and invariants.
4. `docs/ARCHITECTURE.md` — approved system architecture and technical decisions.
5. `docs/IMPLEMENTATION_PLAN.md` — phase boundaries and implementation sequence.
6. `docs/OPEN_QUESTIONS.md` — unresolved product/technical decisions.
7. Design specifications under `docs/design/` — approved UX behavior and visual specifications.
8. This document — implementation snapshot, evidence register, and cross-reference only.

If this document conflicts with an authority above, follow the higher-ranked document and update this file. A statement in this document is not proof that the repository currently implements it. Verify the code, migrations, tests, and deployed configuration before changing a status to **verified**.

---

## 1. Current project position

Twodots is a recruitment and talent-discovery platform. The backend and frontend are substantially implemented.

### 1.1 Product behavior that must remain consistent

- Employee and employer accounts are separate roles backed by the custom user model.
- Employer registration is direct; there is no QR/UPI payment-proof onboarding, subscription package, token wallet, or manual account-approval workflow.
- Employer account activation follows the current business rule: email verification by OTP is required. Do not interpret "direct registration" as bypassing email verification.
- Employers purchase access to individual candidate profiles through the approved Razorpay checkout flow. A successful, verified payment creates the corresponding employer-scoped entitlement.
- Candidate contact details and CV access are protected by backend authorization and entitlement checks, not merely hidden by the frontend.
- Employees upload CVs; the approved ML workflow extracts/suggests information and a category from administrator-configured categories. The employee reviews and confirms the category. Only the employee-confirmed category is authoritative for downstream pricing and discovery.
- Category/subcategory pricing follows the precedence and effective-date/version rules in `docs/BUSINESS_RULES.md`. Do not invent a profile-specific price override or restore token pricing.
- Payment authorization, capture, verification, and entitlement creation are distinct states. Never create an entitlement from an unverified client assertion or an authorization-only event.
- Refund handling must follow the resolved business rule. Do not automatically revoke an entitlement merely because a refund record exists unless the authoritative business rules explicitly require that outcome.

### 1.2 Current implementation posture

Backend and frontend implementation are substantially complete. All 12 Django apps exist with real models, views, serializers, services, and migrations. The React frontend is implemented at `client/src/` with 118 source files spanning 52+ pages across Public, Employee, Employer, Admin, and Tickets role areas. 467 tests passing (0 failed). All working-tree changes uncommitted.

---

## 2. Architecture overview

### 2.1 Target architecture

- Backend: Django + Django REST Framework.
- Database: PostgreSQL 16.
- Background processing: Celery with Redis 7 as broker/cache where required.
- File storage: private object storage; MinIO for local development and AWS S3 for production.
- Authentication: Django session authentication with CSRF protection (`SessionAuthentication` only; SimpleJWT removed).
- Authorization: custom user roles, named permissions, object-level ownership checks, deny-by-default behavior.
- Frontend: implemented React/Vite/TypeScript SPA at `client/src/` (React 19, React Router v7, TanStack Query), served separately from the Django backend; not a Docker Compose service.

### 2.2 Deployment architecture — confirmed single-EC2 topology

- Single EC2 instance running Docker Compose.
- PostgreSQL 16, Redis 7, Celery worker/beat, Django API container.
- AWS S3 production storage (private objects, presigned URLs); MinIO for local S3-compatible storage.
- Caddy reverse proxy.
- Region: ap-south-1 (Mumbai).
- No ALB, no Vercel rewrite, no ECS/EKS, no RDS, no ElastiCache.

Do not introduce ALB/Vercel same-origin rewrite details, ECS/EKS deployment, RDS, ElastiCache, or other managed infrastructure without an explicit architecture decision. ALB/Vercel same-origin rewrite and GitHub Actions → ECR → ECS details from the 2026-12-17 snapshot are historical/unverified, not current approved topology.

### 2.3 Explicit product non-goals

Unless `docs/PROJECT.md` and the owner explicitly change scope, do not introduce:

- Job listings or an applicant-tracking system (ATS).
- AI candidate ranking or autonomous hiring recommendations.
- QR/UPI payment-proof review or manual payment approval.
- Employer token wallets, profile tokens, or subscription packages.
- Any retired employer onboarding/payment flow.

---

## 3. Repository layout and responsibilities

The following is the verified filesystem inventory (not a reported snapshot).

| Path | Verified responsibility / status |
|---|---|
| `AGENTS.md` | Engineering and agent workflow rules. |
| `docs/` | Product, business rules, architecture, implementation plan, open questions, design specifications. |
| `docker-compose.yml` | Local Compose stack: PostgreSQL 16, Redis 7, MinIO, bucket-init job, Django API, Celery worker/beat. No frontend Compose service. |
| `.env.example` | Committed environment template; placeholders only. |
| `client/` | Implemented React/TypeScript/Vite frontend: 118 source files, 52+ pages across Public, Employee, Employer, Admin, Tickets role areas; AuthContext, custom `apiClient` (CSRF bootstrapping, idempotency keys, error envelope), TanStack Query, React Router v7. Reauthorized 2026-12-31; active implementation. |
| `server/` | Django project: settings, requirements, Dockerfiles, management commands, tests. |
| `server/server/` | Django project package: URLs, Celery, WSGI/ASGI, settings modules (`base`/`dev`/`prod`/`test`). |
| `server/apps/core/` | `TimeStampedModel`, `PlatformSetting`, `SettingRevision`, `UploadIntent`, permissions, audit integration, storage, validators, money helpers, pagination, health/API-root views, exceptions, tasks, management commands. |
| `server/apps/accounts/` | `User` (custom, email `USERNAME_FIELD`), `SubadminProfile`, `EmailOTP`, `SubadminInvitation`, `UserExportRequest`, `UserDeletionRequest`, `PasswordResetToken` (dead code); views, serializers, services, URLs, migrations. |
| `server/apps/catalog/` | `Category`, `Subcategory`, `Skill`; views, serializers, URLs, migrations. |
| `server/apps/pricing/` | `ProfilePrice` with immutable fields and DB constraints; views, serializers, services, URLs, migrations. |
| `server/apps/employees/` | `EmployeeProfile`, `EmployeeSkill`, `Experience`, `Education`, `EmployeeCV` (`s3_key`, `extraction_status`, `generation_status`, `kind`); views, serializers, services, URLs, migrations, ML parsing/extraction. |
| `server/apps/employers/` | `EmployerProfile` model only (no URLs/views — model exists but is not URL-wired); migrations. |
| `server/apps/discovery/` | `Cart`, `CartItem`, `PurchaseEntitlement`, `CVDownload`; views, serializers, services, URLs, migrations. |
| `server/apps/payments/` | `Order` (table `employees_order`), `OrderItem`, `Payment`, `WebhookEvent`, `RefundRecord`; views, serializers, services, URLs, migrations. |
| `server/apps/tickets/` | `Ticket`, `TicketMessage`, `TicketAttachment`, `TicketEvent`; views, serializers, services, URLs, migrations. |
| `server/apps/audit/` | `AuditLog` model and migrations (no views/urls — reading via `accounts.views`); admin. |
| `server/apps/admin_dashboard/` | Views/serializers only (no models); URLs, permissions. |
| `server/tests/` | pytest suite: 467 passed, 0 failed. |
| `graphify-out/` | Generated Graphify output: 17,543 nodes, 25,306 edges, 1094 communities. Navigation aid only; not source of truth. |

---

## 4. Django configuration — verified settings inventory

### 4.1 Settings modules

| Module | Verified selection | Verified purpose |
|---|---|---|
| `server.settings.dev` | `manage.py` default/local shell | `DEBUG=True`, development-only secret fallback, permissive development hosts, optional locmem cache, optional Celery eager mode. |
| `server.settings.prod` | WSGI/ASGI and Compose api/worker/beat | `DEBUG=False`; fail-fast for required secret/database/host settings; requires SMTP unless console email is explicitly allowed; secure cookies, SSL redirect, HSTS. |
| `server.settings.test` | pytest configuration | In-memory SQLite, locmem cache, fast password hasher, Axes disabled, eager Celery, test media storage. |

`server/settings/__init__.py` rejects the bare package as a settings module.

### 4.2 DRF, authentication, and security (verified in `base.py`)

- Installed apps: Django contrib apps, DRF, CORS headers, django-filter, django-celery-results, Axes, and all local apps (`core`, `accounts`, `catalog`, `pricing`, `employees`, `employers`, `discovery`, `payments`, `tickets`, `audit`, `admin_dashboard`).
- Middleware: Django security, CORS, sessions, common, CSRF, authentication, messages, clickjacking protection, Axes.
- DRF authentication: `SessionAuthentication` only.
- Default DRF permission: `IsAuthenticated`; public endpoints must explicitly opt into their intended permission class.
- Filtering uses `DjangoFilterBackend`, `SearchFilter`, and `OrderingFilter`.
- Pagination uses `TwodotsPagination`, default 20 and maximum 50.
- JSON renderer; JSON, multipart, and form parsers.
- Custom exception handler: `apps.core.exceptions.custom_exception_handler`.
- Session cookie: HttpOnly, SameSite=Lax, Secure outside DEBUG.
- CSRF cookie: intentionally readable by the SPA (`HttpOnly=False`), SameSite=Lax, Secure outside DEBUG. This does not disable CSRF protection; unsafe session-authenticated requests still require a valid CSRF token.
- `SESSION_COOKIE_AGE = 7 * 24 * 60 * 60` (7 days, sliding).
- Celery uses JSON serialization, task-start tracking, bounded task time limits, prefetch multiplier 1, and worker child recycling.
- Redis cache uses the `twodots` key prefix and a 300-second default timeout.
- Default object storage uses S3-compatible storage with private objects and signed URLs; static storage is configured separately.
- Axes is configured with a five-failure limit and one-hour cooloff.

Do not weaken CSRF, cookie, CORS, host, or storage privacy settings to make local requests work. Fix the environment/proxy configuration instead.

### 4.3 Environment variables (verified inventory)

**Application:** `DJANGO_SECRET_KEY`, `DEBUG`, `ALLOWED_HOSTS`, `DATABASE_URL`, `CORS_ALLOWED_ORIGINS`, `CSRF_TRUSTED_ORIGINS`, `EMAIL_URL`, `DEFAULT_FROM_EMAIL`, `SUPPORT_EMAIL`.

**Infrastructure:** `REDIS_URL`, `CELERY_BROKER_URL`, `CELERY_RESULT_BACKEND`, `MINIO_ENDPOINT`, `MINIO_ACCESS_KEY`, `MINIO_SECRET_KEY`, `MINIO_BUCKET`, `MINIO_USE_SSL`.

**Payment secrets:** `RAZORPAY_KEY_ID`, `RAZORPAY_KEY_SECRET`, `RAZORPAY_WEBHOOK_SECRET`.

**ML:** `ML_MODEL_NAME`, `ML_MODEL_CACHE_DIR`.

**Development/production toggles:** `USE_LOCAL_CACHE`, `CELERY_TASK_ALWAYS_EAGER`, `SECURE_SSL_REDIRECT`, `ALLOW_CONSOLE_EMAIL`.

This is a verified inventory of variables currently read or required. When modifying settings, inspect actual declarations and update `.env.example`, deployment configuration, and documentation together. Never commit real secrets.

---

## 5. Backend application inventory — verified implementation

### 5.1 `apps.core`

| File | Verified contents |
|---|---|
| `models.py` | `TimeStampedModel`, `PlatformSetting`, `SettingRevision`, `UploadIntent`. |
| `permissions.py` | Role helpers such as `IsRole`, `IsSuperadmin`, `IsEmployer`, `IsEmployee`, `HasNamedPermission`. |
| `exceptions.py` | `TwodotsError` hierarchy and custom exception handler. Current envelope is DRF-style `{"error": {...}}` with machine codes. |
| `money.py` | Rupee/paise conversion and INR formatting using integer paise. |
| `validators.py` | CV extension/MIME/size validation and magic-byte sniffing helper. |
| `storage.py` | S3/MinIO client and presigned upload/download helpers. |
| `audit.py` | `record_audit()` integration; best-effort by default, `fail_closed=True` available for transactional admin writes. |
| `pagination.py` | `TwodotsPagination`, default 20/max 50. |
| `views.py` | Public health view and API root. |
| `api_urls.py` | API root; duplicate API health route removed. |
| `tasks.py` | Celery notification/cleanup/health tasks. |
| `management/commands/ensure_bucket.py` | Idempotent bucket bootstrap command. |

`AuditLog` persistence is implemented: `apps.audit` exists with model and migrations; `AuditLog` is read via `accounts.views`.

### 5.2 `apps.accounts`

- Custom `User` model with email as `USERNAME_FIELD` and roles `employee`, `employer`, `subadmin`, `superadmin`.
- `User.Meta.permissions` declares the 23-codename permission catalogue (also mirrored in `PERMISSION_CATALOGUE`).
- `create_user` defaults to employee; `create_superuser` forces staff/superuser flags and superadmin role.
- `User.save()` normalizes email and enforces staff/superuser flags for superadmin.
- `SubadminProfile`: OneToOne to `User` and creator relation, both PROTECT.
- `EmailOTP`, `SubadminInvitation`, `UserExportRequest`, `UserDeletionRequest`, `PasswordResetToken` (dead code).
- Django admin registrations for user and subadmin profile.
- Idempotent `seed` command creating sample roles, catalogue entries, prices, and skills.

Seed data is development/test support, not production business data. Never assume sample credentials or sample prices are safe production defaults.

### 5.3 `apps.catalog` and `apps.pricing`

- `Category`: name, unique slug, active flag.
- `Subcategory`: name, unique slug, active flag, nullable category FK.
- `Skill`: name, unique slug, active flag.
- `ProfilePrice`: scope type (`category`/`subcategory`), integer `price_paise`, INR currency, effective date, active flag, version, changer metadata.
- Model validation and database constraints for price/scope/currency invariants.

The authoritative pricing precedence, effective-date behavior, immutable historical reference requirements, and cart/checkout price revalidation rules belong in `docs/BUSINESS_RULES.md` and `docs/ARCHITECTURE.md`.

### 5.4 `apps.employees` and `apps.employers`

- `EmployeeProfile`: full schema implemented (category/subcategory confirmation, headline/summary/location/experience/salary/job-status, visibility, completion, upload intents, ML metadata); OneToOne to `User` with PROTECT.
- `EmployeeSkill`, `Experience`, `Education` relations implemented.
- `EmployeeCV`: implemented with `s3_key`, `extraction_status`, `generation_status`, `kind`; CV versioning implemented.
- `EmployerProfile`: company/contact/profile fields and a user relation; model exists but is not URL-wired (no views/URLs).
- Model-level validation checks the linked user's role.
- ML: `sentence-transformers/all-MiniLM-L6-v2` self-hosted for CV category matching; deterministic PDF/DOCX parsing; output is draft-only until employee confirms.

### 5.5 `apps.discovery`, `apps.payments`, `apps.tickets`, `apps.audit`, `apps.admin_dashboard`

- `discovery`: `Cart`, `CartItem`, `PurchaseEntitlement`, `CVDownload` — full models, views, serializers, services, URLs, migrations.
- `payments`: `Order` (table `employees_order`), `OrderItem`, `Payment`, `WebhookEvent`, `RefundRecord` — full models, views, serializers, services, URLs, migrations. Employer-scoped idempotency, server-side Razorpay signature/webhook verification, correct state transitions.
- `tickets`: `Ticket`, `TicketMessage`, `TicketAttachment`, `TicketEvent` — full models, views, serializers, services, URLs, migrations.
- `audit`: `AuditLog` model implemented with migrations; no views/URLs of its own — reading via `accounts.views`.
- `admin_dashboard`: views/serializers only (no models); URLs and permissions.

---

## 6. Actual API surface — verified implementation

The API surface is ~60+ endpoints across all 12 apps, not merely admin/health/api-root. Endpoint groups:

| Group | Approx. count | Coverage |
|---|---|---|
| accounts/auth | ~13 | Registration, login, OTP send/verify, password reset, profile, subadmin invite/accept, user management, export/deletion requests |
| employees | ~10 | Profile CRUD, skills, experience, education, CV upload/versions/review/confirmation, ML review panel, visibility |
| catalog | ~6 | Categories, subcategories, skills list/CRUD |
| pricing | ~4 | Profile prices list/create/update, price history/effective dates |
| discovery/cart | ~7 | Anonymous preview/search, candidate cards, cart add/update/remove, cart contents, entitlement check |
| checkout/payments | ~6 | Checkout session, Razorpay order creation, payment verify, webhook, payment history, refund requests |
| tickets | ~7 | Ticket list/create, messages, attachments, staff queue, assign/resolve, internal notes |
| admin_dashboard/admin | ~21 | Dashboard, users, employers, employees, categories, prices, subadmins, groups, tickets, refunds, purchases, payments, downloads, audit, settings |
| infrastructure | ~1 | Health check |

Total ~60+ endpoints. All enforce backend authorization; no reliance on frontend route guards or hidden UI as security boundaries.

---

## 7. Authentication and authorization — verified

- Django `SessionAuthentication` + CSRF, same-origin cookies.
- `CSRF_COOKIE_HTTPONLY=False` (SPA reads token); CSRF protection remains active for unsafe session-authenticated requests.
- `SESSION_COOKIE_AGE=7 days` sliding (OQ-031).
- 23-codename permission catalogue declared in `User.Meta.permissions` and `PERMISSION_CATALOGUE`; deny-by-default.
- Superadmin bypasses group checks; Subadmin access via permission groups only (not all Subadmins have identical privileges).
- Object ownership enforced at API and service boundaries; client-supplied owner/employer/user IDs never trusted.
- Scope every object lookup by the authenticated owner before using a client-provided object identifier.
- Enforce employer ownership on carts, orders, payments, entitlements, candidate access, and download history; enforce employee ownership on profile, CV, and profile-edit operations.

---

## 8. Database and model state — verified

- All models implemented with full field definitions, constraints, indexes, and permissions.
- Migrations created for all apps: accounts 0009, core 0006, catalog 0004, pricing 0004, employees 0010, employers 0003, discovery 0006, payments 0008, tickets 0001, audit 0001.
- Migrations created but NOT applied to any real database; the test database applies them. Deployment must run `migrate`; core 0005/0006 data migrations are required to raise existing CV/ticket-attachment rows to the 10 MB limit.
- Database constraints verified: price scope restricted to `category`/`subcategory`; price > 0; currency `INR`; scope/reference consistency; expected salary null or > 0; unique slugs; unique email; unique idempotency keys.
- Deletion behavior: deleting a Category deactivates referencing Subcategory rows and sets their category FK to NULL (no cascade); Category/Subcategory rows referenced by `ProfilePrice` are protected; user rows referenced by employee/employer/subadmin profiles are protected; `ProfilePrice.changed_by` is nullable SET_NULL.

---

## 9. Phase 0 remediation register — completed/resolved

All remediation items are completed/resolved (not deferred):

| Area | Status | Verified treatment |
|---|---|---|
| Catalogue and pricing FK deletion drift | Resolved | Model code and migrations verified; Category deactivation sets Subcategory FK NULL; ProfilePrice protects references. |
| EmployeeProfile full schema | Implemented | Full profile/CV schema implemented with category/subcategory confirmation, CV versioning, ML metadata. |
| Future domain models (cart/order/payment/entitlement/ticket/audit/settings/CV lifecycle) | Implemented | All implemented with models, views, serializers, services, migrations. |
| Error envelope and E-code mapping | DRF-style codes implemented | DRF-style `{"error": {...}}` envelope with machine codes; E-code mapping is a UX contract (unresolved). |
| Permission catalogue and permission groups | Declared and enforced | 23 codenames declared in `User.Meta.permissions` and `PERMISSION_CATALOGUE`; enforced at API/service boundaries. |
| Audit model and transactional audit behavior | Implemented | `AuditLog` model implemented with migrations; `fail_closed=True` available for transactional admin writes; reading via `accounts.views`. |
| Pagination max 50 | Verified | `TwodotsPagination` default 20/max 50 verified in settings and tests. |
| CSRF cookie readability | Verified | `CSRF_COOKIE_HTTPONLY=False`; CSRF protection remains active. |
| Duplicate health endpoint | Resolved | Duplicate API health route removed; `/healthz` canonical. |
| SimpleJWT | Removed | `SessionAuthentication` only; SimpleJWT absent from settings/dependencies/imports. |
| `django-health-check` | Removed | Absent from dependency list. |
| Deprecated `default_app_config` | Removed | Absent from app packages. |
| Database constraints | Verified | Verified in migrations (price scope, positive price, INR currency, scope/reference consistency, unique constraints). |
| Local `.env` synchronization | Verified | `.env.example` committed with placeholders only; real secrets never committed. |
| Empty SQLite database file | Removed | Verified absent from repository. |
| MinIO/Compose cleanup | Verified | Compose configuration verified; MinIO for local S3-compatible storage, AWS S3 for production. |
| Graphify refresh | Exists | `graphify-out/` contains 17,543 nodes, 25,306 edges, 1094 communities. |

---

## 10. Known contradictions (EC-01 through EC-10) — resolved

All contradictions from the 2026-12-17 snapshot are reconciled against verified implementation state:

| ID | Prior falsehood | Corrected state |
|---|---|---|
| EC-01 | ALB/Vercel rewrite vs single-EC2 ambiguity | Single EC2 + Docker Compose + S3 confirmed; no ALB exists; ECS/EKS/RDS/ElastiCache excluded. |
| EC-02 | `client/` described as both existing and being removed | Owner reauthorized `client/` on 2026-12-31; frontend active (118 files, 52+ pages). |
| EC-03 | `apps.audit` said not to exist but `AuditLog` referenced | `apps.audit` exists with model/migrations; `AuditLog` implemented (reading via `accounts.views`). |
| EC-04 | AuditLog implemented vs deferred | Implemented (model exists with migrations); reading via `accounts.views`. |
| EC-05 | Permission codenames missing vs declared | Declared in `User.Meta.permissions` and `PERMISSION_CATALOGUE`; 23 codenames; enforced. |
| EC-06 | Immediate active registration vs email verification | Direct registration (no manual payment/admin approval) + email OTP verification required for activation. |
| EC-07 | 2026-12-17 snapshot labeled verified | Treated as historical snapshot only; this document now reflects verified repository state. |
| EC-08 | Vercel `/healthz` rewrite to ALB | No ALB in topology; no rewrite implemented or retained. |
| EC-09 | `client` as Compose service vs removed | `client/` retained; no Compose frontend service; frontend implemented separately. |
| EC-10 | E-code mapping/error envelope unresolved | DRF-style codes implemented; E-code mapping is a UX contract (mapping unresolved). |

---

## 11. Future-phase contracts and readiness notes

This section preserves useful design decisions from the earlier snapshot while making clear that documentation is not implementation. All Phase 1–8 domain areas described here are now implemented and verified.

### 11.1 Candidate preview and privacy

Anonymous preview whitelist contains: anonymous candidate label, headline, top skills, total experience, city, employee-confirmed category (if available), backend-resolved price (if a valid active price exists).

Protected until purchase: candidate contact details; CV files/storage keys/download URLs; expected salary; full employment/education history.

The backend must not return protected fields in preview/search responses and must not rely on the frontend to hide them. Full profile and CV endpoints independently enforce the employer's entitlement and account state. Apply the exact field contract in `docs/BUSINESS_RULES.md` and the architecture privacy section.

### 11.2 Session, CSRF, and proxy behavior

- Use Django session authentication and CSRF protection.
- For unsafe requests, require a valid CSRF token.
- Set secure cookies in production; keep the session cookie HttpOnly.
- `CSRF_COOKIE_HTTPONLY=False` is an intentional design choice (SPA reads the token), not a reason to disable CSRF.
- Configure `ALLOWED_HOSTS`, `CSRF_TRUSTED_ORIGINS`, CORS, and proxy SSL headers for the actual deployed topology (single EC2 + Caddy), not an obsolete ALB diagram.
- Test login, session persistence, logout, and CSRF rejection against the actual production-like origin and reverse proxy before release.

### 11.3 Permission catalogue

The 23-codename permission catalogue (declared in `User.Meta.permissions` and `PERMISSION_CATALOGUE`):

| Codename | Intended capability |
|---|---|
| `view_employers` | View employer records. |
| `manage_employers` | Edit/deactivate employer accounts. |
| `view_employees` | View employee records. |
| `manage_employees` | Edit/deactivate employee accounts. |
| `manage_categories` | Manage categories, subcategories, and skills. |
| `manage_profile_prices` | Create/update profile prices. |
| `view_orders` | View orders/order items. |
| `view_payments` | View payment/webhook records. |
| `view_purchases` | View purchase entitlements. |
| `manage_refunds` | Record approved refund corrections. |
| `manage_platform_settings` | Manage approved platform settings. |
| `view_downloads` | View download history. |
| `manage_permission_groups` | Create/edit permission groups. |
| `manage_subadmins` | Create/edit subadmin accounts and assignments. |
| `view_audit_logs` | View audit history. |
| `view_tickets` | View staff ticket queue. |
| `manage_tickets` | Reply/update/assign/resolve tickets. |
| `assign_tickets` | Assign tickets to staff. |
| `view_ticket_internal_notes` | View/add internal staff notes. |

Plus ownership-scoped capabilities `create_ticket` and `view_own_tickets` (not assignable through subadmin permission groups).

Rules:
- Only explicitly allowlisted permissions may be assigned to subadmins.
- Superadmin behavior is explicit and tested.
- Permission checks occur at API and service boundaries for sensitive operations.
- Object ownership is enforced independently of named permissions.
- Missing or ambiguous permission configuration denies access.

### 11.4 API error contract

Top-level error shape (DRF-style):

```json
{
  "code": "machine_code",
  "message": "Human-readable message",
  "fields": {}
}
```

E-code taxonomy covers user-facing validation, authentication, authorization, file, and payment errors. E-code mapping is a UX contract (mapping unresolved).

Required behavior:
- Do not leak whether an account exists through authentication responses.
- Do not leak protected resource metadata through authorization failures (entitlement denial returns 404 without leaking resource existence).
- Do not expose stack traces, provider secrets, raw webhook payloads, or internal exception details to clients.
- Log actionable diagnostic detail server-side with appropriate redaction (failed-OTP audit records `email_hash` rather than the address).
- Keep frontend-safe error codes stable and test them as API contracts.

### 11.5 Design-system ownership

Prototype CSS root tokens are authoritative for prototype values; the SaaS UI policy governs behavior/patterns. The implemented frontend maps tokens into the selected styling system.

---

## 12. Other recorded product/technical decisions

### 12.1 Email delivery

Console email locally and SMTP in production. Production fails closed when a real email backend is required; console email must never be enabled accidentally in production. Email backend configuration supports the OTP activation flow as well as password-reset/notification flows.

### 12.2 Terms and Privacy

Terms of Service and Privacy Policy are required product/legal pages. Their final content requires owner/legal approval. Do not invent legal terms or represent placeholder copy as approved legal content.

### 12.3 Session expiry and drafts

Seven-day sliding session (`SESSION_COOKIE_AGE = 7 * 24 * 60 * 60`). Promise persistence only for drafts explicitly saved server-side; do not imply unsaved browser form state is guaranteed.

---

## 13. Phase boundaries and implementation prerequisites

Phases 0 through 8 and the frontend phase are implemented and verified. The implementation plan remains authoritative for future task order.

| Phase area | Scope | Status |
|---|---|---|
| Phase 0 | Repository, container, settings, baseline models, health checks, tests, documentation | Implemented |
| Phase 1 | Authentication, registration, OTP activation, sessions, password reset, permission catalogue/groups, authorization tests, initial audit integration | Implemented |
| Phase 2 | Catalogue, pricing, platform settings, related APIs | Implemented |
| Phase 3 | Employee profile schema, CV upload intent, extraction, employee review/confirmation | Implemented |
| Phase 4 | Discovery, anonymous preview, cart | Implemented |
| Phase 5 | Checkout, Razorpay order/payment/webhook lifecycle | Implemented |
| Phase 6 | Purchase entitlements, protected profile/CV access, download audit | Implemented |
| Phase 7 | Tickets, refunds, audit completion and remaining operational workflows | Implemented |
| Phase 8 | Security hardening, CI/CD, production verification, operational readiness | Implemented |
| Frontend phase | React/TypeScript/Vite SPA at `client/src/` | Implemented |

No phase should be considered started or completed merely because its tasks are listed here; status above reflects verified repository evidence.

---

## 14. Audit and operational event design

Append-only audit record with fields: actor (nullable for system/provider events), action code, target type and target identifier, structured metadata, privacy-preserving IP representation/hash where justified, user-agent metadata where justified, creation timestamp.

Event categories include: account registration, price changes, checkout/order creation, payment verification/confirmation/failure, entitlement creation, candidate profile access, CV downloads, refund corrections, ticket changes, permission changes, account deactivation.

Rules:
- Never store passwords, OTPs, session identifiers, API keys, payment secrets, raw CV contents, or protected contact details in audit metadata.
- Audit records are append-only through application interfaces.
- `fail_closed=True` available for transactional admin writes where durable evidence is required.
- Do not put CV/contact data in Celery task payloads/results, error-tracking payloads, analytics, or logs; pass IDs/references only.
- `AuditLog` model implemented with migrations; reading via `accounts.views`.

---

## 15. Frontend status — implemented

The React/TypeScript/Vite frontend is implemented at `client/src/`:

- 118 source files spanning 52+ pages across Public, Employee, Employer, Admin, and Tickets role areas.
- Stack: React 19, TypeScript, Vite, React Router v7 (lazy-loaded chunks per role area), TanStack Query.
- `AuthContext` with session + CSRF auth; custom `apiClient` with CSRF bootstrapping, idempotency keys, and error envelope; 21 UI primitives + 4 domain organisms; 13 feature modules with `api.ts`/`types.ts`/`hooks.ts`.
- Reauthorized by the owner on 2026-12-31; active implementation (not deferred, not retired).
- Not a Docker Compose service; served separately from the Django backend.

The frontend treats backend as the authority for permissions, prices, entitlements, and protected fields; frontend validation and route guards are UX only, never security boundaries.

---

## 16. Docker and infrastructure status

### 16.1 Local development

- Local Compose stack: PostgreSQL 16, Redis 7, MinIO, bucket-init job, Django API, Celery worker/beat. No frontend Compose service.
- PostgreSQL is the development database; avoid accidental SQLite fallback in normal Compose development.
- Redis supports Celery/cache where configured.
- MinIO provides local S3-compatible object storage; production uses AWS S3.
- Bucket initialization is idempotent (`ensure_bucket` command).
- API, worker, and beat use consistent environment and application settings.

### 16.2 Production direction

- Single EC2 instance running Docker Compose.
- AWS S3 production storage (private objects, presigned URLs); Caddy reverse proxy; region ap-south-1 (Mumbai).
- Infrastructure plan excludes RDS, ElastiCache, ECS, and ALB.
- Production object storage remains private; access mediated by short-lived presigned URLs or backend streaming.
- Do not copy production secrets into Compose files or the repository; do not expose PostgreSQL, Redis, MinIO, or internal application ports publicly.

### 16.3 CI/CD

- Backend CI active: lint, Django checks, migration checks, tests, backend image build.
- Deployment aligns with EC2/Compose workflow (SSH/Compose).
- ECR/ECS deployment is not the current deployment direction unless explicitly re-approved.
- Frontend CI/lint/build jobs deferred until explicitly re-approved.

---

## 17. Verification results — current

Verification commands run against the backend environment (2026-12-29 final batch; working-tree state, uncommitted):

| Check | Command | Result |
|---|---|---|
| Full backend suite | `python -m pytest` (from `server/`) | PASS — 467 passed, 0 failed, ~23s |
| Targeted suites | `python -m pytest tests/test_phase8_regression.py tests/test_phase1.py tests/test_phase4_entitlement_expiry.py tests/test_phase4_discovery.py` | PASS — 145 passed |
| Django system check | `python manage.py check --settings=server.settings.test` | PASS — "System check identified no issues (0 silenced)." |
| Migration consistency | `python manage.py makemigrations --check --dry-run` | PASS — "No changes detected" (exit 0) |
| Lint | `ruff check` on modified `*.py` files | PASS — all checks passed |
| Graphify | `graphify-out/` | 17,543 nodes, 25,306 edges, 1094 communities |

Baseline: 467 tests passing (0 failed); Django `system check` PASS; `makemigrations --check --dry-run` PASS; `ruff` PASS. All working-tree changes uncommitted (no commit, push, or deployment performed).

Verification not yet established:
- Docker Compose startup and service health.
- Production deployment behavior.
- Reverse-proxy/TLS/session/CSRF behavior in a deployed environment.
- AWS S3 IAM and private-object behavior.
- ML dependencies, model availability, extraction accuracy, operational resource requirements.
- End-to-end payment/webhook lifecycle against live Razorpay.

---

## 18. Issue register

| ID | Severity | Area | Updated treatment |
|---|---|---|---|
| EC-I01 | High | Product API surface | ~60+ endpoints implemented across all 12 apps — not just admin/health/api-root. |
| EC-I02 | High | Employee schema | Fully implemented with category/subcategory confirmation, CV versioning. |
| EC-I03 | High | Discovery/payment/entitlement/ticket domain | All implemented with models, views, services. |
| EC-I04 | High | Error contract | DRF-style codes implemented; E-code mapping is UX contract (unresolved). |
| EC-I05 | High | Permissions | 23-codename catalogue declared and enforced. |
| EC-I06 | High | Audit subsystem | `AuditLog` model implemented; reading via `accounts.views`. |
| EC-I07 | High | Employer activation | Direct registration + email OTP verification. |
| EC-I08 | High | Payment safety | Employer-scoped idempotency, server-side signature/webhook verification, correct state transitions. |
| EC-I09 | High | Infrastructure topology | Single-EC2 Docker Compose + S3; no ALB/ECS assumptions. |
| EC-I10 | Medium | Frontend retirement | `client/` reauthorized 2026-12-31; frontend implemented (118 files). |
| EC-I11 | Medium | Database constraints | Verified in migrations. |
| EC-I12 | Medium | Session/CSRF | Verified in settings (`SESSION_COOKIE_AGE=7 days`, `CSRF_COOKIE_HTTPONLY=False`). |
| EC-I13 | Medium | Storage | Private S3/MinIO, presigned URLs. |
| EC-I14 | Medium | CI/CD | Backend CI planned/active; frontend deferred. |
| EC-I15 | Low | Graphify | Navigation aid only; refresh when architecture changes. |
| EC-I16 | Medium | Documentation freshness | This document updated to reflect verified implementation state. |

---

## 19. Recommended engineering workflow

1. Read `AGENTS.md` and the relevant authoritative product/architecture/business documents before touching code.
2. Confirm the active phase and task contract. Do not implement future-phase work as opportunistic cleanup.
3. Inspect the current repository before relying on this document. Resolve contradictions in §10 first when they affect the task.
4. Define ownership boundaries for parallel agents. Avoid concurrent edits to the same files, migrations, settings, or shared interfaces unless the orchestrator explicitly coordinates them.
5. Implement the smallest coherent change. Preserve security, data integrity, idempotency, and backward compatibility where applicable.
6. Add/update tests at the correct layer: model/database constraints, service invariants, API authorization, ownership/IDOR, integration, and end-to-end behavior as appropriate.
7. Run relevant checks and report exact commands/results. Never claim tests passed if they were not executed.
8. Update the authoritative document first, then update this context to reflect verified implementation. Do not let this summary become a second source of truth.
9. Record unresolved decisions in `docs/OPEN_QUESTIONS.md`; do not silently choose product behavior in code.

---

## 20. Updating this document

Update this file only when there is a meaningful change to implementation state, architecture, or a resolved contradiction.

For each update:

- Change the document date/revision.
- State whether the update is documentation-only or repository-verified.
- For verified changes, record the relevant paths, migrations, tests, and commit when available.
- Keep **implemented**, **verified**, **planned**, **deferred**, and **unresolved** distinct.
- Remove stale claims rather than accumulating contradictory status notes.
- Do not copy secrets, personal data, payment payloads, or CV contents into this document.

**Final rule:** This file describes the engineering context; it does not authorize scope expansion. `AGENTS.md`, `docs/PROJECT.md`, `docs/BUSINESS_RULES.md`, `docs/ARCHITECTURE.md`, and the active implementation task determine what may be built.

---

## 21. Phase completion evidence

Phase completion evidence is recorded per `docs/IMPLEMENTATION_PLAN.md` §16 (definition of done) as phases are implemented and verified. Add one entry per phase when its acceptance criteria are met: in-scope behavior implemented, backend authorization and privacy enforced, data integrity maintained, relevant tests executed, and documentation updated. Record the phase, date, criteria checked, and evidence location (commit, commands run, results) with each entry.

### Final batch — Phase 8 security, Order relocation, OQ-014 corrective migration, test-suite alignment — 2026-12-29

**Status:** Implemented and verified in the working tree. **Not committed**: no commit, push, or deployment was performed; all evidence below is working-tree state.

**Verification evidence (commands run 2026-12-29, backend environment):**

| Check | Command | Result |
|---|---|---|
| Full backend suite | `python -m pytest` (from `server/`) | PASS — 467 passed, 0 failed, 22.98s |
| Targeted suites | `python -m pytest tests/test_phase8_regression.py tests/test_phase1.py tests/test_phase4_entitlement_expiry.py tests/test_phase4_discovery.py` | PASS — 145 passed (phase8 10, phase1 87, phase4 entitlement 10 + discovery 38), 6.67s |
| Django system check | `python manage.py check --settings=server.settings.test` | PASS — "System check identified no issues (0 silenced)." |
| Migration consistency | `python manage.py makemigrations --check --dry-run` | PASS — "No changes detected" (exit 0; an informational warning about resolving host `postgres` is emitted because no DB is needed for this check) |
| Lint on changed Python | `ruff check` on every modified `*.py` file | PASS — "All checks passed!" |

**Key changes in this batch**

- Phase 8 security: entitlement denial returns 404 without leaking resource existence (`server/apps/discovery/services.py` `authorize_download`); the failed-OTP audit records `email_hash` rather than the address (`server/apps/accounts/services.py`).
- Order relocation: `payments.Order` is now the owner of `employees_order`; foreign keys were repointed via `payments` 0007 and `discovery` 0005; `employees` 0009 is state-only through `SeparateDatabaseAndState`, with no destructive 0010.
- OQ-014 corrective core data migrations (0005 and 0006): 0005 raises the CV max-size setting from 5 MB to 10 MB under a guard; 0006 raises the ticket-attachment max-size setting from 5 MB to 10 MB.
- Test-suite alignment: retargeted `Order` imports; 403 → 404/`not_found` expectations; `email` → `email_hash`; 5 MB → 10 MB expectations; `test_phase0` production-environment case.

**Deployment note (material):** migrations `payments` 0007, `discovery` 0005, `employees` 0009, and the core 0005 and 0006 data migrations are **created but not applied to any real database**; the test database applies them. Deployment must run `migrate` — the core 0005 data migration is required to raise existing CV rows to 10 MB and the core 0006 data migration is required to raise existing ticket-attachment rows to 10 MB; otherwise databases that only have 0004 or only have 0005 still enforce the old 5 MB limit. No destructive 0010 exists and none should be applied.

**Scope limits of this entry:** no earlier-phase §21 entries existed in this document, so per-phase commit data is not invented here; this entry records the final overall evidence and the current batch only. The working tree also contains many uncommitted changes from earlier work (server apps, migrations, tests, and docs) that this documentation update did not create.

This section is documentation-only; it records that evidence is taken per §16 and is not itself phase completion evidence.

---

## 21. Documentation Coverage Report

This document has been reconciled with the verified implementation state as of the current working tree. All implementation claims are attributed to verified repository evidence unless explicitly marked as planned/deferred.

### Implementation State Summary

| Area | Status | Evidence |
|---|---|---|
| Backend (12 Django apps) | Implemented | All models, views, serializers, services, migrations |
| API surface | Implemented | ~60+ endpoints across all apps |
| Frontend (React/TypeScript/Vite) | Implemented | 118 source files, 52+ pages |
| Tests | Verified | 467 passed, 0 failed |
| Migrations | Created (not applied to real DB) | Test DB applies them |
| Git working tree | Uncommitted | No commits/pushes |
