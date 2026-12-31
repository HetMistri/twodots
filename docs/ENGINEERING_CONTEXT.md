# Twodots — Engineering Context

**Document type:** Engineering context and implementation-state register  
**Revision:** Reconciled replacement  
**Source basis:** User-supplied Engineering Context snapshot dated 2026-12-17, with later project decisions supplied in the conversation through 2026-12-28.  
**Verification status:** Documentation reconciliation only. The repository was not inspected during this revision; implementation claims below are attributed to the supplied snapshot unless explicitly marked as requiring verification.

> **Purpose:** Give engineers and coding agents one internally consistent, carefully qualified view of the intended architecture, reported implementation state, known gaps, and next verification work. This is a cross-reference document, not an authority that overrides product or architecture decisions.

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

Twodots is a recruitment and talent-discovery platform. The backend is the active engineering focus. The frontend is intentionally deferred until the client approves the design and is then recreated as a new application; do not resume frontend implementation as an incidental part of backend work.

### 1.1 Product behavior that must remain consistent

- Employee and employer accounts are separate roles backed by the custom user model.
- Employer registration is direct; there is no QR/UPI payment-proof onboarding, subscription package, token wallet, or manual account-approval workflow.
- Employer account activation follows the current business rule: email verification by OTP is required. Do not interpret “direct registration” as bypassing email verification.
- Employers purchase access to individual candidate profiles through the approved Razorpay checkout flow. A successful, verified payment creates the corresponding employer-scoped entitlement.
- Candidate contact details and CV access are protected by backend authorization and entitlement checks, not merely hidden by the frontend.
- Employees upload CVs; the approved ML workflow extracts/suggests information and a category from administrator-configured categories. The employee reviews and confirms the category. Only the employee-confirmed category is authoritative for downstream pricing and discovery.
- Category/subcategory pricing follows the precedence and effective-date/version rules in `docs/BUSINESS_RULES.md`. Do not invent a profile-specific price override or restore token pricing.
- Payment authorization, capture, verification, and entitlement creation are distinct states. Never create an entitlement from an unverified client assertion or an authorization-only event.
- Refund handling must follow the resolved business rule. Do not automatically revoke an entitlement merely because a refund record exists unless the authoritative business rules explicitly require that outcome.

### 1.2 Current implementation posture

The supplied snapshot reports a Phase 0 backend scaffold and remediation, not a complete product. The actual API surface described in the snapshot is very small. Phase 1 and later product workflows must not be described as implemented until verified in code and tests.

The supplied snapshot is dated 2026-12-17 and contains internal contradictions. Sections below preserve useful reported details but explicitly flag claims that require repository verification.

---

## 2. Architecture overview

### 2.1 Target architecture

- Backend: Django + Django REST Framework.
- Database: PostgreSQL.
- Background processing: Celery with Redis as broker/cache where required.
- File storage: private object storage; MinIO for local development and AWS S3 for production.
- Authentication: Django session authentication with CSRF protection. SimpleJWT was reported removed and must not be reintroduced without an explicit architecture decision.
- Authorization: custom user roles, named permissions, object-level ownership checks, and deny-by-default behavior.
- Frontend: deferred. The planned recreation uses Vite, React, TypeScript, React Router, and TanStack Query, subject to client design approval and pinned versions at implementation time.

### 2.2 Deployment architecture — do not mix historical proposals

The supplied snapshot describes an ALB, Vercel rewrites, and an ECR/ECS deployment proposal in places, while the later infrastructure direction supplied for Twodots is a single EC2 instance running Docker Compose, with S3 for production file storage. The single-EC2 plan explicitly excludes RDS, ElastiCache, ECS, and ALB.

Therefore:

- Treat ALB/Vercel same-origin rewrite details in the 2026-12-17 snapshot as **historical/unverified**, not as the current approved backend topology.
- Treat GitHub Actions → ECR → ECS as a historical proposal, not an approved deployment path.
- Use the latest approved infrastructure document as the authority for production topology, networking, secrets, backups, and deployment. The currently supplied direction is single EC2 + Docker Compose + S3.
- Vercel may remain a future frontend hosting option only if it is explicitly retained in the latest approved architecture. Do not assume an ALB exists or configure a Vercel rewrite to one.
- Do not introduce RDS, ElastiCache, ECS, ALB, or other managed infrastructure without an explicit scope/architecture decision.

### 2.3 Explicit product non-goals

Unless `docs/PROJECT.md` and the owner explicitly change scope, do not introduce:

- Job listings or an applicant-tracking system (ATS).
- AI candidate ranking or autonomous hiring recommendations.
- QR/UPI payment-proof review or manual payment approval.
- Employer token wallets, profile tokens, or subscription packages.
- Any retired employer onboarding/payment flow.

---

## 3. Repository layout and responsibilities

The following is the layout reported by the supplied snapshot. It is not a live filesystem listing.

| Path | Reported responsibility / status |
|---|---|
| `AGENTS.md` | Engineering and agent workflow rules. |
| `docs/` | Product, business rules, architecture, implementation plan, open questions, and design specifications. |
| `docker-compose.yml` | Local infrastructure and application services. Frontend deferral in the historical snapshot was superseded by the owner's 2026-12-31 reauthorization of `client/`. |
| `.env.example` | Committed environment template; placeholders only. |
| `client/` | Active React/Vite frontend, reauthorized by the owner on 2026-12-31. Maintain against the approved design specifications and verify backend authorization. |
| `server/` | Django project, settings, requirements, Dockerfiles, management commands, and tests. |
| `server/server/` | Django project package: URLs, Celery, WSGI/ASGI, and settings modules. |
| `server/apps/core/` | Shared models, permissions, exceptions, money helpers, validators, storage helpers, audit integration, health/API-root views, pagination, and management commands. |
| `server/apps/accounts/` | Custom user, subadmin profile, admin registration, and seed command. |
| `server/apps/catalog/` | Category, subcategory, and skill models. |
| `server/apps/pricing/` | Profile pricing model and validation. |
| `server/apps/employees/` | Employee profile shell in the reported Phase 0 snapshot. Full profile/CV schema is deferred. |
| `server/apps/employers/` | Employer profile model. |
| `server/apps/discovery/`, `server/apps/payments/` | Reported as empty target-app directories. Verify before relying on this. |
| `server/apps/tickets/`, `server/apps/audit/`, `server/apps/ml/` | Reported as absent in one section, but `apps.audit.models.AuditLog` is referenced elsewhere. This is an unresolved inventory contradiction; inspect the repository before asserting presence/absence. |
| `tests/` | Reported Phase 0 pytest suite. |
| `graphify-out/` | Generated Graphify output; reported ignored/untracked. |
| `phase_0_progress.md` | Phase 0 execution log. |

The target app layout and future modules are defined by `docs/ARCHITECTURE.md`. Do not create future-phase apps/models merely to make the repository resemble the target tree; respect the implementation plan and current phase boundary.

---

## 4. Django configuration — reported snapshot

### 4.1 Settings modules

| Module | Reported selection | Reported purpose |
|---|---|---|
| `server.settings.dev` | `manage.py` default/local shell | `DEBUG=True`, development-only secret fallback, permissive development hosts, optional locmem cache, optional Celery eager mode. |
| `server.settings.prod` | WSGI/ASGI and Compose api/worker/beat | `DEBUG=False`; fail-fast for required secret/database/host settings; requires SMTP unless console email is explicitly allowed; secure cookies, SSL redirect, HSTS. |
| `server.settings.test` | pytest configuration | In-memory SQLite, locmem cache, fast password hasher, Axes disabled, eager Celery, test media storage. |

`server/settings/__init__.py` reportedly rejects the bare package as a settings module. Verify exact behavior before changing settings selection.

### 4.2 DRF, authentication, and security

The supplied snapshot reports the following configuration in `server/server/settings/base.py`:

- Installed apps include Django contrib apps, DRF, CORS headers, django-filter, django-celery-results, Axes, and local core/accounts/catalog/pricing/employees/employers apps.
- Middleware includes Django security, CORS, sessions, common, CSRF, authentication, messages, clickjacking protection, and Axes.
- DRF authentication is `SessionAuthentication` only.
- Default DRF permission is `IsAuthenticated`; public endpoints must explicitly opt into their intended permission class.
- Filtering uses DjangoFilterBackend, SearchFilter, and OrderingFilter.
- Pagination uses `TwodotsPagination`, reported as default 20 and maximum 50.
- JSON renderer; JSON, multipart, and form parsers.
- Custom exception handler: `apps.core.exceptions.custom_exception_handler`.
- Session cookie: HttpOnly, SameSite=Lax, Secure outside DEBUG.
- CSRF cookie: intentionally readable by the SPA (`HttpOnly=False`), SameSite=Lax, Secure outside DEBUG. This does not disable CSRF protection; unsafe session-authenticated requests still require a valid CSRF token.
- Celery uses JSON serialization, task-start tracking, bounded task time limits, prefetch multiplier 1, and worker child recycling.
- Redis cache uses the `twodots` key prefix and a reported 300-second default timeout.
- Default object storage uses S3-compatible storage with private objects and signed URLs; static storage is configured separately.
- Axes is reported with a five-failure limit and one-hour cooloff. Confirm the active backend/middleware order and production behavior in tests.

Do not weaken CSRF, cookie, CORS, host, or storage privacy settings to make local requests work. Fix the environment/proxy configuration instead.

### 4.3 Environment variables reported by the snapshot

**Application:** `DJANGO_SECRET_KEY`, `DEBUG`, `ALLOWED_HOSTS`, `DATABASE_URL`, `CORS_ALLOWED_ORIGINS`, `CSRF_TRUSTED_ORIGINS`, `EMAIL_URL`, `DEFAULT_FROM_EMAIL`, `SUPPORT_EMAIL`.

**Infrastructure:** `REDIS_URL`, `CELERY_BROKER_URL`, `CELERY_RESULT_BACKEND`, `MINIO_ENDPOINT`, `MINIO_ACCESS_KEY`, `MINIO_SECRET_KEY`, `MINIO_BUCKET`, `MINIO_USE_SSL`.

**Payment secrets:** `RAZORPAY_KEY_ID`, `RAZORPAY_KEY_SECRET`, `RAZORPAY_WEBHOOK_SECRET`.

**ML:** `ML_MODEL_NAME`, `ML_MODEL_CACHE_DIR`.

**Development/production toggles:** `USE_LOCAL_CACHE`, `CELERY_TASK_ALWAYS_EAGER`, `SECURE_SSL_REDIRECT`, `ALLOW_CONSOLE_EMAIL`.

This list is a reported inventory, not a guarantee that every variable is currently read or required. When modifying settings, inspect actual declarations and update `.env.example`, deployment configuration, and documentation together. Never commit real secrets.

---

## 5. Backend application inventory — reported implementation

### 5.1 `apps.core`

| File | Reported contents |
|---|---|
| `models.py` | Abstract timestamp model. |
| `permissions.py` | Role helpers such as `IsRole`, `IsSuperadmin`, `IsEmployer`, `IsEmployee`, and `HasNamedPermission`. |
| `exceptions.py` | `TwodotsError` hierarchy and custom exception handler. The reported current envelope is `{"error": {...}}`; target API error contract is documented in the architecture/business documents. |
| `money.py` | Rupee/paise conversion and INR formatting using integer paise. |
| `validators.py` | CV extension/MIME/size validation and magic-byte sniffing helper. |
| `storage.py` | S3/MinIO client and presigned upload/download helpers. |
| `audit.py` | `record_audit()` integration. Snapshot says best-effort by default and `fail_closed=True` available for transactional admin writes. |
| `pagination.py` | `TwodotsPagination`, reported default 20/max 50. |
| `views.py` | Public health view and API root. |
| `api_urls.py` | API root only; duplicate API health route reportedly removed. |
| `tasks.py` | Celery placeholders/notification task(s); cleanup and health tasks reportedly no-op placeholders. |
| `management/commands/ensure_bucket.py` | Idempotent bucket bootstrap command. |

**Audit caveat:** the snapshot references `server/apps/audit/models.py` while also saying `apps.audit` does not exist and that the AuditLog model is deferred. This cannot all be true. Treat the existence, migration state, and behavior of `AuditLog` as **unverified** until the actual repository is inspected. Do not claim audit persistence is complete based on this document alone.

### 5.2 `apps.accounts`

The supplied snapshot reports:

- Custom `User` model with email as `USERNAME_FIELD` and roles `employee`, `employer`, `subadmin`, `superadmin`.
- `create_user` defaults to employee; `create_superuser` forces staff/superuser flags and superadmin role.
- `User.save()` normalizes email and enforces staff/superuser flags for superadmin.
- `SubadminProfile` has a OneToOne user relation and creator relation, both reported PROTECT.
- Django admin registrations for user and subadmin profile.
- Idempotent `seed` command creating sample roles, catalogue entries, prices, and skills.

Seed data is development/test support, not production business data. Never assume sample credentials or sample prices are safe production defaults.

### 5.3 `apps.catalog` and `apps.pricing`

The snapshot reports:

- `Category`: name, unique slug, active flag.
- `Subcategory`: name, unique slug, active flag, nullable category FK.
- `Skill`: name, unique slug, active flag.
- `ProfilePrice`: scope type (`category`/`subcategory`), integer `price_paise`, INR currency, effective date, active flag, version, and changer metadata.
- Model validation and database constraints for price/scope/currency invariants.

The authoritative pricing precedence, effective-date behavior, immutable historical reference requirements, and cart/checkout price revalidation rules belong in `docs/BUSINESS_RULES.md` and `docs/ARCHITECTURE.md`. This inventory does not redefine them.

### 5.4 `apps.employees` and `apps.employers`

The snapshot reports:

- `EmployeeProfile` is only a Phase 1 shell with a user relation and basic headline/summary/location/experience/salary/job-status fields. The full employee schema is deferred to its planned phase.
- `EmployerProfile` contains company/contact/profile fields and a user relation.
- Model-level validation checks the linked user's role.

The employee shell must not be mistaken for the final profile schema. Category confirmation, skills, experiences, education, CV versioning, visibility, completion, upload intents, and ML metadata must be implemented only in their approved phases.

---

## 6. Actual API surface — snapshot claim

The supplied snapshot reports only these routes:

| Route | View | Reported access |
|---|---|---|
| `/admin/` | Django admin | Django admin authentication/permissions |
| `/healthz` | Health view | Public infrastructure endpoint; database probe reportedly returns 200/503 |
| `/api/v1/` | API root | Public (`AllowAny`) |

It reports no implemented app routers, ViewSets, serializers, or per-app API URL modules at the time of the snapshot. All planned auth, employee, catalogue, pricing, discovery, cart, checkout, payment, ticket, and admin endpoints must be treated as **not implemented unless current repository evidence proves otherwise**.

Do not infer an endpoint exists because it appears in an architecture document, OpenAPI draft, frontend prototype, or implementation plan.

---

## 7. Authentication and authorization — snapshot claim and required invariants

### 7.1 Reported implementation state

- DRF `SessionAuthentication` only; SimpleJWT reportedly removed.
- No application login endpoint was reported in the snapshot.
- DRF default permission is `IsAuthenticated`.
- Role helper classes exist.
- `AUTH_USER_MODEL = "accounts.User"`.
- Axes is configured for login throttling.

### 7.2 Required authorization behavior

- Deny by default.
- Check role and named permission at the API boundary and again in service-layer operations where sensitive mutations occur.
- Derive ownership from the authenticated principal. Never trust a client-supplied owner/employer/user ID.
- Scope every object lookup by the authenticated owner before using a client-provided object identifier.
- Enforce employer ownership on carts, orders, payments, entitlements, candidate access, and download history.
- Enforce employee ownership on profile, CV, and profile-edit operations.
- A hidden UI control is not an authorization control.
- Superadmin capabilities and subadmin permission assignments must follow the exact allowlist in the authoritative architecture document.

**Important consistency correction:** the supplied snapshot alternates between saying the permission catalogue is absent and saying it is already declared in `Meta.permissions`. The actual state is unknown from the supplied text. Verify model declarations, migrations, group assignment code, and tests before marking the catalogue implemented. A permission helper class existing does not prove that the permission codenames exist or are enforced.

---

## 8. Database and model state — snapshot claim

The supplied snapshot reports these implemented models and relations:

| Model | Reported key relations / constraints |
|---|---|
| `accounts.User` | Unique email; indexes on email and role/active state. |
| `accounts.SubadminProfile` | OneToOne to User with PROTECT; creator relation with PROTECT. |
| `catalog.Category` | Unique slug. |
| `catalog.Subcategory` | Nullable Category FK; unique slug; custom deletion behavior described below. |
| `catalog.Skill` | Unique slug. |
| `employees.EmployeeProfile` | OneToOne to User with PROTECT; positive-or-null expected salary check. |
| `employers.EmployerProfile` | OneToOne to User with PROTECT. |
| `pricing.ProfilePrice` | Category/Subcategory references with PROTECT; changer SET_NULL; scope, positive price, INR currency, and reference consistency constraints. |

### 8.1 Reported database constraints

- Price scope type is restricted to `category` or `subcategory`.
- Price must be greater than zero.
- Currency must be `INR`.
- Scope/reference consistency requires exactly the reference appropriate to the selected scope.
- Expected salary is null or greater than zero.

### 8.2 Reported deletion behavior

- Deleting a Category reportedly deactivates its referencing Subcategory rows and sets their category FK to NULL rather than cascading their deletion.
- Category/Subcategory rows referenced by ProfilePrice are protected from deletion.
- User rows referenced by employee/employer/subadmin profiles are protected.
- `ProfilePrice.changed_by` is nullable and SET_NULL.

These are important historical-data safeguards, but verify the actual `on_delete` implementations and migration behavior. Django's `on_delete` behavior and any custom collector/soft-deactivation logic must be tested at the database/application level; do not infer it from a model comment.

### 8.3 Migration discipline

- Make model changes through reviewed migrations.
- Run `makemigrations --check --dry-run` after model changes.
- Do not generate or apply migrations from agents/tasks that are not explicitly authorized to do so by `AGENTS.md` and the implementation task contract.
- Never rewrite migration history in a shared environment to hide drift.
- Add database constraints for invariants that must survive bypassing model validation.

---

## 9. Phase 0 remediation register — historical report

The supplied snapshot reports the following outcomes from remediation performed around 2026-12-15 to 2026-12-17. These are historical claims, not fresh verification.

| Area | Reported status | Required current treatment |
|---|---|---|
| Catalogue and pricing FK deletion drift | Resolved | Re-verify model code and migrations before relying on it. |
| EmployeeProfile full schema | Deferred | Keep deferred to its planned phase. |
| Future domain models (cart/order/payment/entitlement/ticket/audit/settings/CV lifecycle) | Deferred | Do not prematurely implement. |
| Error envelope and E-code mapping | Open/documented | Implement only against the approved API error contract. |
| Permission catalogue and permission groups | Open/documented or contradictory | Inspect repository; do not assume declared or enforceable. |
| Audit model and transactional audit behavior | Contradictory | Verify app/model/migration/service and fail-open/fail-closed semantics. |
| Pagination max 50 | Reported resolved | Re-verify pagination class and tests. |
| CSRF cookie readability | Resolved by design decision | Keep CSRF protection enabled; readable CSRF cookie is not equivalent to disabling security. |
| Duplicate health endpoint | Reported resolved | Verify `/healthz` is canonical and no stale duplicate route remains. |
| SimpleJWT | Reported removed | Verify dependency/settings/imports remain absent. |
| `django-health-check` | Reported removed | Verify dependency list. |
| Deprecated `default_app_config` | Reported removed | Verify app packages. |
| Database constraints | Partially resolved | Verify current migrations and identify remaining critical invariants. |
| Local `.env` synchronization | Reported resolved | Never rely on local `.env` as committed documentation; compare `.env.example` and deployment config. |
| Empty SQLite database file | Reported removed | Verify repository state if relevant. |
| MinIO/Compose cleanup | Reported resolved | Verify Compose configuration and pinned image/digest. |
| Graphify refresh | Reported refreshed 2026-12-18 | Regenerate after significant repository changes; generated output is not source of truth. |

---

## 10. Known contradictions and drift requiring explicit verification

The supplied snapshot contains several contradictions that must not be carried forward as facts.

| ID | Contradiction | Reconciled treatment |
|---|---|---|
| EC-01 | ALB/Vercel rewrite architecture conflicts with later single-EC2 Docker Compose infrastructure direction. | Single EC2 + Compose + S3 is the later supplied infrastructure direction. ALB/ECS/Vercel rewrite details are historical/unverified unless the latest approved architecture says otherwise. |
| EC-02 | `client/` is described as both an existing fuller app and being removed. | Owner reauthorized the existing React/Vite frontend on 2026-12-31, superseding the earlier removal decision. Treat current client files as active implementation. |
| EC-03 | `apps.audit` is said not to exist, but `apps.audit.models.AuditLog` is referenced. | Repository inventory is inconsistent. Verify actual directory, app config, model, migration, and imports. |
| EC-04 | AuditLog is described as implemented in one section and documentation-only/deferred in another. | Audit persistence status is unknown until verified. Keep audit design distinct from verified implementation. |
| EC-05 | Permission codenames are described as missing in one place and declared in `Meta.permissions` in another. | Verify model Meta declarations, migrations, group assignment, and authorization tests. |
| EC-06 | Employer registration is described as immediately active, but current business rules require email OTP verification. | Registration is direct (no manual payment/admin approval), but account activation requires the current email verification rule. |
| EC-07 | The 2026-12-17 snapshot is labeled verified despite later repository/product changes. | Treat it as a dated historical snapshot. Do not label this document a current verified repository snapshot. |
| EC-08 | Snapshot lists a Vercel `/healthz` rewrite to an ALB while current backend topology does not include an ALB. | Do not implement or retain that rewrite unless a newly approved topology requires it. |
| EC-09 | `client` is listed as a Compose service and CI target while also being removed. | The removal plan is superseded by the owner's 2026-12-31 reauthorization; retain and maintain the frontend service and CI targets that exist in the current repository. |
| EC-10 | E-code mapping, error envelope, permission group design, and audit behavior are described as decisions but also as implementation. | Treat documented contracts and implementation state separately; code/tests determine implementation status. |

---

## 11. Future-phase contracts and readiness notes

This section preserves useful design decisions from the supplied snapshot while making clear that documentation is not implementation.

### 11.1 Candidate preview and privacy

The supplied snapshot recommends an anonymous preview whitelist containing:

- Anonymous candidate label.
- Headline.
- Top skills, once the skills relation exists.
- Total experience, once Experience records exist.
- City.
- Employee-confirmed category, if available.
- Backend-resolved price, if a valid active price exists.

Protected until purchase:

- Candidate contact details.
- CV files, storage keys, and download URLs.
- Expected salary.
- Full employment/education history.

The backend must not return protected fields in preview/search responses and rely on the frontend to hide them. Full profile and CV endpoints must independently enforce the employer's entitlement and account state. Apply the exact field contract in `docs/BUSINESS_RULES.md` and the architecture privacy section; this summary is not permission to expose additional fields.

### 11.2 Session, CSRF, and proxy behavior

The snapshot's Vercel/ALB flow is not the current assumed infrastructure. The enduring security requirements are:

- Use Django session authentication and CSRF protection.
- For unsafe requests, require a valid CSRF token.
- Set secure cookies in production; keep the session cookie HttpOnly.
- If an SPA must read the CSRF cookie, `CSRF_COOKIE_HTTPONLY=False` is an intentional design choice, not a reason to disable CSRF.
- Configure `ALLOWED_HOSTS`, `CSRF_TRUSTED_ORIGINS`, CORS, and proxy SSL headers for the actual deployed topology, not for an obsolete ALB diagram.
- Test login, session persistence, logout, and CSRF rejection against the actual production-like origin and reverse proxy before release.

### 11.3 Permission catalogue

The supplied snapshot lists these proposed assignable capabilities:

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

The source snapshot also mentions `create_ticket` and `view_own_tickets` as ownership-scoped capabilities that are not assignable through subadmin permission groups. Preserve that distinction if it remains in the authoritative architecture.

**Count discrepancy:** the source text calls this a 23-codename catalogue but the table shown contains 19 assignable codenames, plus two ownership-scoped capabilities. Resolve the count against the authoritative architecture document; do not silently invent missing codenames.

Rules to preserve:

- Only explicitly allowlisted permissions may be assigned to subadmins.
- Superadmin behavior must be explicit and tested.
- Permission checks occur at API and service boundaries for sensitive operations.
- Object ownership is enforced independently of named permissions.
- Missing or ambiguous permission configuration denies access.

### 11.4 API error contract

The supplied snapshot describes a target top-level error shape:

```json
{
  "code": "machine_code",
  "message": "Human-readable message",
  "fields": {}
}
```

It also describes an E-code taxonomy for user-facing validation, authentication, authorization, file, and payment errors. The exact code list and field-error shape must be taken from the current authoritative `docs/ARCHITECTURE.md` and `docs/design/SAAS_UI_POLICY.md`; this document does not certify the codes as implemented.

Required behavior:

- Do not leak whether an account exists through authentication responses.
- Do not leak protected resource metadata through authorization failures.
- Do not expose stack traces, provider secrets, raw webhook payloads, or internal exception details to clients.
- Log actionable diagnostic detail server-side with appropriate redaction.
- Keep frontend-safe error codes stable and test them as API contracts.

### 11.5 Design-system ownership

The supplied snapshot says prototype CSS root tokens are authoritative for prototype values and the SaaS UI policy governs behavior/patterns. Confirm this against the latest design documents before frontend recreation. The frontend must not be started until client design approval. When approved, map tokens into a global CSS layer or the selected styling system rather than copying arbitrary per-page values.

---

## 12. Other recorded product/technical decisions

### 12.1 Email delivery

The snapshot recommends console email locally and SMTP in production. Production must fail closed when a real email backend is required; console email must never be enabled accidentally in production. The email backend configuration must support the OTP activation flow as well as later password-reset/notification flows.

### 12.2 Terms and Privacy

Terms of Service and Privacy Policy are required product/legal pages. Their final content requires owner/legal approval. Do not invent legal terms or represent placeholder copy as approved legal content.

### 12.3 Session expiry and drafts

The snapshot recommends a seven-day sliding session with a 24-hour idle timeout. Treat those values as recommendations until confirmed in `docs/OPEN_QUESTIONS.md` and implemented. Promise persistence only for drafts explicitly saved server-side; do not imply unsaved browser form state is guaranteed.

---

## 13. Phase boundaries and implementation prerequisites

The implementation plan is authoritative for task order. The following is a high-level dependency map, not permission to start all tasks.

| Phase area | Scope | Preconditions / constraints |
|---|---|---|
| Phase 0 | Repository, container, settings, baseline models, health checks, tests, documentation | Keep infrastructure reproducible; verify Compose and CI rather than assuming they work. |
| Phase 1 | Authentication, registration, OTP activation, sessions, password reset, permission catalogue/groups, authorization tests, initial audit integration as specified | Use current business rules; direct employer registration still requires email verification. Frontend remains deferred. |
| Phase 2 | Catalogue, pricing, platform settings, related APIs | Enforce price history/version/effective-date rules and safe catalogue deactivation. |
| Phase 3 | Employee profile schema, CV upload intent, extraction, employee review/confirmation | Employee-confirmed data is authoritative; private storage and CV version history are mandatory. |
| Phase 4 | Discovery, anonymous preview, cart | Enforce preview whitelist and employer-scoped ownership. |
| Phase 5 | Checkout, Razorpay order/payment/webhook lifecycle | Verify provider signatures server-side; handle idempotency with employer/order scoping; distinguish authorization from capture/confirmation. |
| Phase 6 | Purchase entitlements, protected profile/CV access, download audit | Backend entitlement checks on every protected read/download; log the exact CV version served. |
| Phase 7 | Tickets, refunds, audit completion and remaining operational workflows | Follow approved refund and retention rules; do not cascade-delete financial/audit history. |
| Phase 8 | Security hardening, CI/CD, production verification, operational readiness | Use the approved single-EC2/Compose/S3 infrastructure direction unless superseded in writing. |
| Final frontend phase | Recreate frontend using approved design and target stack | Requires client design approval; recreate CI/container/deployment wiring; add end-to-end tests. |

No phase should be considered started or completed merely because its tasks are listed here. Respect the current implementation status and explicit instruction not to build the frontend before approval.

---

## 14. Audit and operational event design

The supplied snapshot proposes an append-only audit record with fields such as:

- Actor (nullable for system/provider events).
- Action code.
- Target type and target identifier.
- Structured metadata.
- Privacy-preserving IP representation/hash where justified.
- User-agent metadata where justified.
- Creation timestamp.

Potential event categories include account registration, price changes, checkout/order creation, payment verification/confirmation/failure, entitlement creation, candidate profile access, CV downloads, refund corrections, ticket changes, permission changes, and account deactivation.

Rules:

- Never store passwords, OTPs, session identifiers, API keys, payment secrets, raw CV contents, or protected contact details in audit metadata.
- Audit records should be append-only through application interfaces.
- Decide explicitly which operations require fail-closed transactional audit writes. For high-risk administrative/security mutations, failure to persist the audit record may need to roll back the mutation.
- Avoid a generic best-effort audit helper for events where the business rule requires durable evidence.
- Verify the actual `AuditLog` model/app/migrations before describing this design as implemented.

---

## 15. Frontend status

**Current direction:** frontend implementation is deferred until client design approval. The existing `client/` tree is being retired/removed and will be recreated later.

Planned recreation stack, subject to approval and dependency pinning:

- Vite.
- React.
- TypeScript.
- React Router.
- TanStack Query.

Design prototypes under `docs/design/pages/` are specification material, not a working application and not evidence of API integration. The recreated frontend must:

- Follow approved design-system tokens and SaaS UI behavior rules.
- Use the backend as the authority for permissions, prices, entitlements, and protected fields.
- Use session + CSRF correctly if session auth remains the approved architecture.
- Avoid storing secrets or treating client-side checks as authorization.
- Re-establish the appropriate Vercel/container/deployment and CI configuration only after the hosting decision is confirmed.
- Include automated browser tests for critical registration, login, checkout, entitlement, and protected-download flows when those backend workflows exist.

Do not preserve stale `client/vercel.json`, Dockerfile, Nginx, CI, or Compose assumptions merely because they existed in the retired frontend tree.

---

## 16. Docker and infrastructure status

The supplied snapshot reports a local Compose stack with PostgreSQL 16, Redis 7, MinIO, a bucket-init job, Django API, Celery worker, Celery beat, and a frontend service. The frontend service is to be removed while the frontend is deferred.

### 16.1 Local development

- Keep the local stack reproducible through Docker Compose.
- PostgreSQL is the intended development database; avoid accidental SQLite fallback in normal Compose development.
- Redis supports Celery/cache where configured.
- MinIO provides local S3-compatible object storage; production uses AWS S3.
- Bucket initialization must be idempotent.
- API, worker, and beat must use consistent environment and application settings.
- Do not add a client service until the frontend is recreated and approved.

### 16.2 Production direction

The latest supplied infrastructure direction is one EC2 instance running Docker Compose, with S3 for production file storage. The infrastructure plan intentionally excludes RDS, ElastiCache, ECS, and ALB. Follow the latest approved infrastructure document for exact network/security-group rules, reverse proxy, TLS, backup, restore, deployment, and secret handling.

Do not copy production secrets into Compose files or the repository. Do not expose PostgreSQL, Redis, MinIO, or internal application ports publicly. Production object storage must remain private and access must be mediated by short-lived presigned URLs or backend streaming according to the approved design.

### 16.3 CI/CD

The snapshot reports backend CI plus frontend and client-image jobs, and a deploy workflow targeting EC2 via SSH/Compose. Since the frontend is being retired, frontend lint/build and client-image jobs should be removed or disabled until recreation. Backend lint, Django checks, migration checks, tests, and backend image build remain relevant.

The ECR/ECS deployment description in the historical architecture material is not the current deployment direction unless explicitly re-approved. Keep CI and deployment documentation aligned with the actual EC2/Compose workflow.

---

## 17. Historical verification results — not a current pass claim

The supplied snapshot reports that on or around 2026-12-17:

- pytest: 42 passed.
- Django system check: no issues.
- `makemigrations --check --dry-run`: no changes detected.
- Ruff: all checks passed.
- Phase 0 remediation tests covered catalogue deactivation, protected foreign keys, database constraints, pagination limits, and removal of the duplicate health route.
- Graphify was refreshed on 2026-12-18 with 87 files, 635 nodes, 949 edges, and 63 communities; some labels were placeholders because no LLM backend was configured.

These results are historical. They do not establish that the current branch still passes. Re-run checks after code changes and record the commit, environment, commands, and results in the relevant progress log.

### 17.1 Verification not established by the supplied snapshot

- Docker Compose startup and service health.
- Production deployment behavior.
- Reverse-proxy/TLS/session/CSRF behavior in a deployed environment.
- AWS S3 IAM and private-object behavior.
- Current frontend build/deployment (frontend is deferred).
- ML dependencies, model availability, extraction accuracy, and operational resource requirements.
- End-to-end payment/webhook lifecycle.

---

## 18. Issue register

| ID | Severity | Area | Current treatment |
|---|---|---|---|
| EC-I01 | High | Product API surface | Snapshot reports only admin, health, and API-root routes. Verify current branch; implement planned endpoints phase by phase. |
| EC-I02 | High | Employee schema | Full employee profile/CV schema is deferred to its approved phase. |
| EC-I03 | High | Discovery/payment/entitlement/ticket domain | Future models and APIs are not proven implemented. Inspect current apps and migrations. |
| EC-I04 | High | Error contract | Implemented envelope and target E-code contract reportedly differ. Resolve against authoritative architecture and test. |
| EC-I05 | High | Permissions | Source snapshot is contradictory about `Meta.permissions`. Verify declarations, migrations, groups, and enforcement. |
| EC-I06 | High | Audit subsystem | Source snapshot is contradictory about `apps.audit` and `AuditLog`. Verify actual app/model/migration and transaction semantics. |
| EC-I07 | High | Employer activation | Direct registration must still honor email OTP activation. Ensure docs, code, tests, and UI requirements agree. |
| EC-I08 | High | Payment safety | Ensure employer-scoped idempotency, server-side signature/webhook verification, correct payment-state transitions, and no entitlement on unconfirmed payment. |
| EC-I09 | High | Infrastructure topology | Remove stale ALB/ECS assumptions; align with approved single-EC2 Docker Compose + S3 deployment plan. |
| EC-I10 | Medium | Frontend retirement | Remove/deactivate stale client service, CI jobs, Docker/Nginx/Vercel files; recreate only after client design approval. |
| EC-I11 | Medium | Database constraints | Verify current migrations and add DB-level constraints for critical invariants in the relevant phase. |
| EC-I12 | Medium | Session/CSRF | Verify secure cookie and CSRF behavior through the actual production proxy/origin. |
| EC-I13 | Medium | Storage | Verify private bucket policy, IAM least privilege, upload constraints, presigned URL expiry, and download authorization. |
| EC-I14 | Medium | CI/CD | Keep backend CI active; align deploy workflow with EC2/Compose; defer frontend jobs until recreation. |
| EC-I15 | Low | Graphify | Generated graph is a navigation aid only; refresh when architecture changes. |
| EC-I16 | Medium | Documentation freshness | Update this context after verified implementation changes; include date/commit/evidence and distinguish verified facts from target design. |

---

## 19. Recommended engineering workflow

1. Read `AGENTS.md` and the relevant authoritative product/architecture/business documents before touching code.
2. Confirm the active phase and task contract. Do not implement future-phase work as opportunistic cleanup.
3. Inspect the current repository before relying on this historical snapshot. Resolve the contradictions in §10 first when they affect the task.
4. Define ownership boundaries for parallel agents. Avoid concurrent edits to the same files, migrations, settings, or shared interfaces unless the orchestrator explicitly coordinates them.
5. Implement the smallest coherent change. Preserve security, data integrity, idempotency, and backward compatibility where applicable.
6. Add/update tests at the correct layer: model/database constraints, service invariants, API authorization, ownership/IDOR, integration, and end-to-end behavior as appropriate.
7. Run relevant checks and report exact commands/results. Never claim tests passed if they were not executed.
8. Update the authoritative document first, then update this context snapshot to reflect verified implementation. Do not let this summary become a second source of truth.
9. Record unresolved decisions in `docs/OPEN_QUESTIONS.md`; do not silently choose product behavior in code.
10. Do not start frontend implementation until client design approval is explicit.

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

