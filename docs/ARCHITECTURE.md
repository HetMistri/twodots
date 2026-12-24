# Twodots — Technical Architecture

**Document:** `docs/ARCHITECTURE.md`
**Project:** Twodots Recruitment & Talent Discovery Platform
**Status:** Approved baseline with 2026-12-14 pay-as-you-go/Razorpay amendment
**Companion documents:** `docs/PROJECT.md`, `docs/BUSINESS_RULES.md`, `docs/IMPLEMENTATION_PLAN.md`, `docs/OPEN_QUESTIONS.md`

---

## 0. How to read this document

This document describes the technical design for Twodots.

- Sections marked **Decision** are architecture decisions. A decision carries a status:
  - **Proposed** — recommended, awaiting explicit approval.
  - **Approved** — accepted by the project owner; implementation must follow it.
  - **Superseded** — replaced by a later decision.
- Baseline decisions D1–D20 were approved on 2026-12-14. Parts of D4–D7 that described tokens, manual approval, packages, or QR payments are superseded by D21–D27.
- The product model is pay-as-you-go: direct employer accounts, category/subcategory-based profile prices, cart checkout, Razorpay payments, and backend-enforced purchase entitlements.
- No decision in this document overrides `docs/PROJECT.md` or `docs/BUSINESS_RULES.md`. If they conflict, the conflict must be raised, not silently resolved in code.
- Unresolved product and technical questions are tracked in `docs/OPEN_QUESTIONS.md`.
- Implementation phases are defined in `docs/IMPLEMENTATION_PLAN.md`.

The stack description reflects the repository as of 2026-12-14 (Django 6.1.4, Python 3.12, React 19.3, Vite 8.4, TypeScript 7.0). Library versions not yet installed must be verified for compatibility and pinned.

---

## 1. Architectural goals and constraints

### 1.1 Goals

1. Enforce financial and privacy invariants in the backend, not the UI.
2. Keep commercial configuration data-driven so administrators can manage categories and profile prices without code changes.
3. Preserve historical pricing, orders, payments, purchases, and audit records when configuration changes.
4. Keep the system understandable for a small team: one deployable web application, one database, no unnecessary services.
5. Make the critical flows auditable and testable: checkout, Razorpay verification, webhook processing, entitlement creation, protected profile access, CV download, permission changes.
6. Prevent duplicate payment fulfillment and protect candidate data after purchase.

### 1.2 Constraints

- Responsive web application for desktop and mobile browsers.
- Employer accounts are created directly; no pending approval lifecycle exists.
- All payments use Razorpay. Checkout responses and webhooks are verified on the backend.
- Candidate profile prices come from approved category/subcategory configuration; the client never computes final prices.
- CVs and candidate contact information are protected until a valid purchase entitlement exists.
- Subadmin access is permission-group based; Superadmin is not.
- CV files are PDF/DOCX. Upload limits are administrative settings.
- CV extraction and categorisation use an approved ML model. Deterministic parsers may be used as supporting or fallback tooling; model outputs remain drafts until the employee confirms them.
- The original SRS is reference material and is not modified by implementation decisions.

### 1.3 Explicit non-goals

Job listings, applications, ATS pipelines, interview scheduling, AI-based candidate ranking or scoring, general-purpose career advice, autonomous profile finalisation without employee confirmation, manual QR payments, payment screenshots, administrator payment approval, and token accounting are out of scope. The approved ML-assisted extraction/categorisation workflow is in scope; capability beyond that workflow is not.

---

## 2. Decision register

| ID | Decision | Choice | Status |
|---|---|---|---|
| D1 | Application shape | Django REST API + React SPA, one public origin | Approved |
| D2 | Authentication | Django sessions + CSRF, same-origin cookies | Approved |
| D3 | Authorization model | Role on custom `User` + Django permission groups; deny by default | Approved |
| D4 | Financial data model | Token wallet + token ledger | **Superseded by D21/D22/D23** |
| D5 | Approval atomicity | Atomic admin approval with credit idempotency | **Superseded by D22** |
| D6 | Historical purchase integrity | Immutable snapshot at request submission | **Superseded by D23** (snapshot now at cart/order) |
| D7 | Money representation | Integer paise only; no floats. Tokens removed | Approved as amended |
| D8 | Database | PostgreSQL 16+ (AWS RDS in production) | Approved |
| D9 | File handling | Private S3 storage; presigned upload/download; no public media URLs | Approved |
| D10 | Configuration storage | Typed singleton `PlatformSetting` + append-only `SettingRevision` | Approved as amended |
| D11 | Candidate privacy | Serializer-level field whitelisting; purchase entitlement checked per request | Approved as amended |
| D12 | CV extraction | Basic parser draft-only output | **Superseded by D28** |
| D13 | Background processing | Celery worker + Redis broker for upload validation, ML extraction/categorisation orchestration, notifications, cleanup | Approved |
| D14 | Deployment | Vercel SPA + AWS ECS Fargate API/worker + ALB + RDS + S3 + ElastiCache + CloudWatch | Approved |
| D15 | Containerisation | Dockerfiles for `client/` and `server/`; Compose for local development | Approved |
| D16 | Frontend hosting and routing | Vercel hosts SPA; `/api/*` rewrites to ALB | Approved |
| D17 | File transfer | Browser ↔ S3 presigned URLs; no large files through Vercel | Approved |
| D18 | Secrets management | AWS Secrets Manager for backend; Vercel env vars for public frontend config only | Approved |
| D19 | CI/CD | Vercel for client; GitHub Actions → ECR → ECS for server | Approved |
| D20 | Operational baseline | CloudWatch, RDS backups, S3 versioning/lifecycle; no Kubernetes/API Gateway until justified | Approved |
| D21 | Commercial model | Direct employer accounts; candidate profile prices by category/subcategory; cart checkout paid through Razorpay | Approved |
| D22 | Payment integrity | Server-created Razorpay orders; Checkout signature verification; raw-body webhook verification; idempotent fulfillment | Approved |
| D23 | Price and order history | Backend price resolution; cart price capture; immutable order-item snapshots | Approved |
| D24 | Employer onboarding | Employer registration creates an active account immediately; no payment or admin approval step | Approved |
| D25 | Purchased access | Entitlement created only after verified successful payment; backend check on every protected request | Approved |
| D26 | Refunds and corrections | Manual, permission-gated, audited ticket-linked workflow; no automatic money movement | Approved as direction; details pending |
| D27 | Razorpay secrets | `key_secret`/webhook secret server-only; only public key exposed to browser | Approved |
| D28 | CV extraction and categorisation | Approved ML pipeline scans the resume, extracts supported fields, and suggests a category/subcategory from the active administrator-configured list. Output is draft-only; the employee reviews, corrects, and confirms. Selected baseline: deterministic PDF/DOCX parsing plus self-hosted `sentence-transformers/all-MiniLM-L6-v2` constrained matching (OQ-025); confidence/override UX remains open (OQ-028) | Approved workflow; confidence/override gated |
| D29 | Employee override | Employee may correct extracted details and change the suggested category within the active administrator-configured category list before final confirmation; no administrator re-approval is required; final and changed values are audited | Approved |
| D30 | Confirmed category for pricing | Only the employee-confirmed active category/subcategory resolves the profile price; unconfirmed ML suggestions are never priced | Approved |

---

## 3. System context

```
                       Users / Browser
                   https://twodots.com
               Single public origin · React SPA
                             │
                             │ HTTPS
                 ┌───────────▼────────────┐
                 │         Vercel          │
                 │ React · CDN · SPA       │
                 │ /api/* rewrite          │
                 └───────┬────────┬────────┘
                         │        │
       normal routes     │        │ /api/*
       serve React       │        ▼
                         │  ┌────────────────────┐
                         │  │ AWS ALB (HTTPS)    │
                         │  └────────┬───────────┘
                         │           ▼
                         │  ┌────────────────────┐
                         │  │ ECS Fargate        │
                         │  │ Django/DRF +       │
                         │  │ Celery worker      │
                         │  └───┬────────┬───────┘
                         │      │        │
                         │ ┌────▼───┐ ┌──▼──────────┐
                         │ │ RDS    │ │ ElastiCache │
                         │ │ PG     │ │ Redis       │
                         │ └────────┘ └─────────────┘
                         │      │
                         │ ┌────▼──────────────────┐
                         └─│ S3 private            │
                           │ CVs, ticket files ·   │
                           │ presigned only        │
                           └───────────────────────┘

 Browser ──Razorpay Checkout──▶ Razorpay
 Razorpay ──signed webhook────▶ /api/v1/payments/razorpay/webhook
 Backend  ──Orders API────────▶ Razorpay
```

- The browser sees only `twodots.com`. Vercel forwards `/api/*` to the ALB so session cookies and CSRF remain first-party.
- Razorpay Checkout is a third-party browser interaction. Only small JSON payloads pass through Vercel.
- Razorpay sends signed webhooks directly to the backend endpoint. The endpoint verifies the raw request body.
- Large files never pass through Vercel: uploads/downloads use short-lived S3 presigned URLs.
- Celery workers handle upload validation, CV parsing, notifications, and cleanup.
- `api-origin.twodots.com` is an infrastructure hostname, not used by the SPA.
- Redis is required for Celery and may be used for caching. No Kubernetes, API Gateway, or additional infrastructure until justified.

### 3.1 Domain and routing

| Domain / path | Destination |
|---|---|
| `twodots.com` | Vercel SPA |
| `www.twodots.com` | Redirect to `twodots.com` |
| `/login`, `/register/*`, `/dashboard`, `/employer/*`, `/admin/*` | Vercel SPA routes |
| `/api/*` | Vercel external rewrite to AWS ALB |
| `/api/v1/*` | Django REST API |
| `/api/v1/payments/razorpay/webhook` | CSRF-exempt, signature-verified Razorpay webhook |

### 3.2 Proxy constraints and file strategy

| Traffic | Path | Rationale |
|---|---|---|
| Auth, CRUD, search, cart, checkout JSON | Vercel rewrite → ALB | Small, short-lived requests |
| Razorpay Checkout | Browser → Razorpay | Provider-hosted payment UI |
| Razorpay webhook | Razorpay → API | Small signed JSON payload |
| CV upload/download | Browser ↔ S3 presigned URL | Avoids proxy size/time limits |
| Long-running parsing | Celery workers | Never blocks an HTTP request |

---

## 4. Technology stack

| Layer | Choice | Notes |
|---|---|---|
| Language (server) | Python 3.12 | Matches current `.venv` |
| Web framework | Django 6.1.x | Existing scaffold |
| API | Django REST Framework | Version verified against Django 6.1 at install |
| Database | PostgreSQL 16+ | RDS in production |
| DB driver | psycopg 3 | |
| Settings | `django-environ` | `.env` locally; Secrets Manager → env in production |
| Task queue | Celery | Worker container in ECS |
| Broker/cache | Redis (ElastiCache in production) | Required for Celery |
| Payments | Razorpay Orders API + Checkout + webhooks | Official Python SDK; version pinned at install |
| File validation | `python-magic`, Pillow | Content sniffing |
| CV extraction and categorisation | `pdfplumber`/`python-docx` parsing + self-hosted `sentence-transformers/all-MiniLM-L6-v2` constrained matching | Selected in OQ-025; no external paid API; output is draft-only; employee reviews, corrects, and confirms; orchestrated in Celery |
| Object storage | AWS S3 (MinIO locally) | Private buckets, presigned URLs, encryption |
| AWS SDK | boto3 | Server-side only |
| Password hashing | Django default | No custom password storage |
| UI | React 19.3 + TypeScript 7.0 + Vite 8.4 | Existing scaffold — **only `react`/`react-dom` are installed today**; `client/src/` is still the Vite starter |
| Routing/state | React Router + TanStack Query | **Planned, not yet installed** |
| Forms | react-hook-form + Zod | **Planned, not yet installed.** Client UX only; backend authoritative |
| Styling | Tailwind CSS + component layer | **Planned, not yet installed.** The design prototype (`docs/design/pages/wireframe.css`) uses plain-CSS token/component classes on the `DESIGN_SYSTEM.md` palette; the port must decide explicitly whether to adopt those classes or map tokens into Tailwind (see `docs/design/design-suggestion.md`) |
| Design prototype | Hi-fi HTML/CSS/JS wireframes in `docs/design/pages/` (46 pages + hub) + `DESIGN_SYSTEM.md` + `SAAS_UI_POLICY.md` | **Prototype/specification only — not imported by the client.** See `docs/design/WIREFRAME_GUIDE.md` |
| Lint/format | oxlint, ruff, black | oxlint configured for client; ruff/black for server |
| Testing | pytest + pytest-django + factory_boy; Playwright E2E | Playwright **planned, not yet installed** (Phase 8) |
| App server | gunicorn | Runs in ECS behind ALB |
| Containers | Docker + Compose | Local parity and ECS images |
| Hosting | Vercel (SPA) + AWS ECS/ALB/RDS/S3/ElastiCache/CloudWatch | Approved topology |

Dependency policy: pin versions, review licenses, avoid duplicate libraries, and add no infrastructure without a concrete requirement.

---

## 5. Repository layout

```
twodots/
├── AGENTS.md
├── docs/
├── client/
│   ├── Dockerfile                 # local/dev only
│   ├── .dockerignore
│   ├── nginx.conf                 # SPA + /api proxy + /static (Django admin)
│   ├── vercel.json
│   └── src/
│       ├── app/                   # providers, router, layouts
│       ├── api/                   # typed client, endpoint modules
│       ├── features/              # auth, employee, employer, catalog, cart, checkout, admin, discovery
│       ├── components/
│       ├── lib/
│       └── routes/
├── server/
│   ├── Dockerfile
│   ├── .dockerignore
│   ├── requirements.txt
│   ├── requirements-dev.txt
│   ├── requirements-ml.txt
│   ├── manage.py
│   ├── ruff.toml
│   ├── pytest.ini
│   ├── server/                 # Django project package ("server" importable)
│   │   ├── asgi.py
│   │   ├── celery.py
│   │   ├── urls.py
│   │   ├── wsgi.py
│   │   └── settings/          # base/dev/prod/test
│   └── apps/
│       ├── core/                  # base models, validators, storage, settings, audit helper
│       ├── accounts/              # User, auth, groups, subadmins
│       ├── employees/             # profiles, CVs, extraction
│       ├── employers/             # direct employer profiles
│       ├── catalog/               # categories, subcategories, skills
│       ├── pricing/               # category/subcategory profile prices
│       ├── discovery/             # search, previews, cart, purchase entitlements
│       ├── payments/              # orders, Razorpay payments, webhooks, refunds
│       ├── tickets/               # support/refund ticket workflow
│       └── audit/                 # AuditLog, read APIs
├── docker-compose.yml
└── .env.example
```

Rules:

- Multi-step business operations live in `services.py`; views and tasks call them.
- Cross-app writes go through the owning app's service functions.
- Shared primitives (time stamps, paise helpers, audit, storage validation) live in `core`.
- `client/Dockerfile` is for local parity; Vercel builds production frontend from source.
- `server/Dockerfile` is the single production image for web and workers. Both Dockerfiles and Compose services select `server.settings.prod`; `manage.py` and tests use `dev`/`test`. Bare `server.settings` raises `ImproperlyConfigured` instead of silently falling back to development settings.
- Celery beat runs a static schedule defined in `server/celery.py`; no database-backed scheduler dependency is installed.
- Implementation status (2026-12-17): the tree above is the target layout. Implemented so far: `core`, `accounts`, `catalog`, `pricing` (Phase 0), plus `employees`/`employers` profile shells only (no endpoints yet). Phase 0 remediation (2026-12-17) also added: `apps/core/pagination.py` (pagination default 20/max 50), removal of SimpleJWT (session auth only), removal of the duplicate `/api/v1/healthz` endpoint (only `/healthz` is canonical), `MEDIA_URL`/`MEDIA_ROOT` removal, DB-level `CheckConstraint`s on `ProfilePrice` and `EmployeeProfile.expected_salary_paise`, and the FK `on_delete` corrections described in §6.4. `discovery/` and `payments/` exist only as empty directories (no package, not in `INSTALLED_APPS`, no models/views/urls); `tickets`/`audit`/`ml` do not exist yet. No app has `services.py`, serializers, or views yet. On the client, only the Vite starter exists; the complete UX is currently specified by the prototype in `docs/design/pages/` (see `WIREFRAME_GUIDE.md`), which is not wired to any API or React code.
- Each build context has a `.dockerignore` so local venvs, `.env` files, databases, and `node_modules` never enter images.

---

## 6. Data model

All models use `BigAutoField` primary keys, timezone-aware timestamps, and explicit `on_delete` behavior. Financial, audit, and purchase history rows are never hard-deleted.

### 6.1 Accounts

**`accounts.User`** — custom user model created before the first migration.

| Field | Type | Rules |
|---|---|---|
| `email` | EmailField | unique, `USERNAME_FIELD`, lower-cased on save |
| `password` | CharField | Django hashing only |
| `full_name` | CharField(150) | |
| `phone` | CharField(20) | validated, not unique |
| `role` | CharField choices | `employee`, `employer`, `subadmin`, `superadmin` |
| `is_active` | Boolean | account ban switch; not an employer approval state |
| `is_staff`, `is_superuser` | Boolean | Django admin access; Superadmin also has `role=superadmin` |
| `date_joined`, `last_login` | | |

Invariants:

- `role=superadmin` bypasses permission-group checks.
- Employer accounts have no approval state. `is_active` is the only account-status gate.
- Email is the login identifier; no username column.
- Only central permission-catalogue codenames may be assigned to groups through the application.

**`accounts.SubadminProfile`** — optional metadata (`created_by`, notes); `user` is `OneToOne(User)` with `on_delete=PROTECT`.

**`accounts.EmailOTP`** — single-use, time-limited email verification token.

| Field | Type | Rules |
|---|---|---|
| `email` | EmailField | indexed; lookup key |
| `purpose` | CharField choices | `registration`, `password_reset` |
| `otp_hash` | CharField | SHA-256 of the 6-digit code; plaintext OTP never stored |
| `attempts` | PositiveSmallInteger | incremented on each verification attempt |
| `max_attempts` | PositiveSmallInteger | 5 |
| `expires_at` | DateTime | 10-minute TTL from creation |
| `used_at` | DateTime, null | single-use marker; set on successful verification |
| `created_at` | | |

Rules:

- A 6-digit numeric code is generated server-side; only its SHA-256 hash is stored.
- `create_email_otp()` invalidates all prior unused OTPs for the same `email`+`purpose` (single active unused OTP per email+purpose, guaranteed via `select_for_update()` inside `transaction.atomic()`).
- `verify_email_otp()` is enumeration-safe: every failure returns the same generic error; attempts are incremented; after `max_attempts` the OTP is rejected.
- OTP is single-use: once used, it cannot verify again.
- Password reset confirm wraps OTP verification + password change in `transaction.atomic()` with `select_for_update()` on the user row, so the single-use marking rolls back if the password write fails.
- Audit records `email_otp.failed` (email + purpose only, never the raw OTP) on missing/wrong/expired/used OTP.
- Delivery failures are logged (email + purpose only, never the OTP).
- Purposes: `registration` (activates `is_active=False` account on success) and `password_reset` (precedes password change).

### 6.2 Employees

**`employees.EmployeeProfile`**

| Field | Type | Rules |
|---|---|---|
| `user` | OneToOne(User) | role must be `employee` |
| `headline`, `summary` | | |
| `city`, `country`, `experience_months` | | search fields |
| `expected_salary_paise` | PositiveBigInteger, null | integer currency |
| `category` | FK(Subcategory, null) | employee-confirmed active classification result; null until confirmed |
| `category_source` | CharField | `ml_suggested`, `employee_override`, `admin_override`, or `unclassified` |
| `category_confidence` | Decimal/JSON, null | ML confidence metadata; never used alone to price a profile |
| `ml_model_version` | CharField, null | model/version used for the suggestion |
| `category_assigned_at` | DateTime, null | final confirmation timestamp |
| `skills` | M2M(Skill) | discovery filter and ML/classification context; not the sole authority |
| `job_status` | CharField | `looking`, `open_to_better`, `not_looking` |
| `visibility` | CharField | per OBR-018 |
| `completion_percent` | PositiveSmallInteger | computed |
| `created_at`, `updated_at` | | |

`is_discoverable` is a query predicate: active employee account plus eligible visibility/job state. It is never accepted from the client.

The approved workflow is ML scanning/extraction/categorisation into active administrator-configured categories, followed by employee review, correction, and final confirmation (D28–D30). The selected model/pipeline is recorded in OQ-025; confidence rules and exact override behavior remain gated by OQ-028 and must not be invented. Unconfirmed suggestions are never used for pricing or discovery eligibility.

**`employees.Experience`**, **`employees.Education`** — structured profile rows.

**`employees.EmployeeCV`**

| Field | Type | Rules |
|---|---|---|
| `employee` | FK(EmployeeProfile) | |
| `upload_intent` | OneToOne(UploadIntent) | validated direct-to-S3 upload |
| `storage_key` | CharField unique | private S3 key |
| `original_filename` | CharField | sanitized display value |
| `mime_type`, `size_bytes`, `sha256` | | validation metadata |
| `version` | PositiveInteger | monotonically increasing per employee |
| `is_current` | Boolean | exactly one current CV per employee |
| `extraction_status` | CharField | `queued`, `processing`, `extracted`, `failed`, `confirmed` |
| `extracted_data` | JSONField | draft extraction, never auto-applied |
| `suggested_category` | FK(Subcategory, null) | ML suggestion awaiting employee confirmation |
| `ml_model_version`, `ml_confidence` | | explanation metadata; no full CV contents in logs |
| `uploaded_at` | | |

Latest current CV is always served after a successful purchase (OBR-009); download records the exact version.

### 6.3 Employers

**`employers.EmployerProfile`** — created at registration.

Fields: `user` OneToOne, `company_name`, `contact_person`, `email`, `phone`, `address`, `website`, `industry`, `description`, `created_at`, `updated_at`.

No employer request, approval state, payment document, or reviewer field exists.

### 6.4 Catalogue and pricing

**`catalog.Category`**, **`catalog.Subcategory`**, **`catalog.Skill`** — `name`, `slug` unique, `is_active`, ordering. `Subcategory.category` FK. Referenced rows are deactivated, not deleted.

**`pricing.ProfilePrice`**

| Field | Type | Rules |
|---|---|---|
| `scope_type` | CharField | `category` or `subcategory` |
| `category` | FK(Category, null) | required when scope is category |
| `subcategory` | FK(Subcategory, null) | required when scope is subcategory |
| `price_paise` | PositiveBigInteger | integer paise |
| `currency` | CharField | fixed `INR` |
| `effective_from` | DateTime | |
| `is_active` | Boolean | only active prices resolve for new carts |
| `version` | PositiveInteger | increments per scope |
| `changed_by` | FK(User, null) | |
| `created_at` | | |

Invariants:

- Only Superadmin or permitted Subadmins (`manage_profile_prices`) can write prices.
- Price rows are immutable once published; corrections are new versions.
- Precedence: subcategory prices override active category fallback prices (OBR-022). No profile-specific manual override exists.
- Profiles with no resolvable active price cannot be added to a cart.
- **Phase 0 remediation (2026-12-17) — resolved:** the scaffold drift is corrected.
  - `Subcategory.category` is now nullable; deleting a `Category` deactivates
    (not deletes) the `Subcategory` rows that referenced it
    (`is_active=False`) and severs their `category` FK (set to `NULL`).
  - `ProfilePrice.category` and `ProfilePrice.subcategory` use
    `on_delete=PROTECT`.
  - `SubadminProfile.user`, `EmployeeProfile.user`, and
    `EmployerProfile.user` use `on_delete=PROTECT`.
  - DB-level `CheckConstraint`s enforce `ProfilePrice` scope/price/currency
    invariants and the `EmployeeProfile.expected_salary_paise`
    (null or > 0) invariant.
  Full details: `docs/ENGINEERING_CONTEXT.md` §8.

### 6.5 Cart

**`discovery.Cart`** — `employer` OneToOne(User), `updated_at`.

**`discovery.CartItem`**

| Field | Type | Rules |
|---|---|---|
| `cart` | FK(Cart, PROTECT) | |
| `employee` | FK(EmployeeProfile, PROTECT) | unique per cart |
| `profile_price` | FK(ProfilePrice, PROTECT) | version used at add time |
| `unit_price_paise` | PositiveBigInteger | snapshot |
| `currency` | CharField | `INR` |
| `added_at` | | |

Cart items are recalculated at checkout. A changed price requires explicit confirmation before order creation.

### 6.6 Orders and payments

**`payments.Order`**

| Field | Type | Rules |
|---|---|---|
| `employer` | FK(User, PROTECT) | |
| `number` | CharField unique | human-readable order number |
| `status` | CharField | `pending_payment`, `paid`, `failed`, `cancelled`, `refunded` |
| `total_paise` | PositiveBigInteger | immutable total |
| `currency` | CharField | `INR` |
| `idempotency_key` | CharField unique | client/backend checkout key |
| `razorpay_order_id` | CharField unique, null | set after provider order creation |
| `created_at`, `updated_at` | | |

**`payments.OrderItem`** — `order` FK(PROTECT), `employee` FK(PROTECT), `profile_price` FK(PROTECT, null), `category`/`subcategory` labels, `price_version`, `unit_price_paise`, `currency`. Immutable after creation.

**`payments.Payment`**

| Field | Type | Rules |
|---|---|---|
| `order` | OneToOne(Order, PROTECT) | |
| `razorpay_order_id` | CharField unique | |
| `razorpay_payment_id` | CharField unique, null | |
| `razorpay_signature` | CharField, blank | verification input, never trusted alone |
| `amount_paise`, `currency` | | must equal order |
| `status` | CharField | `created`, `confirmed`, `failed`, `refunded` |
| `verified_at` | DateTime, null | |
| `created_at`, `updated_at` | | |

**`payments.WebhookEvent`** — `event_id` unique, `event_type`, `payload_hash`, `signature_verified_at`, `processing_status`, `error_code`, timestamps. Raw payload is not retained unless required for a documented reconciliation need.

**`payments.RefundRecord`** — `payment` FK(PROTECT), `order` FK(PROTECT), `ticket` FK(null), `razorpay_refund_id` unique, `amount_paise`, `status`, `reason`, `initiated_by`, timestamps. Created only by an approved manual workflow.

### 6.7 Purchase entitlements

**`discovery.PurchaseEntitlement`**

| Field | Type | Rules |
|---|---|---|
| `employer` | FK(User, PROTECT) | |
| `employee` | FK(EmployeeProfile, PROTECT) | |
| `order_item` | OneToOne(OrderItem, PROTECT) | one entitlement per paid item |
| `payment` | FK(Payment, PROTECT) | |
| `price_paise` | PositiveBigInteger | historical snapshot |
| `status` | CharField | `active`, `refunded` |
| `created_at` | | |

- A unique constraint on `(employer, employee)` enforces one lifetime purchase/access per employer–candidate pair (OBR-021).
- A unique constraint on `order_item` prevents duplicate fulfillment.
- Access checks are performed server-side on every protected request.

### 6.8 Platform configuration

**`core.PlatformSetting`** — typed singleton: `cv_max_size_bytes`, `ticket_attachment_max_size_bytes`, `allowed_cv_types`, `support_email`, and other approved non-secret settings.

No QR image, payment instructions, price constant, or Razorpay secret is stored here.

**`core.SettingRevision`** — append-only snapshot, `changed_by`, `changed_at`, `change_reason`.

### 6.9 Tickets

**`tickets.Ticket`** — owner, category (`refund`, `cancellation`, `account_update`, `bug`, `complaint`, `support`, `other`), subject, description, status, priority, assignee, related order/payment optional, timestamps.

**`tickets.TicketMessage`** — append-only, `is_internal` staff-only.

**`tickets.TicketAttachment`** — private validated upload.

**`tickets.TicketEvent`** or audit metadata — status/assignment/priority changes with actor and timestamp.

Refund/cancellation resolution does not automatically move money or change entitlements; it links to an approved `RefundRecord`.

### 6.10 Audit

**`audit.AuditLog`** — `actor` (nullable for system/webhook), `action_code`, `target_type`, `target_id`, `metadata` JSON, `ip_hash`, `user_agent`, `created_at`.

Action codes include: `employer.registered`, `price.updated`, `cart.checkout_started`, `order.created`, `razorpay.order_created`, `payment.signature_verified`, `payment.webhook_verified`, `payment.confirmed`, `payment.failed`, `purchase.entitlement_created`, `candidate.profile_viewed`, `cv.downloaded`, `refund.recorded`, `ticket.updated`, `permission_group.updated`, `account.deactivated`.

Audit metadata never contains secrets, CV contents, or protected candidate contact details.

### 6.11 Upload intents

**`core.UploadIntent`** — `user`, `purpose` (`employee_cv`, `ticket_attachment`), server-generated `object_key`, expected MIME type, max size, status, validated key, hash/size/MIME metadata, expiry, timestamps.

Objects land in `quarantine/`; Celery validates and copies valid objects to final prefixes. Unvalidated objects expire by lifecycle rule. No payment-proof or QR upload purpose exists.

---

## 7. Authorization model

### 7.1 Roles

| Role | Authentication | Authorization |
|---|---|---|
| Employee | Own account | Own profile, CV, preferences; discovery participation |
| Employer | Own active account | Own profile, cart, orders, payments, entitlements, downloads |
| Subadmin | Own account | Union of permissions from assigned groups; deny by default |
| Superadmin | Own account | All permissions; role-based bypass |

### 7.2 Permission catalogue

Permissions are declared in model `Meta.permissions` and registered centrally in `apps/core/permissions.py`. The catalogue below (23 codenames) is declared and enforced; group/permission assignment requires the requested codenames to be a subset of the actor's effective permissions and to be members of this catalogue (BR-ADM-010).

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
| `manage_users` | Manage user accounts (ban/reactivate/update) | accounts |
| `view_users` | View user records | accounts |
| `export_user_data` | Export a user's data as CSV | accounts |
| `request_user_deletion` | Request deletion of a user account | accounts |
| `view_audit_logs` | View audit history | audit |
| `view_tickets` | View all tickets (staff) | tickets |
| `manage_tickets` | Reply/update/assign/resolve tickets | tickets |
| `assign_tickets` | Assign tickets to staff | tickets |
| `view_ticket_internal_notes` | View/add internal staff notes | tickets |

Authenticated-user ticket capabilities are ownership-scoped and are not assigned through Subadmin permission groups:

| Capability | Grants | Enforcement |
|---|---|---|
| `create_ticket` | Create a support ticket | `IsAuthenticated`; owner derived from `request.user` |
| `view_own_tickets` | List/open the caller's own tickets | Ownership filter on every query |

Rules:

- Superadmin implicitly holds every assignable codename.
- Only the assignable catalogue codenames above can be attached to Subadmin permission groups through the application.
- Every mutation is checked at both API and service boundaries.
- Object ownership is derived from `request.user`; client-supplied employer IDs are ignored.

### 7.3 Enforcement pattern

```python
# API boundary
class CreateCheckoutOrderView(APIView):
    permission_classes = [IsAuthenticated, IsEmployer]

# Service boundary (defence in depth)
def create_checkout_order(*, employer, idempotency_key):
    if employer.role != "employer" or not employer.is_active:
        raise PermissionDenied
    ...
```

Object-level checks:

- Employee rows: `obj.user_id == request.user.id`.
- Employer rows: filter by `employer=request.user`.
- Cart/order/payment/entitlement: owner must be the authenticated employer.
- Protected candidate data: active entitlement for `(employer, employee)` required.
- Subadmins have no implicit access to configuration or audit data.

### 7.4 Permission-based user management model

User management (list, detail, ban, reactivate, export, deletion request, group/permission assignment, self-profile) is governed by deny-by-default named permissions.

| Actor | Permission basis | Scope |
|---|---|---|
| Superadmin | All catalogue codenames (role-based bypass) | All users; cannot ban/reactivate/export/delete itself |
| Subadmin | Union of permissions from assigned groups | Only its granted permission set; deny by default |
| Employee / Employer | Own-account subset (`view_own_profile`, etc.) | Self only: GET/PATCH `/auth/me/profile`, own export, own deletion request |

Invariants:

- Deny by default: no role gains user-management access without an explicitly granted codename.
- Superadmin bypasses group checks but cannot ban/reactivate/export/delete itself.
- Subadmin cannot escalate its own permissions or assign permissions it does not hold.
- Object ownership is derived from `request.user`; client-supplied user IDs are ignored.
- Every mutation is checked at both API and service boundaries; audit records actor, action, and target.

---

## 8. Core service flows

### 8.1 Direct employer registration

```
POST /api/v1/auth/register/employer
  atomic:
    create User(role=employer, is_active=True, Django password hash)
    create EmployerProfile from submitted company/contact data
    audit: employer.registered
  return 201 { user_id, role }
```

The employer can authenticate immediately. No pending request, payment step, QR, proof, document review, or approval decision exists.

### 8.2 CV extraction, categorisation, and cart

```
Employee uploads CV
  → ml_extraction_service scans and extracts supported fields
  → suggests category/subcategory from active administrator-configured list
    (selected OQ-025 pipeline; confidence/override UX gated by OQ-028)
  → stores draft result on EmployeeCV; no auto-apply to the profile

Employee reviews draft
  → may correct extracted details and change category within active configured categories
  → gives final confirmation
  → confirmation writes EmployeeProfile fields, category_source, model/version,
    confidence, and audit metadata
  → pricing_service resolves active ProfilePrice only for the confirmed category
    (subcategory overrides category fallback; OBR-022)

POST /api/v1/cart/items { employee_id }
  require active employer
  require discoverable employee with confirmed active category
  require resolvable active price
  reject if employer already purchased this candidate (lifetime entitlement)
  create or return CartItem(price snapshot, price_version, unit_price_paise)
  audit optional: cart.item_added
```

No administrator approval is part of the employee confirmation step; administrators manage the category list and prices, not individual confirmations.

### 8.3 Checkout and order creation

```
POST /api/v1/checkout/orders { idempotency_key }
  require active employer
  atomic:
    lock Cart
    revalidate each CartItem
    if price changed: raise PriceChanged (409; no order)
    if already entitled: raise AlreadyPurchased (409; no charge)
    create Order(total_paise=sum(items), status=pending_payment)
    create immutable OrderItems with price snapshots
  create Razorpay order:
    amount = order.total_paise
    currency = INR
    receipt = order.number
  save razorpay_order_id
  return { order_id, razorpay_order_id, key_id, amount_paise, currency }
```

Duplicate checkout with the same idempotency key returns the existing order. Provider-call failure leaves the order in `pending_payment` and is retryable.

### 8.4 Razorpay verification and fulfillment

```
POST /api/v1/payments/razorpay/verify   (authenticated)
  verify_payment_signature(response fields, configured key_secret)
  atomic:
    lock Payment/Order
    if already confirmed: return current state
    verify amount/currency/order id match
    mark payment confirmed according to OQ-026
    create PurchaseEntitlement for each unpaid OrderItem
    mark Order paid
    audit: payment.signature_verified, payment.confirmed, purchase.entitlement_created

POST /api/v1/payments/razorpay/webhook  (CSRF-exempt)
  read raw request body
  verify_webhook_signature(body, signature, webhook_secret)
  insert WebhookEvent with unique provider event id
  dispatch idempotent event handler
```

- Client-reported success is never trusted without signature verification.
- Webhook signatures are verified against the raw body, never re-serialized JSON.
- Duplicate webhook events are acknowledged without repeating fulfillment.
- The final payment/confirmation rule is pending OQ-026; implementation must not choose capture semantics by guesswork.

### 8.5 Protected profile and CV download

```
GET /api/v1/candidates/{id}
  require active entitlement for (employer, employee)
  return full profile serializer

POST /api/v1/candidates/{id}/cv/download
  require active entitlement
  atomic:
    determine current EmployeeCV
    create CVDownload(employer, employee, cv, entitlement)
    audit: cv.downloaded
  return short-lived presigned GET URL
```

Authorization is re-checked on every request. Object keys are opaque; knowing a key is insufficient. Search and preview endpoints use separate whitelist serializers.

### 8.6 CV upload and extraction

```
POST /employee/cv/upload-intent → presigned POST
Browser → S3 direct upload
POST /employee/cv/upload-intent/{id}/complete → enqueue validation
Celery validate_upload → copy to final prefix → create EmployeeCV(version+1, is_current)
Celery ml_extract_and_categorise → draft extracted_data + suggested_category
                                   + model/version + confidence metadata
Employee reviews draft → corrects details/category if needed
POST /employee/cv/{id}/confirm → write confirmed profile fields and category, audit changes
```

ML failure, low-confidence results, or unavailable model service leave the CV stored and the employee able to fill fields and select a category manually. Model outputs are never auto-applied.

### 8.7 OTP Email Verification

Registration:

```
POST /auth/register/{employee|employer}
  atomic:
    create User(role=..., is_active=False, Django password hash)
    create profile shell
    create_email_otp(email, purpose=registration)  # invalidates prior unused
    send_otp_email()  # console backend locally; SMTP in production
  return 200 { detail: enumeration-safe generic message }
```

OTP verification:

```
POST /auth/otp/verify { email, otp, purpose }
  verify_email_otp()  # enumeration-safe 400 on all failures
  if purpose=registration: activate account (is_active=True), audit account.activated
  if purpose=password_reset: mark OTP used, proceed to password change
  return 200
```

OTP-before-password-reset:

```
POST /auth/password-reset/request { email }
  create_email_otp(email, purpose=password_reset); send OTP
  return 200 generic regardless of email existence

POST /auth/password-reset/confirm { email, otp, password, password2 }
  transaction.atomic():
    select_for_update() on user row
    verify_email_otp()  # single-use, max 5 attempts
    set_password(password)
  return 200
```

- Registration creates `is_active=False`; the account activates only on successful OTP verification via `POST /auth/otp/verify` (purpose=registration).
- Password reset request creates and sends a `password_reset` OTP; confirm verifies the OTP before resetting the password.
- `PasswordResetToken` model retained as dead/unreachable code (no behavior change).

### 8.8 Admin User Management

User management endpoints are permission-gated (deny by default).

```
GET    /api/v1/admin/users              view_users        role filter + search; enumeration-safe
GET    /api/v1/admin/users/{id}         view_users        own-detail read
PATCH  /api/v1/admin/users/{id}         manage_users      update user fields
PATCH  /api/v1/admin/users/{id}/ban     manage_users      audit user.banned; Superadmin cannot ban self
PATCH  /api/v1/admin/users/{id}/reactivate  manage_users  audit user.reactivated
GET    /api/v1/admin/users/{id}/export-csv  export_user_data  audit user.exported
POST   /api/v1/admin/users/{id}/deletion-request  request_user_deletion  status=pending; audit user.deletion_requested
POST   /api/v1/admin/subadmins/invite   manage_subadmins  6-digit OTP; console email delivery
POST   /api/v1/admin/subadmins/invite/verify  manage_subadmins  verify OTP, set password, create/activate subadmin user + SubadminProfile
DELETE /api/v1/admin/users/{id}         manage_users      settings.DEBUG-gated hard delete (dev only)
```

Self-profile (own account only, `IsAuthenticated`):

```
GET/PATCH  /auth/me/profile            own profile fields
GET        /auth/me/export-csv         own data export
POST       /auth/me/deletion-request    request own deletion (sends account_deletion OTP)
POST       /auth/otp/verify             verify OTP (purpose=account_deletion) -> schedules deletion 31 days out
GET        /auth/me/deletion-status     deletion status (none/pending/scheduled, can_cancel)
POST       /auth/me/deletion-request/cancel  cancel pending/scheduled deletion
```

- Ban/reactivate are audited (`user.banned` / `user.reactivated`).
- Superadmin cannot ban/deactivate/delete itself; superadmin cannot request self-service deletion (BR-ADM-009).
- Self-service deletion uses a 31-day grace period; account stays active during grace; hard delete by daily Celery task `apps.accounts.tasks.process_scheduled_deletions` (beat, daily) for users with `deletion_scheduled_at <= now`.
- Admin-initiated deletion requests remain pending-only (`POST /admin/users/{id}/deletion-request`).
- Dev-mode hard delete is gated by `settings.DEBUG`.

---

## 9. Data integrity and concurrency

| Risk | Control |
|---|---|
| Duplicate order creation | Unique `idempotency_key`; checkout service lock |
| Duplicate Razorpay order | Store unique `razorpay_order_id`; reuse on retry |
| Fake payment success | Checkout signature verification; server-side amount/order match |
| Webhook forgery | Raw-body HMAC verification with webhook secret |
| Replayed webhook | Unique provider `event_id`; idempotent handlers |
| Duplicate entitlement | Unique `(employer, employee, order_item)`; locked fulfillment |
| Price drift | Cart snapshot plus checkout revalidation; immutable order items |
| Amount drift | `Payment.amount_paise` must equal `Order.total_paise` |
| Partial fulfillment | DB transaction covers payment confirmation, entitlements, order state, audit |
| Protected data leak | Entitlement check on every protected request; whitelist serializers |
| Audit tampering | Append-only APIs; production DB role lacks delete privileges on audit/financial tables |
| Money rounding | Integer paise only; no floats in pricing, orders, or payments |
| Unconfirmed ML suggestion used as final data | Draft-only storage; employee confirmation required before fields/category become effective |
| Unconfirmed category priced | Pricing resolver requires confirmed active category; unconfirmed suggestions return unavailable |
| Model failure or low confidence | Manual field/category entry fallback; no auto-applied guess |

Isolation: PostgreSQL `READ COMMITTED` with explicit row locks on cart/order/payment rows is sufficient. Retryable conflicts return `409`; financial mutations are never silently retried.

---

## 10. File storage and validation

- Private S3 in production; MinIO in Compose. No public media URLs.
- MinIO ended official community container images (Docker Hub/Quay) in Oct 2025 and archived the GitHub repo in Apr 2026. Local Compose therefore uses a pinned community build (`alpine/minio:RELEASE.2025-10-15T17-29-55Z`, digest-pinned in `docker-compose.yml`) for local development with synthetic data only. This has no effect on production, which uses AWS S3 via the same env-driven settings.
- Key layout: `quarantine/{purpose}/{uuid}`; `cvs/{employee_id}/{uuid}.{ext}`; `tickets/{ticket_id}/{uuid}.{ext}`.
- Random UUID keys; original filenames are metadata only.
- Presigned POST constrains key, content type, and size.
- Celery validation checks size, magic bytes, and PDF/DOCX/image structure as applicable.
- Presigned GET URLs expire in about 60 seconds and use sanitized `Content-Disposition`.
- CVs: PDF/DOCX only; versioned; latest current version served after purchase.
- No payment proof or QR image storage exists.

---

## 11. API design

Base path `/api/v1`. JSON payloads only; file bytes never travel through the API.

### 11.1 Conventions

- Session cookie + CSRF token (`X-CSRFToken`) for state-changing requests.
- Razorpay webhook is CSRF-exempt but requires valid signature.
- Cookies: `Secure`, `HttpOnly` for session, `SameSite=Lax`, domain `twodots.com`; CSRF origin `https://twodots.com`. The session cookie is `HttpOnly`; the CSRF cookie is intentionally **not** `HttpOnly` (the SPA reads it to send the `X-CSRFToken` header). Only `/healthz` is the canonical health endpoint (the duplicate `/api/v1/healthz` was removed).
- Errors: `{"code": "machine_code", "message": "human text", "fields": {...}}`. The user-facing error taxonomy is defined in `docs/design/SAAS_UI_POLICY.md` §8 (specific input codes `E001`–`E401`; deliberately vague `E201` sign-in, `E202` account-may-exist, `E301` permission-denied, `E501` payment-failed). **Alignment status:** the implemented envelope currently returns DRF-style codes (`validation_error`, `not_found`, …); mapping backend responses to the E-code contract (public shape per §8, internal detail only in server logs) is a Phase 1 task — the prototype's E-code labels are not yet API behaviour.
- Pagination: page-number, default 20, max 50.
- Timestamps: ISO 8601 UTC.
- Idempotency: checkout accepts `Idempotency-Key`; payment handling derives keys from provider IDs.
- Filtering/sorting uses explicit whitelists.

### 11.2 Endpoint catalogue

**Auth and account**

| Method | Path | Access |
|---|---|---|
| POST | `/auth/register/employee` | public |
| POST | `/auth/register/employer` | public; creates active employer |
| POST | `/auth/login` | public, throttled |
| POST | `/auth/logout` | authenticated |
| POST | `/auth/password-reset/request` | public, throttled |
| POST | `/auth/password-reset/confirm` | public, token-based |
| POST | `/auth/otp/verify` | public; enumeration-safe (registration activation / password-reset precondition) |
| GET/PATCH | `/auth/me` | authenticated |
| GET/PATCH | `/auth/me/profile` | authenticated; own profile only |
| GET | `/auth/me/export-csv` | authenticated; own data export |
| POST | `/auth/me/deletion-request` | authenticated; own deletion request, status=pending |

**Employee**

| Method | Path | Access |
|---|---|---|
| GET/PATCH | `/employee/profile` | employee own |
| GET/PUT | `/employee/experience`, `/employee/education` | employee own |
| POST | `/employee/cv/upload-intent` | employee |
| POST | `/employee/cv/upload-intent/{id}/complete` | employee; enqueues validation and ML extraction/categorisation |
| GET | `/employee/cv/{id}/extraction` | employee own; draft fields, suggested category, model/confidence |
| POST | `/employee/cv/{id}/confirm` | employee own; final confirmation of corrected details/category |
| GET | `/employee/cv` | employee |
| PATCH | `/employee/preferences` | employee |
| GET | `/employee/dashboard` | employee |

**Catalog and pricing**

| Method | Path | Access |
|---|---|---|
| GET | `/catalog/categories`, `/catalog/skills` | authenticated |
| GET | `/pricing/profile/{employee_id}` | employer; backend-resolved price |

**Cart, checkout, and payments**

| Method | Path | Access |
|---|---|---|
| GET | `/cart` | employer own |
| POST | `/cart/items` | employer |
| DELETE | `/cart/items/{id}` | employer owner |
| POST | `/checkout/orders` | employer; idempotency key required |
| GET | `/employer/orders` | employer own |
| GET | `/employer/orders/{id}` | employer owner |
| POST | `/payments/razorpay/verify` | authenticated employer |
| POST | `/payments/razorpay/webhook` | public; signature verified |
| GET | `/employer/payments` | employer own |
| GET | `/employer/purchases` | employer own |
| GET | `/employer/downloads` | employer own |

**Discovery and protected data**

| Method | Path | Access |
|---|---|---|
| GET | `/candidates` | employer; preview fields only |
| GET | `/candidates/{id}/preview` | employer; preview + price |
| GET | `/candidates/{id}` | employer with active entitlement |
| POST | `/candidates/{id}/cv/download` | employer with active entitlement; presigned GET |

**Tickets**

| Method | Path | Access |
|---|---|---|
| POST | `/tickets` | authenticated user |
| GET | `/tickets/mine` | owner |
| GET | `/tickets/mine/{id}` | owner |
| POST | `/tickets/mine/{id}/messages` | owner |
| GET | `/admin/tickets` | `view_tickets` |
| GET/PATCH | `/admin/tickets/{id}` | ticket permissions |
| POST | `/admin/tickets/{id}/messages` | `manage_tickets` |

**Administration**

| Method | Path | Permission |
|---|---|---|
| CRUD | `/admin/categories`, `/admin/skills` | `manage_categories` |
| CRUD | `/admin/profile-prices` | `manage_profile_prices` |
| GET | `/admin/orders`, `/admin/payments` | `view_orders` / `view_payments` |
| GET | `/admin/purchases`, `/admin/downloads` | `view_purchases` / `view_downloads` |
| POST | `/admin/refunds` | `manage_refunds` |
| GET | `/admin/employers`, `/admin/employees` | `view_employers` / `view_employees` |
| CRUD | `/admin/groups`, `/admin/subadmins` | group/Subadmin permissions |
| GET | `/admin/users` | `view_users`; role filter + search; enumeration-safe |
| GET/PATCH | `/admin/users/{id}` | `view_users` GET; `manage_users` PATCH |
| PATCH | `/admin/users/{id}/ban` | `manage_users`; audited; Superadmin cannot ban self |
| PATCH | `/admin/users/{id}/reactivate` | `manage_users`; audited |
| GET | `/admin/users/{id}/export-csv` | `export_user_data`; audited |
| POST | `/admin/users/{id}/deletion-request` | `request_user_deletion`; pending-only; audited |
| GET | `/auth/me/deletion-status` | `IsAuthenticated`; deletion status (none/pending/scheduled, can_cancel) |
| POST | `/auth/me/deletion-request/cancel` | `IsAuthenticated`; cancel pending/scheduled deletion |
| DELETE | `/admin/users/{id}` | `manage_users`; `settings.DEBUG`-gated hard delete (dev only) |
| GET | `/admin/audit-logs` | `view_audit_logs` |
| GET | `/healthz` | public, infrastructure only |

### 11.3 Privacy contract

- Preview serializer whitelist: display/anonymous candidate label, headline, top skills, experience, city, category, price. *(Interim prototype behaviour is an anonymous label such as `Candidate IT-104`; whether a real display name appears in previews is OQ-016/OQ-004, Gate G5 — see `docs/design/WIREFRAME_GUIDE.md`.)*
- Contact, CV, salary, and full history are excluded from previews by construction.
- Full profile serializer is only reachable behind an entitlement check.
- Admin responses never include candidate CV contents; files use authorized presigned URLs.
- Logs/errors never include secrets, CV contents, contact details, or session identifiers.

---

## 12. Frontend architecture

- Vercel serves the SPA; SPA calls same-origin `/api/v1/...`.
- Public routes: home, login, employee/employer registration, password reset.
- Role areas: `/employee/*`, `/employer/*`, `/admin/*`.
- Employee flow: register → upload CV → review ML-extracted details and suggested category → correct if needed → final confirmation.
- Employer flow: dashboard → search → preview → cart → checkout → Razorpay Checkout → order status → purchased profiles/downloads.
- `GET /auth/me` supplies role and permissions; route guards are UX only.
- **UX specification:** the prototype in `docs/design/pages/` (governed by `DESIGN_SYSTEM.md` + `SAAS_UI_POLICY.md`, inventoried in `WIREFRAME_GUIDE.md`) is the visual/behavioural spec for all frontend work. It is HTML/CSS/JS only and must be ported into shared React components — not copied page-by-page. Note the prototype shows Subadmin and Superadmin as separate page sets for review convenience; the shipped app has **one** permission-filtered `/admin/*` area. Prototype gaps/simplifications are logged (not applied) in `docs/design/design-suggestion.md`.
- **Permission-aware visibility** (per `SAAS_UI_POLICY.md` §4): standard-user sections are hidden; partially-visible admin surfaces use disabled-with-reason (who can grant access) rather than dead-end 403s. Backend enforcement is unaffected.
- TanStack Query keys cover cart, orders, payments, purchases, and downloads.
- Razorpay Checkout receives only the public key, order id, and amount from the backend. It must never receive secrets.
- No client-side financial decisions: prices, totals, permissions, and access state come from the backend.
- No protected candidate data is cached outside authorized views or stored in localStorage.
- Query invalidation after payment confirmation refreshes order, purchase, and entitlement state.

---

## 13. Configuration and environment

### 13.1 Environment model

| Environment | Frontend | Backend | Data |
|---|---|---|---|
| Local | Vite/Compose client | Django runserver/container | Postgres, Redis, MinIO |
| Preview | Vercel preview | Mock API or approved staging API | No production data |
| Staging (recommended) | Vercel staging | ECS staging | RDS/Redis/S3 staging |
| Production | Vercel production | ECS web + worker | RDS Multi-AZ, ElastiCache, S3 |

With the single-environment decision, previews must use a mocked API. Never point previews at production data or cookies.

### 13.2 Backend environment variables (implemented)

These are the variables read by `server/server/settings/base.py` (via `django-environ`).

| Variable | Purpose | Notes |
|---|---|---|
| `DEBUG` | debug flag | `dev` forces `DEBUG=True`; `prod` forces `False` |
| `ALLOWED_HOSTS` | host validation | comma-separated; required non-empty in `prod` (fail-fast) |
| `DJANGO_SECRET_KEY` | signing | required in `prod` (fail-fast); dev falls back to an insecure dev-only value |
| `DATABASE_URL` | database | defaults to local SQLite; required non-empty in `prod` |
| `REDIS_URL` | cache | defaults to `redis://localhost:6379/0`; set `USE_LOCAL_CACHE=true` in `dev` when Redis is not running |
| `CELERY_BROKER_URL`, `CELERY_RESULT_BACKEND` | Celery broker/result backend | default `redis://localhost:6379/0` and `/1` |
| `MINIO_ENDPOINT`, `MINIO_ACCESS_KEY`, `MINIO_SECRET_KEY`, `MINIO_BUCKET`, `MINIO_USE_SSL` | S3-compatible storage (MinIO locally) | defaults to `http://localhost:9000`, bucket `twodots`, no SSL |
| `RAZORPAY_KEY_ID`, `RAZORPAY_KEY_SECRET`, `RAZORPAY_WEBHOOK_SECRET` | Razorpay (server-side only) | used by the (not yet implemented) payments module; keys/webhook secret are never exposed to the SPA |
| `ML_MODEL_NAME`, `ML_MODEL_CACHE_DIR` | ML model identifier and local cache dir | `sentence-transformers/all-MiniLM-L6-v2` by default |
| `EMAIL_URL` | email backend selection | `console://` locally; `prod` settings fail fast unless the URL scheme is `smtp*` (e.g. `smtp://user:pass@host:587`), except when `ALLOW_CONSOLE_EMAIL=true` is set explicitly (local Compose only); `DEFAULT_FROM_EMAIL` / `SUPPORT_EMAIL` |
| `CORS_ALLOWED_ORIGINS`, `CSRF_TRUSTED_ORIGINS` | cross-origin/rewrite hosts | empty by default (same-origin via Vercel rewrite); `dev` defaults the latter to the former |

`test` overrides the database with in-memory SQLite, uses the local memory cache, disables Axes, and enables Celery eager mode.

Secrets live in AWS Secrets Manager and are injected into ECS as environment variables. `.env.example` uses placeholders only. Production fails fast on missing required config.

#### Razorpay commercial and onboarding notes

Preserved from `docs/RAZORPAY.md` (see OBR-023 and OQ-027):

- Razorpay fee assumption: 2% per transaction.
- GST assumption: 18% of that 2% fee.
- Platform charges: ₹0.
- Maintenance charges: ₹0.
- GST applies only if Twodots is registered, or can register, as an individual business.
- Razorpay onboarding requires proof of address and bank details.

These are client-reference/operational assumptions, not hardcoded application amounts. The employer-facing payable amount is the cart/order total in INR; Razorpay fees/GST are platform-side settlement costs and are not added as buyer-facing line items (OBR-023). KYC data collection must follow OQ-027; do not invent app-owned KYC storage.

### 13.3 Frontend environment variables

| Variable | Purpose | Notes |
|---|---|---|
| `VITE_API_BASE_URL` | usually `/api` | must not expose infrastructure host |
| `VITE_RAZORPAY_KEY_ID` | Razorpay Checkout public key | safe to expose |
| `VITE_SENTRY_DSN` | optional error reporting | only if approved; no PII |

### 13.4 Database configuration

Configured by Superadmin or permitted Subadmin, validated, revisioned, and cached: category/subcategory/skill records, profile prices, upload limits, support email. Razorpay secrets are never stored in the database.

### 13.5 Environment selection (dev / prod / test)

The backend is configured by the `DJANGO_SETTINGS_MODULE` environment variable. There is intentionally no bare `server.settings` default: `server/settings/__init__.py` raises `ImproperlyConfigured` if it is set to the package itself.

| Module | Selected by | Purpose |
|---|---|---|
| `server.settings.dev` | `manage.py` (default), local shell | Local development: `DEBUG=True`, insecure dev-only `SECRET_KEY` fallback, permissive `ALLOWED_HOSTS` default, optional local cache via `USE_LOCAL_CACHE=true`, Celery eager opt-in via `CELERY_TASK_ALWAYS_EAGER` |
| `server.settings.prod` | `docker-compose.yml` api/worker/beat; `server/Dockerfile` | Production hardening: `DEBUG=False`, fail-fast on missing `DJANGO_SECRET_KEY`/`DATABASE_URL`/`ALLOWED_HOSTS` or a non-SMTP `EMAIL_URL` (unless `ALLOW_CONSOLE_EMAIL=true`, local Compose only), `SECURE_SSL_REDIRECT` (default true), HSTS, secure session/CSRF cookies |
| `server.settings.test` | pytest (`pytest.ini`) | In-memory SQLite, local memory cache, Axes disabled, MD5 password hasher, Celery eager mode |

In short: dev is permissive for local development; prod enforces secure defaults and fails fast on missing required config; test is isolated and fast.

How to select an environment:

- **Local (dev):** copy `.env.example` to `.env`, set `DEBUG=true`, then run `python manage.py runserver` from `server/` (`manage.py` defaults to `server.settings.dev`).
- **Production (prod):** set `DJANGO_SETTINGS_MODULE=server.settings.prod` (or rely on the Dockerfile/compose services), and provide `DJANGO_SECRET_KEY`, `DATABASE_URL`, and `ALLOWED_HOSTS`.
- **Tests (test):** run pytest; `pytest.ini` sets `DJANGO_SETTINGS_MODULE = server.settings.test`.

Settings modules read `.env` from `server/` or the project root.

---

## 14. Audit logging

- Written in the same transaction as the action.
- Covers registration, price changes, order creation, provider order creation, verification, payment confirmation/failure, entitlement creation, protected profile views, CV downloads, refunds, tickets, permission changes, and account changes.
- Records actor (user/system/webhook event), action code, target, timestamp, and minimal metadata.
- Read access requires `view_audit_logs`; endpoint is read-only, paginated, filterable.
- Audit rows are never edited or deleted through the application.

---

## 15. Security controls

| Area | Control |
|---|---|
| Passwords | Django hashing and validators; no plaintext or logging |
| Sessions | Secure/HttpOnly/SameSite cookies; CSRF on state changes |
| Authorization | API + service checks; deny by default; ownership derived from user |
| Candidate privacy | Whitelist serializers; entitlement check on full profile/CV; no public media |
| Payments | Server-created orders; signature verification; raw-body webhook verification; idempotent fulfillment |
| Financial integrity | Immutable order snapshots; unique provider IDs; locked state transitions |
| Refunds | Manual, permission-gated, audit-linked; no browser-triggered money movement |
| Uploads | Presigned POST constraints; server-side validation; quarantine; no execution |
| Downloads | Short-lived presigned GET after authorization; opaque keys; logged |
| Secrets | Secrets Manager → ECS env; only Razorpay public key in SPA |
| Transport | HTTPS/HSTS at Vercel and ALB |
| Network | ECS/RDS/Redis private; ALB is only public backend entry |
| Origin access | Restrict ALB where possible; shared rewrite header as defence in depth |
| Dependencies | Pinned versions; vulnerability review in CI |
| Abuse | Throttling on auth, registration, checkout, ticket creation |
| Database | Least-privilege app role; backups; no destructive public endpoints |

---

## 16. Performance and scalability

Proposed targets (OQ-006):

| Metric | Target |
|---|---|
| Candidate search p95 | < 300 ms for 20-row page |
| Other JSON endpoints p95 | < 200 ms |
| Candidate pool | 50,000 discoverable profiles |
| CV upload limit | 5 MB default, configurable |
| List page size | 20 default, 50 max |
| Backup | Nightly DB + files; RPO 24 h, RTO 4 h |

Techniques: indexed `visibility`, `category`, `city`, `experience_months`; M2M skill filtering with `distinct`; `select_related`/`prefetch_related`; query-count tests; direct S3 transfers; Celery for parsing; settings cache with invalidation.

Growth path (not MVP): read replica, full-text search, larger worker pools, CloudFront in front of S3, cache search facets.

---

## 17. Testing strategy

| Layer | Scope | Examples |
|---|---|---|
| Unit | Validators, serializers, permissions, paise/price helpers | invalid file, negative price, unconfirmed-category pricing guard |
| ML pipeline | Extraction/categorisation and confirmation | draft never auto-applied; model failure/low-confidence fallback; employee override audited; confirmed category only |
| Service/integration | Financial and state transitions | order snapshot, invalid signature rejected, duplicate webhook no-op, entitlement once |
| Concurrency | PostgreSQL with real threads | simultaneous checkout returns one order, duplicate fulfillment blocked |
| Authorization matrix | Role × permission × endpoint | Subadmin without permission 403; employer cannot read another employer's order |
| Privacy | Response assertions | previews contain no contact/CV; full profile requires entitlement; CV URL requires entitlement |
| Payment security | Provider verification | tampered callback rejected; invalid webhook signature rejected; amount mismatch rejected |
| API contract | Status codes, errors, pagination | stable machine-readable errors |
| E2E | Playwright critical journeys | register → upload CV → ML suggestion/mock → employee correction/confirmation → search → cart → Razorpay sandbox/mock → paid access → download |
| Upload pipeline | Presigned intent and validation | wrong MIME/size rejected; unvalidated CV cannot attach |
| Infrastructure smoke | Compose and production image boot | migrations apply; worker consumes task; `/healthz` responds |

Coverage expectation: ≥90% for financial/auth service code, ≥70% overall. No phase is complete until relevant tests pass and new endpoints have permission-matrix coverage.

---

## 18. Deployment and operations

### 18.1 Local development

Compose services: `postgres` (PostgreSQL 16), `redis`, `minio`, `minio-init` (one-shot bucket creation via `manage.py ensure_bucket`), `api`, `worker`, `beat`, `client`.

Verify the local stack with `docker compose up -d --build`, then `docker compose ps` (all services running/healthy) and `curl http://localhost:8000/healthz`.

- `.env.example` documents all variables with safe placeholders.
- Seed command: categories, skills, sample profile prices, admin users, labelled demo users. No sample package.
- Razorpay local testing uses sandbox or a mocked provider/webhook path. Never use live keys locally.
- ML extraction/categorisation local testing uses a mock scorer or the selected self-hosted model; never send real CVs to an unapproved external service.
- Webhook testing uses a documented local tunnel or mock endpoint.

### 18.2 Production topology

| Layer | Service |
|---|---|
| DNS/CDN/SPA | Vercel |
| Edge rewrite | Vercel `/api/*` → ALB |
| Load balancer | AWS ALB with HTTPS |
| Compute | ECS Fargate `web`, `worker`, `beat` |
| Database | RDS PostgreSQL, Multi-AZ, encrypted |
| Broker/cache | ElastiCache Redis |
| Storage | Private S3 bucket with versioning/lifecycle |
| Secrets | AWS Secrets Manager |
| Logs/metrics | CloudWatch |
| Registry | ECR with immutable commit-SHA tags |

Migrations run as a one-off ECS task before service updates. Webhook endpoint remains publicly reachable but is protected solely by signature verification, not session auth.

### 18.3 CI/CD

- Client: Vercel PR previews; production deploy on merge to `main`.
- Server: GitHub Actions lint/format/test/`manage.py check`/`makemigrations --check`, image build, ECR push, migration task, ECS update.
- Production deploy requires manual approval.
- Rollback is redeploy of the previous immutable image.
- AWS access uses GitHub OIDC.

### 18.4 Operations

- Nightly backups; restore drill required before launch.
- Retention for orders, payments, webhook events, purchases, downloads, and audit logs is pending OQ-013; do not invent a duration.
- CloudWatch alarms for 5xx, latency, ECS restarts, RDS, Redis, queue depth, payment verification failures, and webhook processing failures.
- No production deployment without explicit approval.

### 18.5 Migration discipline

- Each schema change is reviewed for locking and data-loss risk.
- Destructive migrations require explicit approval and backup.
- Data backfills are separate, idempotent, and logged.
- `AUTH_USER_MODEL` must precede the first migration.
- Seed data is a separate command.

---

## 19. Risks and mitigations

| Risk | Impact | Mitigation |
|---|---|---|
| Duplicate payment fulfillment | Financial loss/disputes | Idempotency keys, unique provider IDs, locked transitions, replay tests |
| Webhook forgery/replay | Unauthorized access | Raw-body signature verification, unique event IDs, duplicate event no-op |
| Price drift | Wrong charges | Cart snapshots, checkout revalidation, immutable order items |
| Candidate data leakage | Privacy harm | Whitelist serializers, entitlement checks, no public files, privacy tests |
| Unresolved category/access rules | Rework | Decision gates; services refuse undefined behavior |
| ML cost, privacy, or accuracy failure | Wrong category, data exposure, or uncontrolled spend | Selected self-hosted pre-trained model (OQ-025), no-training rule without approval, draft-only output, employee confirmation, confidence/fallback tests |
| Razorpay secret exposure | Payment compromise | Secrets Manager, server-only secrets, public key only in SPA |
| Scope creep | Delay | Documented non-goals and approval requirement |
| Vercel rewrite breaks sessions/CSRF | Auth failure | Verify in Phase 1; documented API-subdomain fallback |
| Proxy limits | Failed requests/uploads | Small JSON; presigned S3; Celery |
| Two-vendor operations | Harder debugging | Request IDs, CloudWatch source of truth, runbook |
| Docs out of sync | Wrong implementation | Update docs in the same change as behavior |

---

## 20. Traceability

| Business area | Modules | Verification |
|---|---|---|
| BR-GEN, BR-PER | accounts, `permissions.py`, all views | Authorization matrix tests |
| BR-EMP, BR-FILE | employees, core storage | Upload validation, ML extraction/categorisation, and confirmation tests |
| BR-ER | employers, accounts | Direct registration tests; no pending-state endpoints |
| BR-CAT | catalog, pricing, ML service | Confirmed-category requirement, price resolution, and version tests |
| BR-CART, BR-ORD | discovery, payments | Snapshot, price-change, idempotency tests |
| BR-PAY | payments | Signature/webhook/duplicate-event tests |
| BR-ACC, BR-CAN | discovery | Entitlement checks, privacy serializer tests |
| BR-CV | discovery, employees | Authorized download and CV-version history tests |
| BR-ADM, BR-AUD | audit, admin APIs | Audit coverage and permission tests |
| BR-TKT | tickets | Ticket permission, privacy, and audit tests |

Unresolved decisions: `docs/OPEN_QUESTIONS.md`.
Implementation sequencing: `docs/IMPLEMENTATION_PLAN.md`.
