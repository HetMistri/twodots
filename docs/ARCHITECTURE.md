# Twodots — Technical Architecture

**Document:** `docs/ARCHITECTURE.md`
**Project:** Twodots Recruitment & Talent Discovery Platform
**Status:** Baseline approved 2026-12-14 (deployment architecture included)
**Companion documents:** `docs/PROJECT.md`, `docs/BUSINESS_RULES.md`, `docs/IMPLEMENTATION_PLAN.md`, `docs/OPEN_QUESTIONS.md`

---

## 0. How to read this document

This document describes the approved technical design for Twodots.

- Sections marked **Decision** are architecture decisions. A decision carries a status:
  - **Proposed** — recommended by the architecture, awaiting explicit approval.
  - **Approved** — accepted by the project owner; implementation must follow it.
  - **Superseded** — replaced by a later decision.
- The baseline decisions in §2 were approved on 2026-12-14, including the AWS/Vercel deployment architecture. Changes to an approved decision require the same explicit approval.
- No decision in this document overrides `docs/PROJECT.md` or `docs/BUSINESS_RULES.md`. Where this document and an approved business rule conflict, the conflict must be raised, not silently resolved in code.
- Unresolved product and technical questions are tracked in `docs/OPEN_QUESTIONS.md`. This document references question IDs such as `OQ-001` and `OBR-006`.
- Implementation phases referenced here are defined in `docs/IMPLEMENTATION_PLAN.md`.

The stack description reflects the repository as of 2026-12-14 (Django 6.1.4, Python 3.12, React 19.3, Vite 8.4, TypeScript 7.0). Library versions not yet installed must be verified for compatibility at installation time and pinned.

---

## 1. Architectural goals and constraints

### 1.1 Goals

1. Enforce the product's financial and privacy invariants in the backend, not in the UI.
2. Keep commercial configuration data-driven so administrators can change prices, token allocations, QR content, and limits without code changes.
3. Preserve historical purchase, token, and audit records even when configuration changes.
4. Keep the system understandable and maintainable by a small team: one deployable web application, one database, no unnecessary services.
5. Make the critical flows auditable and testable: payment approval, token credit, unlock, CV download, permission changes.
6. Support the 19 wireframed screens across four role dashboards with a consistent responsive interface.

### 1.2 Constraints

- The platform is a responsive web application for desktop and mobile browsers.
- Payment is manual: QR code plus screenshot, verified by an administrator. No payment gateway.
- Pending employer registration is distinct from an approved employer account.
- CVs and candidate contact information are protected until a valid unlock.
- Subadmin access is permission-group based; Superadmin is not.
- File formats: CV in PDF/DOCX; payment proof and QR images in JPG/PNG. Size limits are administrative settings.
- CV parsing is basic field extraction; no AI/LLM processing.
- The original SRS is reference material and is not modified by implementation decisions.

### 1.3 Explicit non-goals

Job listings, applications, ATS pipelines, interview scheduling, automated payments/reconciliation, AI ranking, and heavy CV intelligence are out of scope. The architecture must not reserve complexity for them.

---

## 2. Decision register

Status: all baseline decisions below were **approved on 2026-12-14**. New decisions follow the same register format.

| ID | Decision | Choice | Status |
|---|---|---|---|
| D1 | Application shape | Django REST API + React SPA, one public origin | Approved |
| D2 | Authentication | Django sessions + CSRF, same-origin cookies | Approved |
| D3 | Authorization model | Role on custom User + Django permission groups; deny by default | Approved |
| D4 | Financial data model | `TokenWallet` materialized balance + append-only `TokenTransaction` ledger | Approved |
| D5 | Approval atomicity | Single DB transaction, row-locked request, unique idempotency key for credit | Approved |
| D6 | Historical purchase integrity | Immutable JSON snapshot captured on request submission | Approved |
| D7 | Money representation | Integer paise; tokens as integers | Approved |
| D8 | Database | PostgreSQL 16+ (AWS RDS in production) | Approved |
| D9 | File handling | Private S3 storage; presigned upload/download; no public media URLs | Approved |
| D10 | Configuration storage | Typed singleton `PlatformSetting` + append-only `SettingRevision` | Approved |
| D11 | Candidate privacy | Serializer-level field whitelisting; unlock checked per request | Approved |
| D12 | CV extraction | `pdfplumber` + `python-docx`, draft-only output | Approved |
| D13 | Background processing | Celery worker + Redis broker for upload validation, CV parsing, notifications, cleanup | Approved (amends earlier synchronous proposal) |
| D14 | Deployment | Vercel (SPA) + AWS ECS Fargate (API/worker) + ALB + RDS + S3 + ElastiCache Redis + CloudWatch | Approved |
| D15 | Containerisation | Dockerfiles for `client/` and `server/`; Docker Compose for local development (PostgreSQL, Redis, MinIO) | Approved |
| D16 | Frontend hosting and routing | Vercel hosts the SPA; `/api/*` rewrites to the AWS ALB; no browser-visible API origin | Approved |
| D17 | File transfer | Browser ↔ S3 directly through short-lived presigned URLs; never proxy large files through Vercel | Approved |
| D18 | Secrets management | AWS Secrets Manager for the backend; Vercel environment variables for public frontend config only | Approved |
| D19 | CI/CD | Vercel Git integration for the client; GitHub Actions → ECR → ECS for the server | Approved |
| D20 | Operational baseline | CloudWatch logs/metrics/alarms; RDS automated backups; S3 versioning and lifecycle; no Kubernetes, API Gateway, or extra infrastructure until justified | Approved |

---

## 3. System context

```
                         Users / Browser
                     https://twodots.com
                 Single public origin · React SPA
                               │
                               │ HTTPS
                 ┌─────────────▼──────────────┐
                 │           Vercel            │
                 │  React build · CDN · SPA    │
                 │  /api/* rewrite · /assets   │
                 └───────┬─────────────┬───────┘
                         │             │
        normal routes    │             │ /api/*  (external rewrite)
        serve React      │             ▼
                         │     https://api-origin.twodots.com
                         │             │
                         │     ┌───────▼──────────────┐
                         │     │  AWS ALB (HTTPS)     │
                         │     │  health checks       │
                         │     └───────┬──────────────┘
                         │             │
                         │     ┌───────▼──────────────┐
                         │     │ ECS Fargate          │
                         │     │ gunicorn + Django/DRF│
                         │     │ Celery worker (async)│
                         │     └───┬────────┬─────────┘
                         │         │        │
                         │   ┌─────▼───┐ ┌──▼──────────┐
                         │   │ RDS     │ │ ElastiCache  │
                         │   │ Postgres│ │ Redis        │
                         │   └─────────┘ └──────────────┘
                         │         │
                         │   ┌─────▼────────────────────┐
                         └───│ S3 (private)              │
                             │ CVs, proofs, QR · presigned│
                             └───────────────────────────┘
```

- The browser only ever sees `twodots.com`. Vercel forwards `/api/*` to the ALB, so session cookies and CSRF remain first-party.
- The API origin `api-origin.twodots.com` exists for infrastructure only; the SPA never calls it directly.
- `www.twodots.com` redirects to `twodots.com`.
- Large files never pass through Vercel: uploads and downloads use short-lived S3 presigned URLs issued by the API after authorization.
- Background work (upload validation, CV parsing, notifications, cleanup) runs on Celery workers in ECS, using Redis as broker.
- Vercel imposes request-size and timeout limits on proxied requests. JSON payloads stay small; file bytes bypass the proxy entirely (OQ-017).
- Redis is required for Celery and is also usable for caching. No Kubernetes, API Gateway, or additional infrastructure until a concrete requirement justifies it.

### 3.1 Domain and routing

| Domain / path | Destination |
|---|---|
| `twodots.com` | Vercel (SPA) |
| `www.twodots.com` | Redirect to `twodots.com` |
| `twodots.com/login`, `/dashboard`, `/employer/*`, `/admin/*` | Vercel serves the SPA; client-side routing |
| `twodots.com/api/*` | Vercel external rewrite to AWS ALB |
| `api-origin.twodots.com` | ALB (infrastructure hostname, not used by the frontend) |
| `twodots.com/api/v1/...` | Django REST API |

### 3.2 Vercel proxy constraints and file strategy

Vercel is a frontend platform, not an API gateway. Its rewrites forward requests but impose documented request-size and timeout limits.

| Traffic | Path | Rationale |
|---|---|---|
| Auth, CRUD, search, unlock, dashboards | Vercel rewrite → ALB | Small JSON, short-lived requests |
| CV upload/download | Browser ↔ S3 presigned URL | Avoids proxy size/time limits |
| Payment proof upload | Browser ↔ S3 presigned URL | Same |
| QR image management | Admin browser ↔ S3 presigned URL, or small multipart through API | QR images are small; presigned keeps the rule consistent |
| Long-running parsing, notifications | Celery workers | Never block an HTTP request |

Current Vercel limits must be verified during Phase 0/8 against the actual plan; the design does not depend on specific numbers.

---

## 4. Technology stack

| Layer | Choice | Notes |
|---|---|---|
| Language (server) | Python 3.12 | Matches `.venv` (uv-managed) |
| Web framework | Django 6.1.x | Existing scaffold |
| API | Django REST Framework | Version verified against Django 6.1 at install |
| Database | PostgreSQL 16+ | RDS in production; SQLite only for throwaway experiments |
| DB driver | psycopg 3 | |
| Settings | `django-environ` | `.env` in development; Secrets Manager → env in production |
| Task queue | Celery | Worker container in ECS; Redis broker |
| Broker/cache | Redis (ElastiCache in production) | Required for Celery; optional caching |
| File validation | `python-magic`, Pillow | Content sniffing for PDF/DOCX/JPG/PNG |
| CV extraction | `pdfplumber`, `python-docx` | Basic extraction only; runs in Celery |
| Object storage | AWS S3 (MinIO locally) | Private buckets, presigned URLs, server-side encryption |
| AWS SDK | boto3 | Server-side only; never bundled into the SPA |
| Password hashing | Django default (PBKDF2/Argon2) | Argon2 optional after dependency review |
| UI | React 19.3 + TypeScript 7.0 + Vite 8.4 | Existing scaffold |
| Routing | React Router | |
| Server state | TanStack Query | |
| Forms/validation | react-hook-form + Zod | Client-side UX only; server remains authoritative |
| Styling | Tailwind CSS + small component layer | Wireframes: grey palette, rounded corners, minimal text |
| Lint/format | oxlint (existing), ruff/black (server) | Add ruff/black in Phase 0 |
| Testing | pytest + pytest-django (+ factory_boy); Playwright for E2E | |
| App server | gunicorn | Runs in ECS Fargate behind the ALB |
| Containers | Docker + Docker Compose | Compose for local development; images for ECS |
| Frontend hosting | Vercel | CDN, SPA routing, `/api` rewrites |
| Backend hosting | AWS ECS Fargate + ALB | Private tasks, HTTPS at the ALB |
| CI/CD | GitHub Actions (server) + Vercel (client) | Path-filtered pipelines |

Dependency policy: pin versions, review licenses, avoid packages that duplicate Django functionality, and do not add infrastructure without a concrete requirement. All Python dependencies live in `server/requirements.txt` (plus `requirements-dev.txt`); the Docker image installs from the pinned files.

---

## 5. Repository layout

```
twodots/
├── AGENTS.md
├── docs/
├── .github/
│   └── workflows/                 # server CI/CD (path-filtered)
├── client/                        # React SPA
│   ├── Dockerfile                 # local/containerised dev only (Vercel builds production)
│   ├── vercel.json                # /api rewrite + SPA fallback + security headers
│   ├── package.json
│   └── src/
│       ├── app/                   # providers, router, layouts
│       ├── api/                   # typed client, endpoint modules
│       ├── features/              # auth, employee, employer, admin, discovery
│       ├── components/            # shared UI primitives
│       ├── lib/                   # formatting, guards, query keys
│       └── routes/                # route definitions per role
├── server/
│   ├── Dockerfile                 # production image (gunicorn + Celery)
│   ├── requirements.txt
│   ├── requirements-dev.txt
│   ├── manage.py
│   ├── config/                    # Django project package
│   │   ├── settings/              # base.py, dev.py, prod.py, test.py
│   │   ├── urls.py                # includes apps.api_urls under /api/v1
│   │   ├── asgi.py / wsgi.py
│   │   ├── celery.py              # Celery application
│   │   └── permissions.py         # permission catalogue registry
│   └── apps/
│       ├── core/                  # base models, validators, storage, settings, audit helper
│       ├── accounts/              # User, auth, groups, subadmins
│       ├── employees/             # profiles, CVs, preferences
│       ├── employers/             # company profiles, registration requests
│       ├── billing/               # packages, subscriptions, payment proofs/verification, platform settings
│       ├── tokens/                # wallet, ledger, adjustments
│       ├── discovery/             # search, previews, unlocks, downloads
│       └── audit/                 # AuditLog, read APIs
├── docker-compose.yml             # local: api, worker, postgres, redis, minio, client
└── .env.example
```

Rules:

- Business operations live in `services.py` modules and are called by API views/tasks. Views do not perform multi-step financial work directly.
- Cross-app writes happen through the owning app's service functions.
- Shared primitives (timestamps, file validation, paise formatting, audit recording) live in `core`.
- `client/Dockerfile` is for local development and container parity; Vercel builds the production frontend from source.
- `server/Dockerfile` is the single production artifact for both the web and worker services; the command differs per ECS service definition.
- Deployment responsibilities:

| Component | Responsibility |
|---|---|
| `client/Dockerfile` | Local/containerised frontend development, not Vercel production |
| `client/vercel.json` | `/api/*` rewrite, SPA fallback, security headers |
| `server/Dockerfile` | Django + Gunicorn + Celery production image |
| `docker-compose.yml` | Local development environment |
| Vercel | React production hosting, CDN, routing, API forwarding |
| AWS ECS | API and Celery worker deployment |
| AWS RDS / S3 / ElastiCache | PostgreSQL / private files / broker-cache |

---

## 6. Data model

All models use `BigAutoField` primary keys, timezone-aware timestamps (`created_at`, `updated_at`), and explicit `on_delete` behavior. Financial and audit rows are never hard-deleted.

### 6.1 Accounts

**`accounts.User`** — custom user model, created before the first migration.

| Field | Type | Rules |
|---|---|---|
| `email` | EmailField | unique, `USERNAME_FIELD`, lower-cased on save |
| `password` | CharField | Django hashing only |
| `full_name` | CharField(150) | |
| `phone` | CharField(20) | validated, not unique (shared business numbers possible) |
| `role` | CharField choices | `employee`, `employer`, `subadmin`, `superadmin` |
| `is_active` | Boolean | account ban switch — **not** the employer approval state |
| `is_staff`, `is_superuser` | Boolean | Django admin access; Superadmin also has `role=superadmin` |
| `date_joined`, `last_login` | | |

Invariants:

- `role=superadmin` bypasses permission-group checks; it does not rely on group membership.
- Employer approval state is derived from `EmployerRequest.status`, not `is_active`. This separates authentication from authorization and keeps Django's inactive-user behavior meaningful (OQ-001).
- Email is the login identifier. No username column.

**`auth.Group`** is used as the Permission Group model. Only codenames in the central permission catalogue may be assigned through the application (prevents granting unrelated Django permissions).

**`accounts.SubadminProfile`** — optional metadata (created_by, notes) for Subadmin accounts.

### 6.2 Employees

**`employees.EmployeeProfile`**

| Field | Type | Rules |
|---|---|---|
| `user` | OneToOne(User) | role must be `employee` |
| `headline` | CharField(150) | short professional title |
| `summary` | TextField | |
| `city`, `country` | CharField | city used by search filters |
| `experience_months` | PositiveInteger | canonical experience measure |
| `expected_salary_paise` | PositiveBigInteger, null | integer currency |
| `category` | FK(Subcategory, null) | discovery filter |
| `skills` | M2M(Skill) | discovery filter |
| `job_status` | CharField choices | `looking`, `open_to_better`, `not_looking` |
| `visibility` | CharField choices | see OBR-018 / OQ-003 |
| `completion_percent` | PositiveSmallInteger | computed, stored for dashboards |
| `created_at`, `updated_at` | | |

`is_discoverable` is a query predicate: profile has `visibility` eligible for employers (pending OBR-018) and belongs to an active employee account. It is never accepted from the client.

**`employees.Experience`** and **`employees.Education`** — structured rows with company/institution, title/degree, start/end dates, description. Deleting a profile cascades; rows are ordinary CRUD, not financial records.

**`employees.EmployeeCV`**

| Field | Type | Rules |
|---|---|---|
| `employee` | FK(EmployeeProfile) | |
| `upload_intent` | OneToOne(UploadIntent) | validated direct-to-S3 upload |
| `storage_key` | CharField unique | final private S3 object key; never exposed directly |
| `original_filename` | CharField | sanitized, display only |
| `mime_type`, `size_bytes`, `sha256` | | recorded at validation for audit and integrity |
| `version` | PositiveInteger | monotonically increasing per employee |
| `is_current` | Boolean | exactly one current CV per employee (partial unique constraint) |
| `parse_status` | CharField | `queued`, `processing`, `parsed`, `failed` |
| `extracted_data` | JSONField | draft extraction, never auto-applied |
| `uploaded_at` | | |

Old versions are retained; exactly which version is served to an employer is governed by OBR-009.

### 6.3 Employer registration and profiles

**`employers.EmployerProfile`** — the approved company record: `user` OneToOne, `company_name`, `contact_person`, `email`, `phone`, `address`, `website`, `industry`, `description`, `created_at`, `updated_at`. Created on approval from the request. The SRS company-document upload is not modeled until OQ-002 is resolved.

**`employers.EmployerRequest`** — the pending/approved/rejected registration request and its payment data.

| Field | Type | Rules |
|---|---|---|
| `user` | FK(User, PROTECT) | created at registration with `role=employer`; access gated by status; a user may have multiple requests over time |
| `company_name`, `contact_person`, `email`, `phone`, `address` | | submitted company data, validated |
| `package` | FK(Package, PROTECT, null) | selection timing per OBR-003 |
| `package_snapshot` | JSONField | immutable at submission; includes package id, name, price_paise, tokens, validity_days, captured_at |
| `payment_config_snapshot` | JSONField | QR image reference/hash and instructions shown, per OBR-004 |
| `status` | CharField | `pending`, `approved`, `rejected` |
| `transaction_reference` | CharField, blank | |
| `payment_date` | DateField, null | SRS wireframe field |
| `rejection_reason` | TextField, blank | required when rejected |
| `decision_note` | TextField, blank | verification note per OBR-017 |
| `reviewed_by` | FK(User, PROTECT, null) | must hold an approval/rejection permission |
| `reviewed_at` | DateTime, null | |
| `submitted_at` | DateTime | |
| `created_at`, `updated_at` | | |

Constraints and rules:

- Partial unique index on `email` where `status='pending'` — prevents duplicate concurrent applications (refined by OBR-001).
- At most one `pending` request per user at a time, enforced by a partial unique index; decided requests accumulate as history.
- Status transitions are one-way: `pending → approved` or `pending → rejected`. There is no API to edit a decided request.
- A request is never deleted; rejection preserves data (BR-PAY-010).
- `package_snapshot` is written once and guarded against later modification in the model/service layer.
- Approval is idempotent (see §8.2).

**`billing.PaymentProof`** — `request` OneToOne, `upload_intent` OneToOne, `storage_key` (private S3 key), `mime_type`, `size_bytes`, `sha256`, `uploaded_at`, `status` (`pending_validation`, `validated`, `rejected`). Immutable once validated; a replacement is a new proof linked to a resubmitted request (OBR-001/OBR-015). Approval is impossible until the proof is `validated`.

**`billing.PaymentVerification`** — audit-grade decision row: `request` OneToOne, `reviewer` FK, `decision` (`approved`/`rejected`), `notes`, `proof_sha256`, `package_snapshot_hash`, `decided_at`. Implements BR-PAY-009 in addition to the AuditLog entry.

### 6.4 Packages and subscriptions

**`billing.Package`**

| Field | Type | Rules |
|---|---|---|
| `name`, `description` | | |
| `price_paise` | PositiveBigInteger | admin-configurable |
| `tokens` | PositiveInteger | admin-configurable |
| `validity_days` | PositiveInteger, null | null = no expiry until policy decided (OBR-010) |
| `is_active` | Boolean | only active packages selectable for new purchases |
| `created_at`, `updated_at` | | |

Packages are deactivated, never deleted, when historically referenced. Mutating an active package is allowed and affects future purchases only; past purchases use snapshots (D6).

**`billing.EmployerSubscription`** — one row per approved purchase: `employer` FK, `package` FK(SET_NULL), `request` OneToOne, `snapshot` JSON (immutable), `status` (`active`, `expired`, `cancelled`), `starts_at`, `ends_at` (nullable), `tokens_granted`, `created_at`.

Whether multiple active subscriptions may coexist is OBR-012; no uniqueness constraint is added until decided.

### 6.5 Tokens

**`tokens.TokenWallet`** — `employer` OneToOne, `balance` BigInteger with `CHECK (balance >= 0)`, `updated_at`. Exactly one wallet per employer, created in the same transaction as first credit.

**`tokens.TokenTransaction`** — append-only ledger.

| Field | Type | Rules |
|---|---|---|
| `employer` | FK(User, PROTECT) | |
| `amount` | BigInteger | positive = credit, negative = debit, never zero |
| `entry_type` | CharField | `purchase_credit`, `unlock_debit`, `manual_credit`, `manual_debit` (extension point for expiry) |
| `balance_after` | BigInteger | balance after applying this entry |
| `reason` | TextField | required for manual adjustments |
| `actor` | FK(User, PROTECT, null) | administrator for manual entries; null for system-generated |
| `idempotency_key` | CharField unique, null | e.g. `payment_approval:42`, `unlock:17` |
| `ref_type`, `ref_id` | CharField / PositiveBigInteger | payment request, unlock, adjustment |
| `created_at` | | |

Invariants:

- No update or delete APIs. Corrections are compensating entries with a reason.
- `wallet.balance == SUM(ledger.amount)` must hold at all times; a reconciliation command verifies it and reports drift.
- Unique `idempotency_key` makes duplicate credits/debits impossible even under concurrent requests.

### 6.6 Discovery

**`discovery.Unlock`** — `employer` FK, `employee` FK, `token_transaction` OneToOne, `tokens_charged` PositiveInteger, `unlock_cost_tokens` (the cost applied at the time), `unlocked_at`, optional `expires_at` (pending OBR-007).

Repeat-access policy (OBR-006) determines whether a unique constraint on `(employer, employee)` is added. Until decided, the model supports multiple rows but the service rejects repeat unlocks with a clear error; it never guesses.

**`discovery.CVDownload`** — `employer`, `employee`, `cv` FK(PROTECT), `unlock` FK, `downloaded_at`, request metadata (truncated user agent, IP hash). One row per served download (BR-CV-004).

### 6.7 Catalogue

**`catalog.Category`**, **`catalog.Subcategory`**, **`catalog.Skill`** — `name`, `slug` (unique), `is_active`, ordering. `Subcategory.category` FK. Skills are shared master data with case-insensitive unique names. Referenced rows are deactivated, not deleted (`PROTECT` on profiles).

### 6.8 Configuration

**`billing.PlatformSetting`** — a single-row settings record with typed columns (not an untyped key/value blob):

- `payment_qr_image` (private file), `payment_qr_updated_at`
- `payment_instructions` (text)
- `unlock_token_cost` (positive integer)
- `cv_max_size_bytes`, `payment_proof_max_size_bytes`, `qr_image_max_size_bytes`
- `allowed_cv_types`, `allowed_image_types` (fixed by policy, editable only within allowlist)
- `support_email`
- `repeat_unlock_policy` and `token_expiry_policy` — nullable until business policy is approved (must not default silently)

**`billing.SettingRevision`** — append-only: `setting_snapshot` JSON, `changed_by`, `changed_at`, `change_reason`. Every settings write creates a revision inside the same transaction.

Settings are cached in-process with invalidation on write. No commercial value may be hardcoded in views, serializers, or frontend constants.

### 6.9 Audit

**`audit.AuditLog`** — `actor` FK(User, null for system), `action_code`, `target_type`, `target_id`, `metadata` JSON (IDs, amounts, statuses — no passwords, tokens, or CV contents), `ip_hash`, `user_agent`, `created_at`.

Action codes are constants, e.g. `employer_request.approved`, `employer_request.rejected`, `token.manual_adjusted`, `package.updated`, `settings.payment_qr_updated`, `permission_group.updated`, `subadmin.groups_changed`, `candidate.unlocked`, `cv.downloaded`, `account.deactivated`. Audit writing is part of the same transaction as the action it records.

### 6.10 Upload intents (direct-to-S3)

**`core.UploadIntent`** — short-lived authorization for one browser→S3 upload.

| Field | Type | Rules |
|---|---|---|
| `user` | FK(User, PROTECT) | upload owner |
| `purpose` | CharField | `employee_cv`, `payment_proof`, `payment_qr` |
| `object_key` | CharField unique | server-generated key under the quarantine prefix |
| `expected_mime_type` | CharField | from the allowlist for the purpose |
| `max_size_bytes` | PositiveInteger | from `PlatformSetting` at intent creation |
| `status` | CharField | `pending`, `uploaded`, `validated`, `rejected`, `expired` |
| `validated_key` | CharField, blank | final key after server-side validation and copy |
| `sha256`, `size_bytes`, `mime_type` | | filled during validation |
| `failure_reason` | CharField, blank | surfaced to the user in safe language |
| `expires_at` | DateTime | short TTL for the presigned policy |
| `created_at`, `completed_at` | | |

Rules:

- The API decides the key, size limit, and MIME type; the client cannot choose the bucket path.
- Objects land in a `quarantine/` prefix. A Celery task validates them (size, magic bytes, structure), computes the hash, copies to the final prefix, and marks the intent validated.
- A bucket lifecycle rule expires unvalidated quarantine objects (for example after 1 day).
- Only validated intents may be attached to a CV, payment proof, or QR setting.
- One intent yields at most one domain object; reuse attempts are rejected.

---

## 7. Authorization model

### 7.1 Roles

| Role | Authentication | Authorization |
|---|---|---|
| Employee | Own account | Own profile, CV, preferences; discovery participation |
| Employer | Own account, including pending registration state | Approved-state gate plus own data; protected candidate data only through unlocks |
| Subadmin | Own account | Union of permissions from assigned groups; deny by default |
| Superadmin | Own account | All permissions; role-based bypass, independent of groups |

### 7.2 Permission catalogue

Permissions are declared in `Meta.permissions` on the owning model and listed centrally in `server/config/permissions.py`. Business-rule identifiers are preserved where they already exist.

| Codename | Grants | Owning module |
|---|---|---|
| `view_employer_requests` | See the verification queue and request details | employers |
| `approve_employer_requests` | Approve a pending request | employers |
| `reject_employer_requests` | Reject a pending request with reason | employers |
| `view_employers` | View approved employer records | employers |
| `manage_employers` | Edit or deactivate employer accounts | employers |
| `view_employees` | View employee records | employees |
| `manage_employees` | Edit or deactivate employee accounts | employees |
| `view_payments` | View payment requests and proof history | billing |
| `view_subscriptions` | View subscription records | billing |
| `manage_subscription_plans` | Create/edit/activate packages | billing |
| `manage_subscription_pricing` | Change package prices | billing |
| `manage_token_allocation` | Change tokens per package | billing |
| `manage_package_validity` | Change package validity | billing |
| `manage_payment_qr` | Replace the payment QR image | billing |
| `manage_payment_instructions` | Edit payment instructions | billing |
| `manage_token_pricing` | Change the unlock token cost | billing |
| `manage_platform_settings` | File-size limits, support email, general settings | billing |
| `view_tokens` | View balances and token history | tokens |
| `manage_token_adjustments` | Manual credits/debits with reason | tokens |
| `manage_categories` | Manage categories, subcategories, skills | catalog |
| `manage_permission_groups` | Create/edit permission groups | accounts |
| `manage_subadmins` | Create/edit Subadmin accounts and assignments | accounts |
| `view_audit_logs` | View audit history | audit |
| `view_downloads` | View download history | discovery |

Rules:

- Superadmin implicitly holds every codename.
- Only catalogue codenames can be assigned to groups through the application.
- A permission check is required at the API boundary *and* in the service function that mutates the resource. Hiding UI is never sufficient.
- Permission changes and group assignments are audited.

### 7.3 Enforcement pattern

```python
# API boundary
class ApproveRequestView(APIView):
    permission_classes = [IsAuthenticated, HasPerm("approve_employer_requests")]

# Service boundary (defence in depth)
def approve_employer_request(*, request_id, actor, note):
    require_perm(actor, "approve_employer_requests")
    ...
```

Object-level checks:

- Employees: `obj.user_id == request.user.id`.
- Employers: employer-owned rows filtered by `employer=request.user`; never accept an employer id from the client.
- Unlock-protected data: existence of a valid `Unlock` for `(request.user, candidate)` and the applicable access policy.
- Subadmins: no implicit access to Superadmin-only configuration; all mutation endpoints are permission-gated.

---

## 8. Core service flows

### 8.1 Employer registration (pending state)

```
POST /api/v1/auth/register/employer
  atomic:
    create User(role=employer, is_active=True, normal password hashing)
    create EmployerRequest(status=pending, user=user, snapshots filled)
    audit: employer_request.submitted
  return 201 {request_id, status: pending}
```

- The account exists and can authenticate, but employer APIs require `EmployerRequest.status == approved` and an active account.
- Registration establishes the authenticated session so the employer can continue to the package/payment step without a second login.
- While pending, only these are allowed: `GET /auth/me`, `GET /employer/request`, `GET /payments/config`, `POST /employer/request/proof`, logout, password reset.
- While rejected: status and reason visible; further submission behavior follows OBR-001/OBR-015.
- No tokens, no wallet, no company profile, no discovery access before approval.

### 8.2 Payment approval (financial core)

```
POST /api/v1/admin/requests/{id}/approve
  require_perm(approve_employer_requests)
  atomic:
    req = EmployerRequest.objects.select_for_update().get(pk=id)
    if req.status != pending: raise AlreadyDecided (409)
    snapshot = req.package_snapshot
    if snapshot is None: raise InvalidState
    activate account state (status=approved, reviewed_by, reviewed_at, note)
    EmployerProfile.get_or_create from request data
    EmployerSubscription.create(snapshot, starts_at=now, ends_at=now+validity_days)
    wallet, created = TokenWallet.objects.get_or_create(employer=req.user)
    wallet = TokenWallet.objects.select_for_update().get(pk=wallet.pk)
    TokenTransaction.create(
        amount=+snapshot.tokens,
        idempotency_key=f"payment_approval:{req.pk}",
        balance_after=wallet.balance + tokens,
        ref_type="employer_request", ref_id=req.pk)
    wallet.balance += tokens
    PaymentVerification.create(decision=approved, ...)
    AuditLog.create(action=employer_request.approved, ...)
```

Guarantees:

- The row lock plus status check prevents concurrent double approval.
- The unique idempotency key prevents double credit even if the status check is bypassed by a future bug.
- Any failure rolls back activation, subscription, credit, and audit together (BR-PAY-008).
- Rejection uses the same locked transition and records reason + audit; it never credits tokens.

### 8.3 Candidate unlock

```
POST /api/v1/candidates/{id}/unlock
  require approved employer
  atomic:
    wallet = TokenWallet.objects.select_for_update().get(employer=user)
    cost = PlatformSetting.get().unlock_token_cost
    if existing active Unlock and policy is once-only: return existing (no charge)
    if wallet.balance < cost: raise InsufficientTokens (402/409, no deduction)
    unlock = Unlock.create(employer, employee, tokens_charged=cost)
    TokenTransaction.create(amount=-cost, entry_type=unlock_debit,
        idempotency_key=f"unlock:{unlock.pk}", balance_after=wallet.balance-cost,
        ref_type="unlock", ref_id=unlock.pk)
    wallet.balance -= cost
    AuditLog.create(candidate.unlocked)
```

- Serialization of concurrent unlocks is achieved by locking the wallet row; the balance check and debit occur under the same lock.
- No deduction occurs on any failure path.
- Cost is read from configuration at unlock time; the charged amount is stored on the unlock row for history (BR-UNL-011).

### 8.4 Protected profile and CV download

```
GET /candidates/{id}            -> requires valid Unlock; full profile + contact
POST /candidates/{id}/cv/download
  require valid Unlock
  atomic:
    create CVDownload(employer, employee, current_cv, unlock, issued_at=now)
    audit: cv.downloaded
  return { download_url, expires_in }
```

- The endpoint returns a short-lived (for example 60 seconds) S3 presigned GET URL with `ResponseContentDisposition` set to a safe filename. The browser downloads directly from S3; bytes never pass through Vercel or Django.
- Authorization is re-checked on every request. Object keys are opaque; knowing a key is not sufficient to obtain a URL (BR-CV-006).
- The `CVDownload` row records issued downloads. If proof of actual byte transfer is required later, S3 server access logs can be correlated; this is not an MVP requirement.
- Admin proof viewing uses the same presigned mechanism behind `view_payments`, and can be audited as `payment_proof.viewed`.
- Search and preview endpoints never use the full profile serializer.

### 8.5 CV upload and extraction

```
POST /employee/cv/upload-intent {content_type, size}
  validate against PlatformSetting allowlist and limits
  create UploadIntent(purpose=employee_cv, quarantine key, expires_at)
  return { upload: presigned POST fields, intent_id }

Browser uploads directly to S3 (presigned POST with content-length-range)

POST /employee/cv/upload-intent/{id}/complete
  atomic: mark intent uploaded, enqueue validate_upload task
  return 202 {status: pending_validation}

Celery: validate_upload
  check object size/type, magic bytes, PDF/DOCX structure, compute sha256
  copy to final prefix, mark intent validated
  create EmployeeCV(version+1, is_current=True, parse_status=queued)
  enqueue parse_cv

Celery: parse_cv
  extract fields with page/time caps -> extracted_data draft, parse_status=parsed/failed
  employee reviews draft in the UI and explicitly saves profile fields
```

- Extraction output is a draft; it never overwrites confirmed profile data (BR-EMP-004).
- Parsing failure is a normal outcome: the CV remains stored and validated, and the employee fills fields manually.
- Upload validation and parsing are asynchronous so large files never occupy a web request; progress is visible through the intent/CV status.
- The same intent/finalize mechanics serve payment proofs (`purpose=payment_proof`) and QR image updates (`purpose=payment_qr`); approval requires a validated proof.
- Quarantine objects that are never confirmed expire via an S3 lifecycle rule; Celery beat also purges expired intents.

---

## 9. Data integrity and concurrency

| Risk | Control |
|---|---|
| Double approval / double credit | Row lock on request + status transition check + unique `idempotency_key` |
| Concurrent unlock overspend | `SELECT ... FOR UPDATE` on wallet + `CHECK (balance >= 0)` + single transaction |
| Ledger/wallet drift | All mutations through `tokens.services` helpers; reconciliation command; `balance_after` on every entry |
| Partial approval | Single transaction covering activation, subscription, credit, verification, audit |
| Historical purchase mutation | Immutable snapshots (package, payment config) + `PROTECT` FKs; packages deactivated, not deleted |
| Money rounding | Integer paise only; no floats anywhere in price/token paths |
| Audit tampering | Append-only API; no update/delete endpoints; production DB user lacks delete on audit/ledger tables |
| Stale configuration | Request/snapshot captures the values that were shown and approved |

Isolation: PostgreSQL default `READ COMMITTED` is sufficient because all financial decisions occur under explicit row locks in one transaction. A deadlock or serialization failure returns a retryable 409 to the client; the server never silently retries a financial mutation.

---

## 10. File storage and validation

### 10.1 Storage

- **Backend:** AWS S3 in production; MinIO (S3-compatible) in local Docker Compose for parity. No candidate files on the application filesystem.
- **Buckets:** one private bucket per environment (or prefixed keys in one bucket) with Block Public Access enabled, default encryption (SSE-S3 or SSE-KMS), TLS-only bucket policy, and versioning.
- **Key layout:** `quarantine/{purpose}/{uuid}` for unvalidated uploads; `cvs/{employee_id}/{uuid}.{ext}`, `proofs/{request_id}/{uuid}.{ext}`, `config/qr/{uuid}.{ext}` after validation. The client never chooses a key.
- **Naming:** random UUID + canonical extension; the original filename is metadata only.
- **Access:** only through short-lived presigned URLs issued by authorized API calls. No `MEDIA_URL`, no public bucket, no direct database exposure of keys to candidates/employers.

### 10.2 Upload validation pipeline

1. Client requests an upload intent; the API checks permission, purpose, MIME allowlist, and size limit from `PlatformSetting`, then returns a presigned POST policy limited to that exact key, content type, and size range.
2. The browser uploads directly to S3. The API never handles the bytes and Vercel never proxies them.
3. Client calls `complete`; a Celery task validates:
   - `HeadObject` size and content type;
   - magic-byte sniffing (`python-magic`);
   - PDF: parseable, not encrypted, page limit respected;
   - DOCX: valid ZIP with expected entries;
   - JPG/PNG: decodable by Pillow and within pixel bounds.
4. On success the object is copied to the final prefix, hashed (sha256), and linked to the domain object; on failure the intent is rejected, the object is left to lifecycle expiry, and the user receives a safe error message.
5. Quarantine objects expire via lifecycle rule (for example 1 day); Celery beat purges expired intents.

### 10.3 Domain rules

- **CVs:** PDF/DOCX only; versioned; previous versions retained per retention policy; only the current validated version is downloadable.
- **Payment proofs:** JPG/PNG only; immutable once validated; a replacement is a new proof on a resubmitted request.
- **QR image:** JPG/PNG; replaced atomically; the prior version is retained in the settings revision history.
- **Downloads:** presigned GET with a 60-second TTL; `Content-Disposition` uses a sanitized filename.
- **Never:** trust extension alone, execute uploads, log file contents, expose bucket listings, or place candidate files in the SPA build.

### 10.4 Local development

MinIO runs in Docker Compose with two buckets (private files, test uploads). The storage adapter is configured by environment, so the same boto3 code path runs locally and in production. Tests use a disposable bucket or `moto`-style S3 mocking for speed; at least one integration test exercises real presigned URLs against MinIO.

---

## 11. API design

Base path `/api/v1`. JSON for all API payloads — file bytes never travel through the API. The browser origin is always `https://twodots.com`; Vercel rewrites `/api/*` to the ALB, so CORS is not enabled and cookies stay first-party.

### 11.1 Conventions

- Authentication: session cookie + CSRF token (`X-CSRFToken`) for state-changing requests.
- Cookie/CSRF behind the Vercel rewrite: `SESSION_COOKIE_DOMAIN=twodots.com`, `CSRF_COOKIE_DOMAIN=twodots.com`, `Secure`, `HttpOnly` for the session cookie, `SameSite=Lax`; `CSRF_TRUSTED_ORIGINS=https://twodots.com`; `USE_X_FORWARDED_HOST=True`; `ALLOWED_HOSTS` includes `twodots.com` and `api-origin.twodots.com`. The CSRF cookie is readable by the SPA by design.
- Proxy limits: requests through Vercel must stay small and fast. Uploads use presigned S3 URLs; long-running work is queued to Celery. Any endpoint that could exceed proxy limits is redesigned, not tuned.
- Errors: HTTP status + `{"code": "machine_code", "message": "human text", "fields": {...}}`. Authorization failures do not reveal whether a protected resource exists.
- Pagination: page-number, default 20, maximum 50. Lists are ordered deterministically.
- Filtering/sorting: explicit whitelists per endpoint; unknown parameters are rejected or ignored explicitly, never passed to the ORM.
- Timestamps: ISO 8601 UTC.
- Idempotency: manual token adjustments accept an `Idempotency-Key` header; approval and unlock derive keys from their database references; upload completion is idempotent per intent.
- Versioning: breaking changes require `/api/v2`; additive fields are allowed in `v1`.

### 11.2 Endpoint catalogue

**Uploads (all purposes)**

| Method | Path | Access |
|---|---|---|
| POST | `/uploads/intents` | authenticated; purpose-specific permission; returns presigned POST + intent id |
| POST | `/uploads/intents/{id}/complete` | owner; enqueues validation |
| GET | `/uploads/intents/{id}` | owner; status only |

**Auth and account**

| Method | Path | Access |
|---|---|---|
| POST | `/auth/register/employee` | public |
| POST | `/auth/register/employer` | public (creates pending request) |
| POST | `/auth/login` | public, throttled |
| POST | `/auth/logout` | authenticated |
| POST | `/auth/password-reset/request` | public, throttled |
| POST | `/auth/password-reset/confirm` | public, token-based |
| GET | `/auth/me` | authenticated (returns role + employer status) |
| PATCH | `/auth/me` | authenticated (full name, phone, password change) |

**Employee**

| Method | Path | Access |
|---|---|---|
| GET/PATCH | `/employee/profile` | employee (own) |
| GET/PUT | `/employee/experience`, `/employee/education` | employee (own) |
| POST | `/employee/cv/upload-intent` | employee; starts presigned upload |
| POST | `/employee/cv/upload-intent/{id}/complete` | employee; queues validation/parse |
| GET | `/employee/cv` | employee list/current + parse status |
| PATCH | `/employee/preferences` | job status, visibility, expected salary |
| GET | `/employee/dashboard` | completion, CV status |

**Employer**

| Method | Path | Access |
|---|---|---|
| GET/PATCH | `/employer/profile` | approved employer |
| GET | `/employer/request` | own request status (pending/rejected/approved) |
| POST | `/employer/request/proof/upload-intent` | own pending request |
| POST | `/employer/request/proof/upload-intent/{id}/complete` | own pending request |
| GET | `/payments/config` | pending/approved employer (QR + instructions) |
| GET | `/employer/subscription` | approved employer |
| GET | `/employer/tokens` | approved employer (balance) |
| GET | `/employer/tokens/transactions` | approved employer |
| GET | `/employer/downloads` | approved employer |
| POST | `/employer/requests` | approved employer (additional purchase, OBR-012) |

**Discovery**

| Method | Path | Access |
|---|---|---|
| GET | `/candidates` | approved employer; preview fields only |
| GET | `/candidates/{id}/preview` | approved employer; preview fields only |
| POST | `/candidates/{id}/unlock` | approved employer; token cost enforced |
| GET | `/candidates/{id}` | approved employer with valid unlock |
| POST | `/candidates/{id}/cv/download` | approved employer with valid unlock; logs download; returns presigned GET |

**Administration** (all permission-gated; Superadmin always allowed)

| Method | Path | Permission |
|---|---|---|
| GET | `/admin/requests` | `view_employer_requests` |
| GET | `/admin/requests/{id}` | `view_employer_requests` |
| POST | `/admin/requests/{id}/approve` | `approve_employer_requests` |
| POST | `/admin/requests/{id}/reject` | `reject_employer_requests` |
| GET | `/admin/employers`, `/admin/employees` | `view_employers` / `view_employees` |
| GET | `/admin/payments` | `view_payments` |
| POST | `/admin/payments/{id}/proof/download` | `view_payments`; presigned GET |
| CRUD | `/admin/packages` | `manage_subscription_plans` (+ field-specific permissions) |
| CRUD | `/admin/categories`, `/admin/skills` | `manage_categories` |
| GET/PUT | `/admin/settings` | `manage_platform_settings` |
| POST | `/admin/settings/payment-qr/upload-intent` | `manage_payment_qr` |
| POST | `/admin/settings/payment-qr/upload-intent/{id}/complete` | `manage_payment_qr` |
| PUT | `/admin/settings/payment-instructions` | `manage_payment_instructions` |
| PUT | `/admin/settings/unlock-cost` | `manage_token_pricing` |
| GET | `/admin/groups`, CRUD | `manage_permission_groups` |
| GET | `/admin/subadmins`, CRUD | `manage_subadmins` |
| POST | `/admin/employers/{id}/token-adjustments` | `manage_token_adjustments` |
| GET | `/admin/audit-logs` | `view_audit_logs` |
| GET | `/admin/downloads` | `view_downloads` |
| GET | `/healthz` | public, infrastructure only |

### 11.3 Privacy contract

- Candidate preview serializer is an explicit whitelist: display name, headline, top skills, total experience, city, category. Contact fields, CV, salary, and full history are excluded by construction (OQ-004, OQ-016).
- Full candidate serializer is only reachable through an unlock-authorized view.
- Admin serializers expose submitted payment proofs only to `view_payments`/review permissions; proof files are served by authorized endpoints, not embedded URLs.
- Error messages and logs never include CV content, contact details, passwords, or session identifiers.

---

## 12. Frontend architecture

- **Hosting:** Vercel builds and serves the SPA from `client/`, with the CDN and client-side routing configured in `client/vercel.json`.
- **API access:** the SPA calls same-origin `/api/v1/...`; Vercel rewrites `/api/*` to the ALB. No API hostname appears in frontend code, and no CORS credentials configuration is needed.
- **Environment:** `VITE_*` variables only contain public values (for example the API base path). No AWS credentials, bucket names, or secrets are bundled into the SPA.
- **Previews:** Vercel preview deployments must not point at production data. They use a staging API or a mocked API; the strategy is OQ-022.
- **Routing:** public routes (`/`, `/login`, `/register/employee`, `/register/employer`, password reset), then role-prefixed areas: `/employee/*`, `/employer/*`, `/admin/*`. Route guards are UX only; every screen handles 401/403 from the API.
- **Auth state:** `GET /auth/me` on load; stores role and employer status; redirects pending employers to the payment-status screen instead of the dashboard.
- **Data fetching:** TanStack Query with typed API modules per feature. Query keys are centralized. Mutations invalidate affected keys (wallet balance, request status, download list).
- **Forms:** react-hook-form + Zod schemas that mirror server validation for UX; server errors are mapped to fields by `code`.
- **Layouts:** one public layout, one dashboard shell per role with the navigation shown in the wireframes. Responsive: sidebar collapses on mobile, tables become stacked cards.
- **Design system:** grey palette, rounded corners, minimal text, clear status pills (Pending/Approved/Rejected), visible token balance, accessible contrast and focus states. Status is always conveyed by text, not colour alone.
- **Uploads:** request an upload intent, POST the file directly to S3, then call `complete`; show queued/processing/validated states. Client-side format/size pre-check mirrors, but never replaces, server validation.
- **Downloads:** call the authorized download endpoint, then follow the short-lived presigned URL. No object keys or bucket URLs are constructed in the client.
- **Sensitive data:** no candidate contact data cached outside authorized views; no protected data in localStorage; logout clears caches.
- **No business rules in the client:** pricing, token costs, limits, and permissions are fetched from the API (or enforced server-side); the client never computes financial outcomes.

---

## 13. Configuration and environment

### 13.1 Platform environment model

| Environment | Frontend | Backend | Data | Purpose |
|---|---|---|---|---|
| Local | Vite dev server (or client container) | Django runserver / container | Postgres, Redis, MinIO in Compose | Development |
| Preview | Vercel preview deployment | Staging API or mock | Staging only, never production | PR review (OQ-022) |
| Staging (recommended) | Vercel staging | ECS staging service | RDS/Redis/S3 staging | Pre-release verification |
| Production | Vercel production | ECS production service + worker | RDS Multi-AZ, ElastiCache, S3 | Live |

If a full staging environment is not funded, preview deployments must use a mocked API rather than production.

### 13.2 Backend environment variables

Secrets are stored in **AWS Secrets Manager** and injected into the ECS task definition as environment variables at runtime. Nothing sensitive lives in the repository, the image, or Vercel.

| Variable | Purpose | Notes |
|---|---|---|
| `DJANGO_SECRET_KEY` | signing | required, no default; rotated for production |
| `DJANGO_DEBUG` | debug flag | `false` in all deployed environments |
| `DJANGO_ALLOWED_HOSTS` | host validation | `twodots.com`, `api-origin.twodots.com` (per environment) |
| `DATABASE_URL` | RDS PostgreSQL connection | required; TLS enabled |
| `DATABASE_CONN_MAX_AGE` | connection reuse | tuned per ECS task count |
| `REDIS_URL` | Celery broker/cache | ElastiCache endpoint |
| `CELERY_TASK_ALWAYS_EAGER` | test/local switch | only in tests |
| `AWS_REGION`, `S3_BUCKET_NAME` | object storage | bucket is private |
| `S3_QUARANTINE_PREFIX`, `S3_LIFECYCLE_DAYS` | upload handling | defaults documented |
| `EMAIL_URL` / SMTP vars | password reset delivery | console backend in local dev (OQ-015) |
| `CSRF_TRUSTED_ORIGINS` | `https://twodots.com` | per environment |
| `SESSION_COOKIE_DOMAIN`, `CSRF_COOKIE_DOMAIN` | `twodots.com` | required for the rewrite setup |
| `SESSION_COOKIE_SECURE`, `CSRF_COOKIE_SECURE` | `true` in deployed environments | |
| `USE_X_FORWARDED_HOST`, `SECURE_PROXY_SSL_HEADER` | proxy awareness | required behind ALB/Vercel |
| `DJANGO_LOG_LEVEL` | logging | JSON logs to stdout → CloudWatch |

### 13.3 Frontend environment variables

| Variable | Purpose | Notes |
|---|---|---|
| `VITE_API_BASE_URL` | usually `/api` | must not point at `api-origin` |
| `VITE_SENTRY_DSN` (optional) | client error reporting | only if approved; no PII |

- `.env.example` files document every variable with safe placeholders.
- Settings split into `base.py`, `dev.py`, `prod.py`, `test.py`; `prod` fails fast on missing required configuration.
- The scaffold's committed `SECRET_KEY`, `DEBUG=True`, and empty `ALLOWED_HOSTS` are replaced in Phase 0.
- CI uses GitHub OIDC to assume a deploy role; long-lived AWS access keys are not stored in GitHub.

### 13.4 Commercial configuration (database)

Configured by Superadmin or permitted Subadmin, validated, revision-logged, and cached: payment QR, payment instructions, package name/price/tokens/validity, unlock cost, upload size limits, support email. Pending policy fields (`repeat_unlock_policy`, `token_expiry_policy`) stay null until approved.

---

## 14. Audit logging

- Recorded in the same transaction as the action.
- Covered actions: registration submission, approval/rejection, payment verification, token credits/debits/manual adjustments, package and settings changes, permission-group and Subadmin changes, account status changes, unlocks, downloads, configuration changes.
- Actor (user or system), action code, target, timestamp, and minimal metadata are captured; never secrets or candidate content.
- Read access requires `view_audit_logs`; the endpoint is read-only and paginated/filterable by date, actor, and action.
- Audit rows are never edited or deleted through the application.

---

## 15. Security controls

| Area | Control |
|---|---|
| Passwords | Django hashing, validators, no plaintext storage or logging, throttled reset |
| Sessions | HttpOnly + Secure + SameSite cookies, CSRF enforcement, logout invalidates session; cookie domain scoped to `twodots.com` behind the Vercel rewrite |
| Authorization | Backend checks at API and service layers; deny by default; object ownership verified |
| Candidate privacy | Whitelist serializers; unlock check on detail/CV; no public media; no PII in logs/errors |
| Uploads | Presigned POST constrained by key, MIME type, and size; server-side magic-byte and structural validation in Celery; quarantine prefix; no execution |
| Downloads | Short-lived presigned GET issued only after authorization; opaque keys; download logged |
| Payments | Manual verification only; one-way status transitions; atomic approval; validated proof required; audit trail |
| Financial integrity | Ledger + wallet constraints + row locks + idempotency keys |
| Configuration | Permission-gated, validated, revisioned, cache-invalidated |
| Transport | HTTPS/HSTS in production at Vercel and the ALB; secure cookies |
| Secrets | AWS Secrets Manager → ECS task environment; `.env` ignored; no keys in source, image, or client bundle |
| Network | ALB public; ECS tasks, RDS, and Redis in private subnets; security groups allow only ALB→ECS, ECS→RDS/Redis, and required S3 egress; no public database endpoint |
| Origin access | Restrict the ALB to Vercel egress ranges where the plan provides them, and add a shared header on the Vercel rewrite as defence in depth; application auth and CSRF remain the primary controls (OQ-023) |
| Object storage | S3 Block Public Access, TLS-only bucket policy, default encryption, versioning, lifecycle expiry for quarantine |
| Dependencies | Pinned versions, review on addition, vulnerability scan in CI |
| Abuse | Throttling on login, registration, password reset, and unlock endpoints |
| Database | Least-privilege application role; no destructive admin endpoints; RDS automated backups |
| Django admin | Available only to Superadmin accounts; not linked from the product UI; optionally restricted by IP in production |

---

## 16. Performance and scalability

Proposed targets (OQ-006):

| Metric | Target |
|---|---|
| Candidate search API p95 | < 300 ms for a 20-row page |
| Other JSON endpoints p95 | < 200 ms |
| Candidate pool | Up to 50,000 discoverable profiles without redesign |
| Default upload limits | CV 5 MB, payment proof 5 MB, QR 2 MB (all configurable) |
| List page size | 20 default, 50 max |
| Backup | Nightly database + file backup; RPO 24 h, RTO 4 h |

Techniques: Vercel CDN for the SPA and static assets; direct S3 transfer for files; indexed filter columns (`visibility`, `category`, `city`, `experience_months`); M2M skill filtering with `distinct`; `select_related`/`prefetch_related` on all list/detail paths; query-count tests on hot endpoints; no candidate search without pagination; connection pooling (RDS Proxy or Django persistent connections) when ECS task count requires it; Celery concurrency sized per task CPU/memory.

Growth path (not MVP): read replica for reporting, full-text/trigram search, larger Celery worker pools, CloudFront in front of S3, ElastiCache caching of settings and search facets. None of these require schema changes that break the current design.

---

## 17. Testing strategy

| Layer | Scope | Examples |
|---|---|---|
| Unit | Validators, serializers, permission helpers, money/token formatting | invalid file type, negative token guard |
| Service/integration | All financial and state transitions | approval credits once; concurrent approval yields one credit; reject credits nothing; concurrent unlocks cannot overspend; insufficient balance deducts nothing |
| Authorization matrix | Parametrized role × endpoint tests | Subadmin without permission gets 403; Superadmin gets 200; employer cannot read another employer's data; pending employer blocked from discovery |
| Privacy | Serializer/response assertions | preview responses never contain email/phone/CV; full profile requires unlock; CV URL requires unlock |
| API contract | Status codes, error schema, pagination | stable machine-readable errors |
| E2E | Critical journeys with Playwright | employer registration → approval → search → unlock → download; employee CV upload → validation → review → save |
| Upload pipeline | Presigned intent, completion, validation, quarantine expiry | wrong MIME/size keys rejected; oversized object rejected; unvalidated proof cannot be approved |
| Infrastructure smoke | Docker Compose bring-up and production image boot | migrations apply; worker consumes a task; `/healthz` responds; settings fail fast on missing env |
| Non-functional | Query counts, upload limits, throttling smoke tests | |

- Financial tests run against PostgreSQL (`TransactionTestCase` with real threads) so row locking is actually exercised.
- Coverage expectation: ≥ 90% of financial/auth service code, ≥ 70% overall. Coverage is a signal, not the goal.
- No phase is complete until its tests run green and the permission matrix tests for new endpoints exist.

---

## 18. Deployment and operations

### 18.1 Local development (Docker Compose)

`docker-compose.yml` provides a reproducible environment:

| Service | Image / build | Purpose |
|---|---|---|
| `db` | PostgreSQL 16 | Database (same engine as production) |
| `redis` | Redis 7 | Celery broker and cache |
| `minio` | MinIO | S3-compatible private bucket for uploads |
| `api` | `server/Dockerfile` → Django runserver | API with live reload |
| `worker` | `server/Dockerfile` → Celery worker | Upload validation, CV parsing, cleanup |
| `beat` | `server/Dockerfile` → Celery beat | Scheduled cleanup/expiry tasks |
| `client` | `client/Dockerfile` → Vite dev server | SPA with proxy to `api` |

- A single `.env.example` documents local values; `.env` is gitignored.
- Seed command for categories, skills, a sample package, admin accounts, and clearly labelled demo users.
- The local stack is optional but recommended; `uv` + `npm` remain usable for fast iteration.
- CI uses the same images, so "works locally" and "works in the container" are the same claim.

### 18.2 Production topology

| Layer | Service | Notes |
|---|---|---|
| DNS / CDN / SPA | Vercel | `twodots.com`, `www` redirect, `/api/*` rewrite |
| Edge proxy | Vercel rewrites | Same-origin API, no CORS; size/time limits respected |
| Load balancer | AWS ALB | HTTPS termination, health checks, WAF optional |
| Compute | ECS Fargate services: `web`, `worker`, `beat` | Private subnets, no public IPs |
| Database | RDS PostgreSQL, Multi-AZ | Private subnets, automated backups, encryption |
| Broker/cache | ElastiCache Redis | Private subnets, TLS where supported |
| Object storage | S3 private bucket | Presigned upload/download, versioning, lifecycle |
| Secrets | AWS Secrets Manager | Injected into task definitions |
| Logs/metrics | CloudWatch | Log groups, alarms, dashboards |
| Registry | ECR | Immutable image tags per commit SHA |

Container commands:

- `web`: `gunicorn config.wsgi:application --bind 0.0.0.0:8000 --workers <n> --timeout <t>`
- `worker`: `celery -A config worker --loglevel=INFO --concurrency=<n>`
- `beat`: `celery -A config beat --loglevel=INFO`
- Migrations: a separate one-off ECS task running `python manage.py migrate --noinput` before the service update.

Networking and access:

- ALB is the only public backend entry point; ECS tasks accept traffic only from the ALB security group.
- RDS and Redis are reachable only from ECS security groups.
- S3 access from ECS uses a task IAM role scoped to the bucket/prefixes; no static keys.
- Vercel's rewrite adds a shared header checked by the API as defence in depth. Where the Vercel plan provides static egress IPs, the ALB security group allowlists them. Application authentication and CSRF remain the primary controls; the hostname is not treated as a secret (OQ-023).
- Health check: `/healthz` for the ALB; Celery health via worker heartbeat and CloudWatch alarms.

Auth across the rewrite (verify in Phase 1):

- The browser sees only `twodots.com`; the session cookie is set for `twodots.com`, `Secure`, `HttpOnly`, `SameSite=Lax`.
- The CSRF cookie is set for `twodots.com` and read by the SPA.
- `CSRF_TRUSTED_ORIGINS=https://twodots.com`; `USE_X_FORWARDED_HOST`; `SECURE_PROXY_SSL_HEADER` for the ALB.
- Vercel preview hosts are a different origin and must not share production cookies (OQ-022).
- If Vercel's rewrite cannot preserve the required cookie/CSRF behavior on the chosen plan, the approved fallback is a dedicated API subdomain with `SameSite=None; Secure` cookies and explicit CORS for `https://twodots.com` — a documented fallback, not the default.

### 18.3 CI/CD

Two independent, path-filtered pipelines:

**Client (Vercel)**

1. Pull request → preview deployment.
2. Merge to `main` with changes under `client/` → production deployment.
3. Build uses `VITE_*` public variables only; no AWS credentials.

**Server (GitHub Actions)**

1. On changes under `server/`: lint (ruff), format check (black), type/lint checks where configured, pytest suite with PostgreSQL and Redis services, `manage.py check`, `makemigrations --check`.
2. Build the Docker image, tag with the commit SHA, push to ECR.
3. Run the migration task.
4. Update the ECS `web`, `worker`, and `beat` services.
5. Production deploy is gated by a GitHub Environment requiring manual approval; no automatic production deployment.

Rules:

- AWS access uses GitHub OIDC federation with a scoped role; no long-lived keys.
- Images are immutable and deployable; rollback is a redeploy of the previous tag.
- Migrations must be backward compatible with the previous image for zero-downtime rollback.
- Failed health checks stop the deployment and trigger an alarm.

### 18.4 Operations

- **Backups:** RDS automated backups with point-in-time recovery; S3 versioning plus lifecycle rules. Nightly verification job; monthly restore drill.
- **Retention:** payment proofs, token ledger, unlock/download history, and audit logs retained at least 3 years unless policy changes (OQ-013).
- **Observability:** structured JSON logs with request id, route, status, duration, and actor id (no PII); CloudWatch alarms for ALB 5xx rate, target latency, ECS task restarts, RDS connections/storage, Redis evictions, Celery queue depth, and failed upload validations.
- **Capacity:** start with small ECS tasks and a burstable RDS instance; scale web tasks on CPU/request count and worker tasks on queue depth. Do not pre-provision for traffic that does not exist.
- **Cost guardrails:** one environment if staging is not funded; no Kubernetes, API Gateway, NAT-heavy multi-VPC design, or extra services without a concrete requirement.
- **Retention of deployment artifacts:** ECR lifecycle keeps recent images; old images expire.
- **No production deployment occurs without explicit approval** (AGENTS.md §2.2).

### 18.5 Migration discipline

- Every schema change is a migration reviewed for locking and data-loss risk.
- Destructive migrations require explicit approval and a backup.
- Data backfills are separate, idempotent, and logged.
- The custom `User` model and `AUTH_USER_MODEL` must be in place before the first migration; this is Phase 0 work.
- Migrations never depend on data that only exists in a developer database; seed data is a separate idempotent command.

---

## 19. Risks and mitigations

| Risk | Impact | Mitigation |
|---|---|---|
| Business decisions guessed (repeat unlock, expiry, resubmission) | Rework and financial disputes | Decision gates in the plan; schema supports options; services refuse undefined behavior |
| Token accounting bug | Financial loss and loss of trust | Ledger-first design, row locks, idempotency, reconciliation command, concurrency tests |
| Candidate data leakage | Privacy harm, legal exposure | Private storage, whitelist serializers, authorization tests, no public URLs |
| Pending employer treated as approved | Policy violation | Explicit status gate and authorization matrix tests |
| Configuration hardcoded | Wrong prices, broken history | Settings registry, snapshots, code review checklist |
| Scope creep (jobs, ATS, AI) | Delay | Documented non-goals and approval requirement |
| Thin team / knowledge concentration | Delivery risk | Documentation, tests, simple deployment, no unnecessary infrastructure |
| Vercel rewrite breaks sessions/CSRF | Users cannot authenticate through the proxy | Verified in Phase 1 with a real preview deployment; documented fallback to an API subdomain with cross-site cookies (OQ-023) |
| Vercel proxy limits on large or slow requests | Truncated uploads, gateway timeouts | Files use presigned S3; long work runs in Celery; endpoints reviewed against proxy limits (OQ-017) |
| Two-vendor operational complexity (Vercel + AWS) | Harder debugging and incident response | Request id propagated end to end; CloudWatch is the operational source of truth; deployment runbook |
| Public ALB reachable without Vercel | Bypass of the intended front door | Application auth/CSRF are primary; ALB allowlist or shared header where the plan allows (OQ-023) |
| Docs out of sync | Wrong implementation | Docs updated in the same change as behavior (AGENTS.md §16) |

---

## 20. Traceability

| Business area | Modules | Verification |
|---|---|---|
| BR-GEN, BR-PER | accounts, `permissions.py`, all views | Authorization matrix tests |
| BR-EMP, BR-FILE | employees, core storage | Upload validation and extraction tests |
| BR-ER, BR-PAY | employers, billing | Approval/rejection/idempotency tests |
| BR-SUB, BR-QR | billing, PlatformSetting | Snapshot and revision tests |
| BR-TOK, BR-REL | tokens | Ledger invariant and concurrency tests |
| BR-CAN, BR-UNL | discovery | Privacy serializers, balance checks, unlock tests |
| BR-CV | discovery, employees | Authorized download and history tests |
| BR-ADM, BR-AUD | audit, admin APIs | Audit coverage and permission tests |

Unresolved decisions that affect this architecture: `docs/OPEN_QUESTIONS.md`.
Implementation sequencing: `docs/IMPLEMENTATION_PLAN.md`.
