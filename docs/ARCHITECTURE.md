# Twodots — Technical Architecture

**Document:** `docs/ARCHITECTURE.md`  
**Project:** Twodots Recruitment & Talent Discovery Platform  
**Status:** Approved architecture baseline, reconciled through 2026-12-27  
**Companion documents:** `docs/PROJECT.md`, `docs/BUSINESS_RULES.md`, `docs/IMPLEMENTATION_PLAN.md`, `docs/OPEN_QUESTIONS.md`

---

## 0. How to read this document

This document describes the approved technical architecture and implementation constraints for Twodots.

### Decision statuses

- **Proposed** — recommended, awaiting explicit approval.
- **Approved** — accepted by the project owner; implementation must follow it.
- **Superseded** — replaced by a later decision.
- **Deferred** — intentionally postponed until its implementation phase.

A decision marked Approved describes an accepted architectural direction. It does not necessarily mean the functionality has already been implemented or deployed.

### Architecture history

- Baseline decisions D1–D20 were established on 2026-12-14.
- The commercial model was amended by D21–D27.
- ML-assisted CV extraction and categorisation were added by D28–D30.
- The production infrastructure decision was subsequently revised on 2026-12-26. The single-EC2 Docker Compose deployment supersedes the earlier ECS/Fargate architecture.
- Frontend implementation was deferred to the final implementation phase on 2026-12-27.

### Current architectural position

1. Django REST Framework is the backend.
2. React is the intended frontend, but implementation is deferred.
3. `client/` exists as a recreated empty shell.
4. Existing frontend infrastructure/configuration files are retained from previous implementations.
5. Docker Compose is used for local development and the selected single-EC2 production deployment.
6. Production uses AWS S3 for private file storage.
7. PostgreSQL and Redis run as Docker services on the EC2 instance.
8. Employers register directly, purchase candidate profiles through Razorpay, and receive backend-enforced access entitlements.
9. Employee CV extraction and categorisation use the approved ML-assisted workflow, with employee confirmation required.

The following distinctions must be maintained:

| Term | Meaning |
|---|---|
| Existing | A file or configuration is present in the repository. |
| Retained legacy artifact | An existing artifact from a previous implementation that requires review or validation. |
| Recreated shell | Directory exists, but application implementation is absent. |
| Deferred | Implementation is intentionally postponed. |
| Approved target | Architecture has been approved but may not yet be implemented. |
| Implemented | Functionality has actually been built and verified. |

`docs/PROJECT.md` and `docs/BUSINESS_RULES.md` remain authoritative for product requirements and business rules. Conflicts must be raised explicitly rather than silently resolved.

Unresolved product and technical decisions are tracked in `docs/OPEN_QUESTIONS.md`. Implementation sequencing is tracked in `docs/IMPLEMENTATION_PLAN.md`.

---

## 1. Architectural goals and constraints

### 1.1 Goals

1. Enforce financial and privacy invariants in the backend, not the UI.
2. Keep commercial configuration data-driven so administrators can manage categories and profile prices without code changes.
3. Preserve historical pricing, orders, payments, purchases, and audit records when configuration changes.
4. Keep the system understandable for a small team.
5. Maintain a simple deployment architecture without unnecessary managed services.
6. Make critical flows auditable and testable: checkout, Razorpay verification, webhook processing, entitlement creation, protected profile access, CV download, and permission changes.
7. Prevent duplicate payment fulfillment and protect candidate data after purchase.
8. Keep local development and production deployment sufficiently similar to reduce environment-specific failures.
9. Defer frontend implementation until the client approves the design.

### 1.2 Constraints

- Responsive web application for desktop and mobile browsers.
- Employer accounts are created directly, without a manual approval lifecycle.
- Registration email verification is required before an account becomes active.
- All payments use Razorpay.
- Checkout responses and webhooks are verified on the backend.
- Candidate profile prices come from approved category/subcategory configuration.
- The client never calculates authoritative prices or totals.
- CVs and candidate contact information are protected until a valid purchase entitlement exists.
- Subadmin access is permission-group based; Superadmin is not.
- CV files are PDF/DOCX.
- Upload limits are administrative settings.
- CV extraction and categorisation use the approved ML pipeline.
- Model outputs remain drafts until the employee reviews and confirms them.
- Production uses one EC2 instance running Docker Compose, with S3 for production file storage.
- Production deployment region: AWS `ap-south-1` (Mumbai), subject to the deployment configuration.
- The frontend is hosted on Vercel when its implementation phase begins.

### 1.3 Explicit non-goals

The following are outside the approved product scope:

- Job listings and job applications.
- ATS pipelines.
- Interview scheduling.
- AI-based candidate ranking or scoring.
- General-purpose career advice.
- Autonomous profile finalisation without employee confirmation.
- Manual QR payments.
- Payment screenshots.
- Administrator payment approval.
- Token wallets, token accounting, or token packages.
- ECS, EKS, Kubernetes, RDS, ElastiCache, and ALB in the selected initial production topology.
- Additional infrastructure without an identified operational requirement.

The approved ML-assisted extraction and categorisation workflow is in scope. Capabilities beyond that workflow are not.

---

## 2. Decision register

| ID | Decision | Choice | Status |
|---|---|---|---|
| D1 | Application shape | Django REST API + React SPA, one public origin | Approved |
| D2 | Authentication | Django sessions + CSRF, same-origin cookies | Approved |
| D3 | Authorization model | Role on custom `User` + Django permission groups; deny by default | Approved |
| D4 | Financial data model | Token wallet + token ledger | Superseded by D21–D23 |
| D5 | Approval atomicity | Atomic admin approval with credit idempotency | Superseded by D22/D24 |
| D6 | Historical purchase integrity | Snapshot at request submission | Superseded by D23 |
| D7 | Money representation | Integer paise only; no floats; no tokens | Approved as amended |
| D8 | Database | PostgreSQL 16+ in a Docker container; persistent production volume and backups | Approved |
| D9 | File handling | Private S3 storage in production; MinIO locally; presigned transfers | Approved |
| D10 | Configuration storage | Typed singleton `PlatformSetting` + append-only `SettingRevision` | Approved as amended |
| D11 | Candidate privacy | Serializer-level field whitelisting; purchase entitlement checked per request | Approved as amended |
| D12 | CV extraction | Basic parser draft-only output | Superseded by D28 |
| D13 | Background processing | Celery worker + Redis broker for upload validation, ML extraction/categorisation, notifications, and cleanup | Approved |
| D14 | Production deployment | Single AWS EC2 instance running Docker Compose; S3 for production file storage; Mumbai region | Approved; supersedes ECS topology |
| D15 | Containerisation | Dockerfiles for client and server; Compose for local and production deployment | Approved |
| D16 | Frontend hosting and routing | Vercel SPA; `/api/*` rewrite to the EC2 backend origin | Approved target |
| D17 | File transfer | Browser ↔ S3 presigned URLs; no large files through Vercel or Django | Approved |
| D18 | Secrets management | AWS-managed secure parameter/secret storage and EC2 IAM role; no secrets in images or repository | Approved |
| D19 | CI/CD | GitHub Actions for backend; Vercel configuration retained for future frontend activation | Approved |
| D20 | Operational baseline | CloudWatch, persistent volumes, encrypted EBS, S3 versioning/lifecycle, backups and recovery; no unnecessary managed infrastructure | Approved |
| D21 | Commercial model | Direct employer accounts; category/subcategory profile prices; cart checkout through Razorpay | Approved |
| D22 | Payment integrity | Server-created Razorpay orders; Checkout signature verification; raw-body webhook verification; idempotent fulfillment | Approved |
| D23 | Price and order history | Backend price resolution; cart price capture; immutable order-item snapshots | Approved |
| D24 | Employer onboarding | Registration without payment or administrator approval; account activates after email verification | Approved |
| D25 | Purchased access | Entitlement created only after verified successful payment; backend check on every protected request | Approved |
| D26 | Refunds and corrections | Manual, permission-gated, audited, ticket-linked workflow; no automatic money movement | Approved as direction; details pending |
| D27 | Razorpay secrets | `key_secret` and webhook secret server-only; public key may be exposed to browser | Approved |
| D28 | CV extraction and categorisation | Deterministic PDF/DOCX parsing plus self-hosted `sentence-transformers/all-MiniLM-L6-v2` constrained matching; draft-only output | Approved workflow; confidence/override details gated |
| D29 | Employee override | Employee may correct extracted details and change suggested category within active administrator-configured categories; changes audited | Approved |
| D30 | Confirmed category for pricing | Only employee-confirmed active category/subcategory resolves the profile price | Approved |

### 2.1 Supersession rules

- D4–D6 are historical decisions and must not be implemented.
- D12 is replaced by D28.
- D14's earlier ECS/Fargate/ALB/RDS/ElastiCache topology is superseded.
- D24 replaces employer onboarding involving payment proof or administrator approval.
- D21–D30 describe the current commercial and employee-classification model.

---

## 3. System context

### 3.1 Target architecture

The target application uses Vercel for the React frontend and one AWS EC2 instance for the backend application stack.

```text
                       Users / Browser
                    https://twodots.com
                              |
                              | HTTPS
                              v
                     +------------------+
                     |      Vercel      |
                     | React SPA / CDN  |
                     |                  |
                     | /api/* rewrite   |
                     +--------+---------+
                              |
                              | HTTPS
                              v
                 +---------------------------+
                 | AWS EC2 - ap-south-1      |
                 |                           |
                 | Caddy / Nginx reverse    |
                 | proxy                     |
                 +-------------+-------------+
                               |
                               v
                 +---------------------------+
                 | Docker Compose            |
                 |                           |
                 | +-----------------------+ |
                 | | Django + DRF          | |
                 | | Gunicorn              | |
                 | +-----------------------+ |
                 |                           |
                 | +-----------------------+ |
                 | | Celery Worker         | |
                 | +-----------------------+ |
                 |                           |
                 | +-----------------------+ |
                 | | Celery Beat           | |
                 | +-----------------------+ |
                 |                           |
                 | +-----------------------+ |
                 | | PostgreSQL            | |
                 | +-----------------------+ |
                 |                           |
                 | +-----------------------+ |
                 | | Redis                 | |
                 | +-----------------------+ |
                 +---------------------------+
                               |
                  +------------+------------+
                  |                         |
                  v                         v
           Persistent EBS               AWS S3
           Docker volumes               Private storage
           PostgreSQL data              CVs / ticket files
           Redis data                   Backups / exports
                  |
                  v
             AWS CloudWatch
             Logs / monitoring


 Browser -------- Razorpay Checkout --------> Razorpay

 Backend -------- Orders API ---------------> Razorpay

 Razorpay ------- Signed webhook -----------> Backend webhook endpoint

 Browser <------ Presigned upload/download -> S3
```

### 3.2 Request flow

- The browser accesses `twodots.com`.
- Vercel serves the React SPA after frontend implementation.
- Requests to `/api/*` are rewritten to the public HTTPS origin of the EC2 reverse proxy.
- The reverse proxy forwards API requests to the Django application container.
- Django communicates with PostgreSQL and Redis through the internal Docker network.
- Celery workers process background jobs.
- Large files move directly between the browser and private S3 using short-lived presigned URLs.
- Razorpay communicates with the backend through the Orders API and signed webhook endpoint.

### 3.3 Infrastructure boundaries

| Component | Responsibility |
|---|---|
| Vercel | Frontend hosting and CDN |
| EC2 | Backend application and supporting containers |
| Reverse proxy | HTTPS termination, routing, security headers, request forwarding |
| Django/DRF | Business logic, API, authentication, authorization |
| PostgreSQL | Persistent relational data |
| Redis | Celery broker and optional cache |
| Celery worker | Background processing |
| Celery beat | Scheduled tasks |
| S3 | Private file storage and backup artifacts |
| CloudWatch | Operational logs and monitoring |
| Razorpay | Payment processing |

The EC2 instance is the only public backend application entry point. PostgreSQL and Redis must never be publicly exposed.

### 3.4 Infrastructure constraints

- No ALB is used in the selected deployment.
- No ECS or Fargate services are used.
- No RDS database is used.
- No ElastiCache service is used.
- PostgreSQL and Redis are internal Docker services.
- S3 is external managed storage.
- Production containers communicate over a private Docker network.
- Persistent application data must not exist exclusively in a disposable container layer.
- The EC2 instance must use an IAM role rather than static AWS access keys.
- The backend origin must be protected against unauthorized direct access where practical.
- Vercel-to-EC2 traffic must use HTTPS.
- A shared origin-authentication header may be used as defence in depth; it is not a substitute for user authentication or authorization.

### 3.5 Domain and routing

| Domain / path | Destination |
|---|---|
| `twodots.com` | Vercel SPA |
| `www.twodots.com` | Redirect to `twodots.com` |
| `/login`, `/register/*`, `/dashboard`, `/employer/*`, `/admin/*` | Vercel SPA routes |
| `/api/*` | Vercel external rewrite to EC2 reverse proxy |
| `/api/v1/*` | Django REST API |
| `/api/v1/payments/razorpay/webhook` | CSRF-exempt, signature-verified webhook |
| `/healthz` | Backend infrastructure health endpoint |

`api-origin.twodots.com` is an infrastructure hostname and is not used directly by the SPA.

### 3.6 Proxy constraints and file strategy

| Traffic | Path | Rationale |
|---|---|---|
| Auth, CRUD, search, cart, checkout JSON | Vercel rewrite → EC2 reverse proxy | Small API requests |
| Razorpay Checkout | Browser → Razorpay | Provider-hosted payment UI |
| Razorpay webhook | Razorpay → EC2 backend | Signed server-to-server request |
| CV upload/download | Browser ↔ S3 presigned URL | Avoid proxy size/time limits |
| Long-running parsing | Celery worker | Never block an HTTP request |

---

## 4. Technology stack

| Layer | Choice | Notes |
|---|---|---|
| Server language | Python 3.12 | Existing environment |
| Web framework | Django 6.1.x | Existing scaffold; verify pinned release |
| API | Django REST Framework | Version must be compatible with Django |
| Database | PostgreSQL 16+ | Docker locally and on EC2 |
| DB driver | psycopg 3 | |
| Settings | django-environ | `.env` locally; secure environment injection in production |
| Task queue | Celery | Worker container |
| Broker/cache | Redis | Docker service locally and in production |
| Payments | Razorpay Orders API, Checkout, webhooks | Official Python SDK; version pinned at installation |
| File validation | python-magic, Pillow | Content sniffing and image validation |
| CV extraction | pdfplumber, python-docx | Deterministic document parsing |
| ML categorisation | sentence-transformers/all-MiniLM-L6-v2 | Self-hosted constrained matching |
| Object storage | AWS S3 production; MinIO local | Private buckets, presigned URLs |
| AWS SDK | boto3 | Server-side only |
| Password hashing | Django default | No custom password storage |
| Frontend | React 19.3 + TypeScript 7.0 + Vite 8.4 | Target stack; implementation deferred |
| Routing/state | React Router + TanStack Query | Added in frontend phase |
| Forms | react-hook-form + Zod | Client validation only; backend authoritative |
| Styling | Tailwind CSS + shared component layer | Final implementation decision must account for design prototype tokens |
| Design prototype | HTML/CSS/JS wireframes, `DESIGN_SYSTEM.md`, `SAAS_UI_POLICY.md` | Specification only |
| Lint/format | Ruff, Black, oxlint | Verify tooling compatibility |
| Testing | pytest, pytest-django, factory_boy, Playwright | Playwright added in frontend phase |
| App server | Gunicorn | Django container |
| Reverse proxy | Caddy or Nginx | EC2 HTTPS entry point; final configuration must be validated |
| Containers | Docker + Compose | Local and production |
| Frontend hosting | Vercel | Activated in final frontend phase |
| Backend hosting | AWS EC2 | Single-instance Docker Compose deployment |
| Storage | AWS S3 | Production CVs, attachments, and backup artifacts |
| Monitoring | CloudWatch | Logs and operational alerts |

### 4.1 Dependency policy

- Pin dependency versions.
- Verify framework compatibility before installation.
- Review dependency licenses.
- Avoid duplicate libraries.
- Do not install infrastructure dependencies without a concrete requirement.
- Keep ML dependencies in the production requirements file (`requirements.txt`) so deployment images include them.
- Do not load the ML model inside every web worker.
- Model loading and inference must be handled by a controlled worker lifecycle.
- Monitor model memory consumption against EC2 instance capacity.

---

## 5. Repository layout

### 5.1 Current repository

```text
twodots/
├── AGENTS.md
├── docs/
│   ├── PROJECT.md
│   ├── BUSINESS_RULES.md
│   ├── ARCHITECTURE.md
│   ├── IMPLEMENTATION_PLAN.md
│   ├── OPEN_QUESTIONS.md
│   └── design/
├── client/                       # Recreated empty frontend shell
│   ├── Dockerfile                # Retained from previous implementation
│   ├── .dockerignore             # Retained from previous implementation
│   ├── nginx.conf                # Retained from previous implementation
│   └── vercel.json               # Retained from previous implementation
├── server/
│   ├── Dockerfile
│   ├── .dockerignore
│   ├── requirements.txt              # Includes ML runtime deps
│   ├── requirements-dev.txt
│   ├── manage.py
│   ├── ruff.toml
│   ├── pytest.ini
│   ├── server/
│   │   ├── asgi.py
│   │   ├── celery.py
│   │   ├── urls.py
│   │   ├── wsgi.py
│   │   └── settings/
│   │       ├── base.py
│   │       ├── dev.py
│   │       ├── prod.py
│   │       └── test.py
│   └── apps/
│       ├── core/
│       ├── accounts/
│       ├── employees/
│       ├── employers/
│       ├── catalog/
│       ├── pricing/
│       ├── discovery/
│       ├── payments/
│       ├── tickets/
│       └── audit/
├── docker-compose.yml
└── .env.example
```

The directory names above describe the repository's target organization. They must not be interpreted as proof that every listed application or frontend feature has been implemented.

### 5.2 Future frontend structure

The following is the intended structure when frontend implementation begins. These application directories are planned, not a claim about the current shell.

```text
client/
├── Dockerfile
├── .dockerignore
├── nginx.conf
├── vercel.json
├── package.json
├── package-lock.json
├── vite.config.ts
├── tsconfig.json
└── src/
    ├── app/
    │   ├── providers/
    │   ├── router/
    │   └── layouts/
    ├── api/
    ├── features/
    │   ├── auth/
    │   ├── employee/
    │   ├── employer/
    │   ├── catalog/
    │   ├── cart/
    │   ├── checkout/
    │   ├── admin/
    │   └── discovery/
    ├── components/
    ├── lib/
    └── routes/
```

### 5.3 Backend application responsibilities

| App | Responsibility |
|---|---|
| `core` | Base models, validators, storage, settings, shared helpers |
| `accounts` | Custom User, authentication, OTP, groups, Subadmins |
| `employees` | Employee profiles, CVs, experience, education, extraction |
| `employers` | Employer profiles and account-specific data |
| `catalog` | Categories, subcategories, skills |
| `pricing` | Category/subcategory profile prices |
| `discovery` | Candidate search, previews, cart, purchase entitlements |
| `payments` | Orders, Razorpay payments, webhook events, refunds |
| `tickets` | Support and refund ticket workflow |
| `audit` | AuditLog and audit read APIs |

### 5.4 Engineering rules

- Multi-step business operations live in `services.py`.
- Views and Celery tasks call service functions rather than implementing business transactions independently.
- Cross-app writes go through the owning app's service functions.
- Shared primitives live in `core`.
- Every financial mutation must have a defined transaction boundary.
- External API calls must not be performed while holding unnecessary database locks.
- Celery tasks must be idempotent.
- The same business operation must not be implemented independently in an API view and a webhook handler.
- Shared service functions must enforce authorization and ownership invariants.

### 5.5 Container and configuration status

- `server/Dockerfile` is the backend application image.
- The backend image supports API, worker, and beat execution through different Compose commands.
- `client/Dockerfile`, `.dockerignore`, `nginx.conf`, and `vercel.json` are retained artifacts from previous implementations.
- Existing client configuration must be reviewed and validated before frontend activation.
- The current frontend is not an operational React application.
- The Compose frontend service is excluded from the active development stack.
- Every build context must exclude `.env`, local virtual environments, databases, caches, and unnecessary development artifacts.

### 5.6 Implementation snapshot

The following reflects the verified implementation state of the repository. All 12 Django apps are fully implemented with models, views, serializers, services, migrations, and URL wiring into `api/v1/`.

- `core`, `accounts`, `catalog`, `pricing`, `employees`, `employers`, `discovery`, `payments`, `tickets`, `audit`, `admin_dashboard` — all 12 apps are fully implemented with models, views, serializers, services, migrations, and tests.
- `discovery` and `payments` are fully implemented with models, views, serializers, services, and URLs — not empty directories.
- `tickets` and `audit` are fully implemented — not absent.
- Application service layers, serializers, views, migrations, and a 467-test suite are implemented across all apps.
- Migrations exist for all apps (payments 0007, discovery 0005, employees 0010, core 0005/0006; test DB applies them).
- Django system check PASS; `makemigrations --check --dry-run` PASS; ruff PASS; 467 tests passing (0 failed).
- All working-tree changes are uncommitted — no commits or pushes exist.

The frontend status is:

- Frontend is substantially implemented (118 source files, React 19 + TypeScript + Vite, 52+ pages).
- Phase 9 gate G9 applies for production deployment — client design approval is required before production deployment.
- Existing `client/` infrastructure/configuration files are retained and must be reviewed before frontend activation.

### 5.7 URL route inventory (~60+ endpoints)

Base path: `/api/v1`. Full detail is in Section 11.3.

| App | Endpoints (Method + Path) |
|---|---|
| `accounts` / auth | `POST /auth/register/employee`, `POST /auth/register/employer`, `POST /auth/login`, `POST /auth/logout`, `POST /auth/password-reset/request`, `POST /auth/password-reset/confirm`, `POST /auth/otp/verify`, `GET/PATCH /auth/me`, `GET/PATCH /auth/me/profile`, `GET /auth/me/export-csv`, `POST /auth/me/deletion-request`, `GET /auth/me/deletion-status`, `POST /auth/me/deletion-request/cancel` |
| `employees` | `GET/PATCH /employee/profile`, `GET/PUT /employee/experience`, `GET/PUT /employee/education`, `POST /employee/cv/upload-intent`, `POST /employee/cv/upload-intent/{id}/complete`, `GET /employee/cv/{id}/extraction`, `POST /employee/cv/{id}/confirm`, `GET /employee/cv`, `PATCH /employee/preferences`, `GET /employee/dashboard` |
| `catalog` | `GET /catalog/categories`, `GET /catalog/skills` |
| `pricing` | `GET /pricing/profile/{employee_id}` |
| `discovery` / cart | `GET /cart`, `POST /cart/items`, `DELETE /cart/items/{id}`, `GET /candidates`, `GET /candidates/{id}/preview`, `GET /candidates/{id}`, `POST /candidates/{id}/cv/download`, `GET /employer/purchases`, `GET /employer/downloads` |
| `checkout` / `payments` | `POST /checkout/orders`, `GET /employer/orders`, `GET /employer/orders/{id}`, `POST /payments/razorpay/verify`, `POST /payments/razorpay/webhook`, `GET /employer/payments` |
| `tickets` | `POST /tickets`, `GET /tickets/mine`, `GET /tickets/mine/{id}`, `POST /tickets/mine/{id}/messages`, `GET /admin/tickets`, `GET/PATCH /admin/tickets/{id}`, `POST /admin/tickets/{id}/messages` |
| `admin_dashboard` / admin | `GET /admin/users`, `GET /admin/users/{id}`, `PATCH /admin/users/{id}`, `PATCH /admin/users/{id}/ban`, `PATCH /admin/users/{id}/reactivate`, `GET /admin/users/{id}/export-csv`, `POST /admin/users/{id}/deletion-request`, `POST /admin/subadmins/invite`, `POST /admin/subadmins/invite/verify`, `GET /admin/categories`, `CRUD /admin/skills`, `CRUD /admin/profile-prices`, `GET /admin/orders`, `GET /admin/payments`, `GET /admin/purchases`, `GET /admin/downloads`, `POST /admin/refunds`, `GET /admin/employers`, `GET /admin/employees`, `CRUD /admin/groups`, `CRUD /admin/subadmins`, `GET /admin/audit-logs` |
| Infrastructure | `GET /healthz` |

---

## 6. Data model

All models use `BigAutoField` primary keys, timezone-aware timestamps, and explicit `on_delete` behavior.

Financial, audit, and purchase history rows are never hard-deleted through normal application workflows.

### 6.1 Accounts

**`accounts.User`**

Custom user model created before the first migration.

| Field | Type | Rules |
|---|---|---|
| `email` | EmailField | Unique, `USERNAME_FIELD`, normalized to lowercase |
| `password` | CharField | Django hashing only |
| `full_name` | CharField(150) | |
| `phone` | CharField(20) | Validated, not unique |
| `role` | CharField choices | `employee`, `employer`, `subadmin`, `superadmin` |
| `is_active` | Boolean | Account status gate |
| `is_staff`, `is_superuser` | Boolean | Django admin access |
| `date_joined`, `last_login` | DateTime | |

Invariants:

- `role=superadmin` bypasses permission-group checks.
- Employer accounts have no approval state.
- Email is the login identifier.
- Only central permission-catalogue codenames may be assigned to groups through the application.
- Registration accounts remain inactive until successful email verification.
- Employer accounts become active after verification, without administrator approval.

**`accounts.SubadminProfile`**

Optional metadata:

- `user`: OneToOne(User), `on_delete=PROTECT`.
- `created_by`.
- `notes`.
- Creation/update timestamps as appropriate.

**`accounts.EmailOTP`**

Single-use, time-limited email verification token.

| Field | Type | Rules |
|---|---|---|
| `email` | EmailField | Indexed |
| `purpose` | CharField choices | `registration`, `password_reset`, `account_deletion` |
| `otp_hash` | CharField | SHA-256 hash; plaintext OTP never stored |
| `attempts` | PositiveSmallInteger | Incremented on verification |
| `max_attempts` | PositiveSmallInteger | 5 |
| `expires_at` | DateTime | 10-minute TTL |
| `used_at` | DateTime, null | Single-use marker |
| `created_at` | DateTime | |

Rules:

- Generate a six-digit numeric OTP server-side.
- Store only its hash.
- `create_email_otp()` invalidates prior unused OTPs for the same email and purpose.
- Concurrent issuance and verification must use appropriate transaction locking.
- `verify_email_otp()` returns the same generic failure response for missing, wrong, expired, used, or exhausted OTPs.
- Every failed verification increments attempts where an OTP record exists.
- OTPs cannot be reused.
- Password-reset verification and password change must occur in one transaction.
- Audit records must never contain plaintext OTP values.
- Delivery failure logs contain email and purpose only.

### 6.2 Employees

**`employees.EmployeeProfile`**

| Field | Type | Rules |
|---|---|---|
| `user` | OneToOne(User) | Role must be `employee` |
| `headline`, `summary` | Text | |
| `city`, `country` | CharField | Search fields |
| `experience_months` | PositiveInteger | |
| `expected_salary_paise` | PositiveBigInteger, null | Integer currency |
| `category` | FK(Subcategory, null) | Employee-confirmed classification |
| `category_source` | CharField | `ml_suggested`, `employee_override`, `admin_override`, `unclassified` |
| `category_confidence` | Decimal/JSON, null | Metadata only |
| `ml_model_version` | CharField, null | |
| `category_assigned_at` | DateTime, null | Confirmation timestamp |
| `skills` | M2M(Skill) | Search/filter context |
| `job_status` | CharField | `looking`, `open_to_better`, `not_looking` |
| `visibility` | CharField | Per OBR-018 |
| `completion_percent` | PositiveSmallInteger | Computed |
| `created_at`, `updated_at` | DateTime | |

`is_discoverable` is a server-side query predicate. It is never accepted from the client.

The approved workflow is:

1. CV uploaded.
2. Supported fields extracted.
3. Category/subcategory suggested from the active administrator-configured list.
4. Employee reviews and corrects the draft.
5. Employee confirms the final details and category.
6. The confirmed category becomes eligible for pricing and discovery.

Unconfirmed suggestions are never used for pricing or discovery eligibility.

**`employees.Experience`** and **`employees.Education`**

Structured profile rows owned by an EmployeeProfile.

**`employees.EmployeeCV`**

| Field | Type | Rules |
|---|---|---|
| `employee` | FK(EmployeeProfile) | |
| `upload_intent` | OneToOne(UploadIntent) | Validated upload |
| `storage_key` | CharField unique | Private S3 key |
| `original_filename` | CharField | Sanitized display value |
| `mime_type` | CharField | Validated MIME |
| `size_bytes` | PositiveBigInteger | |
| `sha256` | CharField | Content hash |
| `version` | PositiveInteger | Monotonic per employee |
| `is_current` | Boolean | Exactly one current CV |
| `kind` | CharField | `uploaded` source or `generated` employer-deliverable profile CV |
| `generation_status` | CharField | Generated CV lifecycle; only `ready` versions may be served |
| `source_cv`, `profile_version` | FK/version | Provenance for a generated profile CV |
| `extraction_status` | CharField | `queued`, `processing`, `extracted`, `failed`, `confirmed` |
| `extracted_data` | JSONField | Draft only |
| `suggested_category` | FK(Subcategory, null) | Unconfirmed ML suggestion |
| `ml_model_version`, `ml_confidence` | Metadata | No full CV contents in logs |
| `uploaded_at` | DateTime | |

After successful purchase, only the latest current generated profile CV with `generation_status=ready` is served. Uploaded source CVs remain private processing material. Download records identify the exact generated CV version.

### 6.3 Employers

**`employers.EmployerProfile`**

Created as part of registration.

Fields:

- `user`: OneToOne(User).
- `company_name`.
- `contact_person`.
- `email`.
- `phone`.
- `address`.
- `website`.
- `industry`.
- `description`.
- `created_at`.
- `updated_at`.

No employer application, approval state, payment document, QR proof, or reviewer field exists.

The associated User becomes active after successful registration OTP verification.

### 6.4 Catalogue and pricing

**`catalog.Category`**, **`catalog.Subcategory`**, **`catalog.Skill`**

Fields:

- `name`.
- `slug`.
- `is_active`.
- ordering fields.

`Subcategory.category` is a foreign key. Referenced catalogue rows are deactivated rather than destructively deleted.

**`pricing.ProfilePrice`**

| Field | Type | Rules |
|---|---|---|
| `scope_type` | CharField | `category` or `subcategory` |
| `category` | FK(Category, null) | Required for category scope |
| `subcategory` | FK(Subcategory, null) | Required for subcategory scope |
| `price_paise` | PositiveBigInteger | Integer paise |
| `currency` | CharField | Fixed `INR` |
| `effective_from` | DateTime | |
| `is_active` | Boolean | Active prices resolve for new carts |
| `version` | PositiveInteger | Increments per scope |
| `changed_by` | FK(User, null) | |
| `created_at` | DateTime | |

Invariants:

- Only Superadmin or permitted Subadmins (`manage_profile_prices`) may write prices.
- Published price rows are immutable.
- Corrections create new versions.
- Subcategory price overrides active category fallback price.
- No profile-specific manual price override exists.
- Profiles without an active resolvable price cannot be added to a cart.
- Price resolution uses the employee-confirmed active category/subcategory.
- A price version used in an order is preserved through immutable snapshots.

Phase 0 FK corrections:

- `Subcategory.category` is nullable.
- Deleting a Category through the permitted catalogue workflow deactivates affected Subcategories and severs the relationship where required.
- `ProfilePrice.category` and `ProfilePrice.subcategory` use `PROTECT`.
- `SubadminProfile.user`, `EmployeeProfile.user`, and `EmployerProfile.user` use `PROTECT`.
- DB constraints enforce price scope, price/currency, and employee salary invariants.

Full remediation details: `docs/ENGINEERING_CONTEXT.md` §8.

### 6.5 Cart

**`discovery.Cart`**

- `employer`: OneToOne(User).
- `updated_at`.

**`discovery.CartItem`**

| Field | Type | Rules |
|---|---|---|
| `cart` | FK(Cart, PROTECT) | |
| `employee` | FK(EmployeeProfile, PROTECT) | Unique per cart |
| `profile_price` | FK(ProfilePrice, PROTECT) | Price version at add time |
| `unit_price_paise` | PositiveBigInteger | Price snapshot |
| `currency` | CharField | `INR` |
| `added_at` | DateTime | |

Cart prices are revalidated at checkout.

If the authoritative price changes, the checkout request returns a price-change conflict. The employer must explicitly confirm the updated amount before a new order is created.

### 6.6 Orders and payments

**`payments.Order`**

| Field | Type | Rules |
|---|---|---|
| `employer` | FK(User, PROTECT) | Owner |
| `number` | CharField unique | Human-readable order number |
| `status` | CharField | `pending_payment`, `paid`, `failed`, `cancelled`, `refunded` |
| `total_paise` | PositiveBigInteger | Immutable total |
| `currency` | CharField | `INR` |
| `idempotency_key` | CharField | Client-generated request key |
| `razorpay_order_id` | CharField unique, null | Provider order ID |
| `created_at`, `updated_at` | DateTime | |

**Idempotency constraint:** enforce uniqueness on `(employer, idempotency_key)`, not globally on `idempotency_key`.

All idempotency-key lookups must be scoped to the authenticated employer. A request from one employer must never retrieve or disclose another employer's order.

**`payments.OrderItem`**

Fields:

- `order`: FK(Order, PROTECT).
- `employee`: FK(EmployeeProfile, PROTECT).
- `profile_price`: FK(ProfilePrice, PROTECT, null).
- `category_label`.
- `subcategory_label`.
- `price_version`.
- `unit_price_paise`.
- `currency`.

Order items are immutable after creation.

**`payments.Payment`**

| Field | Type | Rules |
|---|---|---|
| `order` | OneToOne(Order, PROTECT) | |
| `razorpay_order_id` | CharField unique | |
| `razorpay_payment_id` | CharField unique, null | |
| `razorpay_signature` | CharField, blank | Verification evidence |
| `amount_paise`, `currency` | Fields | Must match order |
| `status` | CharField | `created`, `confirmed`, `failed`, `refunded` |
| `verified_at` | DateTime, null | |
| `created_at`, `updated_at` | DateTime | |

**`payments.WebhookEvent`**

Fields:

- `event_id` unique.
- `event_type`.
- `payload_hash`.
- `signature_verified_at`.
- `processing_status`.
- `error_code`.
- timestamps.

Raw payloads are not retained unless a documented reconciliation requirement justifies it.

**`payments.RefundRecord`**

Fields:

- `payment`: FK(Payment, PROTECT).
- `order`: FK(Order, PROTECT).
- `ticket`: FK(Ticket, null).
- `razorpay_refund_id`: unique when present.
- `amount_paise`.
- `status`.
- `reason`.
- `initiated_by`.
- timestamps.

Created only through the approved manual refund workflow.

### 6.7 Purchase entitlements

**`discovery.PurchaseEntitlement`**

| Field | Type | Rules |
|---|---|---|
| `employer` | FK(User, PROTECT) | |
| `employee` | FK(EmployeeProfile, PROTECT) | |
| `order_item` | OneToOne(OrderItem, PROTECT) | One entitlement per paid item |
| `payment` | FK(Payment, PROTECT) | |
| `price_paise` | PositiveBigInteger | Historical snapshot |
| `status` | CharField | `active`, `refunded` |
| `created_at` | DateTime | |

Invariants:

- Unique `(employer, employee)` enforces one lifetime purchase per employer-candidate pair.
- Unique `order_item` prevents duplicate fulfillment.
- The redundant three-column uniqueness constraint is unnecessary.
- Entitlement creation is permitted only after verified successful payment.
- Every protected request checks the current entitlement state.
- Refund-related entitlement changes follow the approved refund policy and cannot be inferred from a ticket status alone.

### 6.8 Platform configuration

**`core.PlatformSetting`**

Typed singleton for approved non-secret settings:

- `cv_max_size_bytes`.
- `ticket_attachment_max_size_bytes`.
- `allowed_cv_types`.
- `support_email`.
- Other approved platform settings.

No QR image, payment instructions, hardcoded profile price, or Razorpay secret is stored here.

**`core.SettingRevision`**

Append-only configuration snapshot:

- Setting snapshot.
- `changed_by`.
- `changed_at`.
- `change_reason`.

### 6.9 Tickets

**`tickets.Ticket`**

- Owner.
- Category: `refund`, `cancellation`, `account_update`, `bug`, `complaint`, `support`, `other`.
- Subject.
- Description.
- Status.
- Priority.
- Assignee.
- Optional related order/payment.
- Timestamps.

**`tickets.TicketMessage`**

Append-only messages with `is_internal` for staff-only notes.

**`tickets.TicketAttachment`**

Private validated upload.

**`tickets.TicketEvent`**

Records status, assignment, and priority changes with actor and timestamp.

Refund/cancellation resolution does not automatically move money or change entitlements. It links to an approved `RefundRecord`.

### 6.10 Audit

**`audit.AuditLog`**

Fields:

- `actor` (nullable for system/webhook).
- `action_code`.
- `target_type`.
- `target_id`.
- `metadata` JSON.
- `ip_hash`.
- `user_agent`.
- `created_at`.

Action codes include:

- `employer.registered`.
- `account.activated`.
- `email_otp.failed`.
- `user.banned`.
- `user.reactivated`.
- `user.deletion_requested`.
- `user.deletion_scheduled`.
- `user.deletion_cancelled`.
- `user.deleted`.
- `price.updated`.
- `cart.checkout_started`.
- `order.created`.
- `razorpay.order_created`.
- `payment.signature_verified`.
- `payment.webhook_verified`.
- `payment.confirmed`.
- `payment.failed`.
- `purchase.entitlement_created`.
- `candidate.profile_viewed`.
- `cv.downloaded`.
- `refund.recorded`.
- `ticket.updated`.
- `permission_group.updated`.
- `account.deactivated`.

Audit metadata must never contain secrets, plaintext OTPs, CV contents, protected contact information, passwords, or session identifiers.

### 6.11 Upload intents

**`core.UploadIntent`**

Fields:

- `user`.
- `purpose`: `employee_cv`, `ticket_attachment`.
- Server-generated `object_key`.
- Expected MIME type.
- Maximum size.
- Status.
- Validated key.
- Hash/size/MIME metadata.
- Expiry.
- Timestamps.

Objects initially land in `quarantine/`.

Celery validates and copies valid objects into their final storage prefixes. Unvalidated objects expire through storage lifecycle rules.

No payment-proof or QR-upload purpose exists.

---

## 7. Authorization model

### 7.1 Roles

| Role | Authentication | Authorization |
|---|---|---|
| Employee | Own account | Own profile, CV, preferences, discovery participation |
| Employer | Own active account | Own profile, cart, orders, payments, entitlements, downloads |
| Subadmin | Own account | Union of permissions from assigned groups |
| Superadmin | Own account | All assignable permissions through role-based bypass |

### 7.2 Permission catalogue

Permissions are declared through model `Meta.permissions` and registered centrally in `apps/core/permissions.py`.

Only the following 23 assignable codenames may be assigned to Subadmin groups through the application.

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
| `manage_users` | Manage user accounts | accounts |
| `view_users` | View user records | accounts |
| `export_user_data` | Export user data as CSV | accounts |
| `request_user_deletion` | Request deletion of user accounts | accounts |
| `view_audit_logs` | View audit history | audit |
| `view_tickets` | View all staff tickets | tickets |
| `manage_tickets` | Reply/update/assign/resolve tickets | tickets |
| `assign_tickets` | Assign tickets to staff | tickets |
| `view_ticket_internal_notes` | View/add internal staff notes | tickets |

Authenticated-user ticket capabilities are ownership-scoped and are not assigned through Subadmin groups.

| Capability | Grants | Enforcement |
|---|---|---|
| `create_ticket` | Create support ticket | IsAuthenticated; owner derived from request.user |
| `view_own_tickets` | List/open own tickets | Ownership filter on every query |

Self-account capabilities are similarly ownership-scoped and are not assignable Subadmin permissions.

### 7.3 Permission rules

- Superadmin implicitly holds all assignable codenames.
- Only the assignable catalogue codenames above can be attached to Subadmin groups.
- Group/permission assignment requires the requested permissions to be a subset of the actor's effective permissions.
- Every mutation is checked at API and service boundaries.
- Object ownership is derived from `request.user`.
- Client-supplied employer IDs and actor IDs are ignored for ownership decisions.
- Subadmins have no implicit access to configuration, financial records, or audit data.

### 7.4 Enforcement pattern

```python
# API boundary
class CreateCheckoutOrderView(APIView):
    permission_classes = [IsAuthenticated, IsEmployer]


# Service boundary
def create_checkout_order(*, employer, idempotency_key):
    if employer.role != "employer" or not employer.is_active:
        raise PermissionDenied

    # All order/idempotency queries must be employer-scoped.
```

Object-level checks:

- Employee rows: `obj.user_id == request.user.id`.
- Employer rows: filter by `employer=request.user`.
- Cart/order/payment/entitlement: owner must be authenticated employer.
- Protected candidate data: active entitlement for `(employer, employee)` required.
- Subadmin data access: explicitly granted permission required.

### 7.5 User management

| Actor | Permission basis | Scope |
|---|---|---|
| Superadmin | Role-based bypass | All users, with self-protection |
| Subadmin | Assigned permission groups | Only granted permissions |
| Employee / Employer | Authenticated ownership | Own account only |

Invariants:

- Deny by default.
- Superadmin cannot ban, deactivate, export, or delete itself.
- Subadmin cannot escalate its own permissions.
- Subadmin cannot assign permissions it does not hold.
- User IDs supplied by clients never establish ownership.
- Every mutation is audited.
- Financial and audit history must not be destroyed through user deletion.
- User deactivation is preferred over destructive deletion where historical references exist.

---

## 8. Core service flows

### 8.1 Employer registration

```text
POST /api/v1/auth/register/employer

  atomic:
    validate registration data
    create User(role=employer, is_active=False)
    hash password using Django
    create EmployerProfile
    create_email_otp(email, purpose=registration)
    send verification email

  return 200:
    generic verification message

POST /api/v1/auth/otp/verify

  verify registration OTP
  atomic:
    mark OTP used
    activate employer account
    audit account.activated

  return 200
```

The employer becomes active after successful email verification.

There is no payment step, QR code, proof upload, manual review, or administrator approval.

### 8.2 Employee registration

```text
POST /api/v1/auth/register/employee

  atomic:
    validate registration data
    create User(role=employee, is_active=False)
    hash password
    create EmployeeProfile shell
    create_email_otp(email, purpose=registration)
    send verification email

  return 200:
    generic verification message

POST /api/v1/auth/otp/verify

  verify registration OTP
  atomic:
    mark OTP used
    activate employee account
    audit account.activated
```

### 8.3 CV extraction, categorisation, and cart

```text
Employee uploads CV
  -> upload intent
  -> direct S3 upload
  -> server validates uploaded file
  -> Celery extracts supported fields
  -> ML pipeline suggests category/subcategory
  -> stores draft result on EmployeeCV

Employee reviews draft
  -> corrects extracted fields
  -> may change category within active configured categories
  -> confirms final data

Confirmation:
  -> writes confirmed EmployeeProfile fields
  -> writes category_source
  -> stores model/version/confidence metadata
  -> records confirmation timestamp
  -> audits changes

Pricing:
  -> resolves active ProfilePrice
  -> subcategory price takes precedence
  -> category fallback applies where allowed
```

Cart addition:

```text
POST /api/v1/cart/items { employee_id }

  require active employer
  require discoverable employee
  require confirmed active category
  require resolvable active price
  reject existing lifetime entitlement

  create or return CartItem
  store price snapshot and price version
```

No administrator approval is part of employee confirmation.

### 8.4 Checkout and order creation

```text
POST /api/v1/checkout/orders
Header: Idempotency-Key

  require active employer

  atomic:
    acquire/lock employer's cart
    validate idempotency key within employer scope

    if matching existing order:
      return that employer's existing order

    revalidate cart items
    verify employees remain discoverable
    verify confirmed active categories
    resolve current authoritative prices

    if price changed:
      return 409 PriceChanged
      create no order

    if already entitled:
      return 409 AlreadyPurchased

    calculate total in integer paise
    create Order(status=pending_payment)
    create immutable OrderItems
    create Payment(status=created)

  create Razorpay order outside DB transaction
  persist Razorpay order ID
  return:
    order_id
    razorpay_order_id
    key_id
    amount_paise
    currency
```

Important invariants:

- Idempotency lookup is always scoped to the authenticated employer.
- An idempotency key belonging to another employer must never reveal an order.
- A duplicate request with the same employer and key must not create another order.
- Provider failures leave an identifiable pending order that can be safely reconciled/retried.
- External provider calls must not hold database transactions open unnecessarily.
- Razorpay order creation retries must reconcile the existing internal order and any provider order already created.
- A new checkout key is required when the cart changes or the user explicitly retries a changed-price checkout.

### 8.5 Razorpay verification and fulfillment

Checkout verification:

```text
POST /api/v1/payments/razorpay/verify

  require authenticated employer
  verify response signature using configured key_secret

  call shared payment fulfillment service
```

Webhook:

```text
POST /api/v1/payments/razorpay/webhook

  read raw request body
  verify HMAC using webhook_secret
  identify provider event
  insert WebhookEvent using unique event ID
  dispatch idempotent event handler
```

Shared fulfillment service:

```text
transaction.atomic():
  lock Order and Payment
  verify employer/order/provider association
  verify amount and currency
  verify permitted payment state transition

  if already fulfilled:
    return current state

  mark payment confirmed
  create one entitlement per eligible OrderItem
  mark order paid
  write audit records
```

Rules:

- Client-reported success is never trusted without signature verification.
- Webhook signatures are verified against the raw body.
- Duplicate events never repeat fulfillment.
- Checkout verification and webhook processing must call the same state-transition/fulfillment service.
- Concurrent callback and webhook processing must result in one fulfillment.
- Provider event IDs and payment IDs are unique.
- Amount, currency, and provider order association must match the internal order.
- Capture/confirmation follows the approved Razorpay capture model: `payment.captured` for auto-capture and `payment.authorized` for manual capture; either verified event establishes the successful paid state and drives fulfillment. `failed` is terminal; late-authorized payments require manual re-verification via the Razorpay dashboard and are not auto-fulfilled.
- Capture semantics are fixed by this architecture; no implementation may guess them.

### 8.6 Protected profile and CV download

```text
GET /api/v1/candidates/{id}

  require active entitlement for employer + employee
  return full profile serializer

POST /api/v1/candidates/{id}/cv/download

  require active entitlement

  atomic:
    determine latest current READY generated EmployeeCV
    create CVDownload record
    identify exact CV version
    audit cv.downloaded

  return short-lived presigned GET URL
```

Authorization is checked on every protected request.

Object keys are opaque. Knowing a storage key is never sufficient for access.

Search and preview endpoints use separate whitelist serializers.

### 8.7 CV upload and extraction

```text
POST /api/v1/employee/cv/upload-intent

  create UploadIntent
  return presigned upload details

Browser -> S3 direct upload

POST /api/v1/employee/cv/upload-intent/{id}/complete

  verify ownership
  enqueue upload validation

Celery:
  validate_upload
  inspect size and actual file type
  inspect document structure
  copy valid file to final prefix
  create EmployeeCV(version + 1, is_current=True)

Celery:
  ml_extract_and_categorise
  parse supported fields
  run constrained category matching
  store extracted_data
  store suggested_category
  store model/version/confidence metadata

Employee:
  review draft
  correct details/category
  confirm final data
```

Failure handling:

- ML failure does not destroy the uploaded CV.
- Low confidence does not silently select a final category.
- Employee may fill fields and select a category manually.
- Model outputs are never auto-applied.
- No external paid model API is used without approval.

### 8.8 OTP and password reset

Registration:

```text
POST /api/v1/auth/register/{employee|employer}

  create inactive user
  create profile shell
  issue registration OTP
  send OTP
```

Verification:

```text
POST /api/v1/auth/otp/verify

  verify registration OTP
  activate account
  mark OTP used
  audit activation
```

Password reset:

```text
POST /api/v1/auth/password-reset/request

  issue password_reset OTP
  send OTP if account exists
  return generic response regardless of account existence

POST /api/v1/auth/password-reset/confirm

  transaction.atomic():
    verify password_reset OTP
    lock relevant OTP/user rows
    validate new password and confirmation
    set_password()
    mark OTP used
```

Rules:

- Password-reset request must not reveal account existence.
- Registration and password-reset OTPs have separate purposes.
- OTPs are single-use and attempt-limited.
- OTP delivery failure must not expose the OTP in logs.
- Password change and OTP consumption are atomic.
- A failed password write must not consume the OTP.

### 8.9 Admin user management

```text
GET    /api/v1/admin/users
  view_users
  role filter + search

GET    /api/v1/admin/users/{id}
  view_users

PATCH  /api/v1/admin/users/{id}
  manage_users

PATCH  /api/v1/admin/users/{id}/ban
  manage_users
  audit user.banned

PATCH  /api/v1/admin/users/{id}/reactivate
  manage_users
  audit user.reactivated

GET    /api/v1/admin/users/{id}/export-csv
  export_user_data
  audit user.exported

POST   /api/v1/admin/users/{id}/deletion-request
  request_user_deletion
  pending-only
  audit user.deletion_requested

POST   /api/v1/admin/subadmins/invite
  manage_subadmins

POST   /api/v1/admin/subadmins/invite/verify
  manage_subadmins
```

Subadmin invitations must use a purpose-specific, single-use invitation flow. Registration/password-reset OTPs must not be repurposed for invitations.

### 8.10 Self-service account management

```text
GET/PATCH  /api/v1/auth/me/profile
  own account only

GET        /api/v1/auth/me/export-csv
  own data export

POST       /api/v1/auth/me/deletion-request
  own deletion request

POST       /api/v1/auth/otp/verify
  purpose=account_deletion

GET        /api/v1/auth/me/deletion-status
  deletion status

POST       /api/v1/auth/me/deletion-request/cancel
  cancel pending/scheduled deletion
```

Self-service deletion:

- Requires email verification.
- Uses a 31-day grace period.
- Account remains active during the grace period unless separately deactivated.
- User may cancel within the permitted grace period.
- Daily Celery task processes eligible deletions.
- Financial, audit, and legally required historical records must be preserved.
- Related records are anonymized or retained according to the approved retention/deletion policy.
- Hard deletion is blocked where protected historical references exist.

Administrative deletion requests remain pending-only.

Development-only hard deletion is gated by `settings.DEBUG` and must not bypass financial or audit integrity constraints.

---

## 9. Data integrity and concurrency

| Risk | Control |
|---|---|
| Duplicate order creation | Unique `(employer, idempotency_key)` and cart locking |
| Cross-employer order disclosure | Every idempotency lookup scoped to authenticated employer |
| Duplicate Razorpay order | Persist provider association; reconcile retries |
| Fake payment success | Signature verification and server-side amount/order match |
| Webhook forgery | Raw-body HMAC verification |
| Replayed webhook | Unique provider event ID |
| Concurrent verification/webhook | Shared locked fulfillment service |
| Duplicate entitlement | Unique employer-candidate and order-item constraints |
| Price drift | Cart snapshot and checkout revalidation |
| Amount drift | Payment amount must equal order total |
| Partial fulfillment | Atomic payment/order/entitlement/audit transaction |
| Protected data leak | Entitlement check on every protected request |
| Audit tampering | Append-only API; restricted DB privileges |
| Money rounding | Integer paise only |
| Unconfirmed ML suggestion | Draft-only storage and employee confirmation |
| Unconfirmed category priced | Pricing resolver requires confirmed active category |
| Model failure | Manual entry/category selection fallback |
| Duplicate OTP use | Single-use marker and row locking |
| OTP brute force | Attempt limits, expiration, throttling |
| Unauthorized user deletion | Permission checks, grace period, protected history |

### 9.1 Transaction boundaries

- Database transactions must contain related database state changes.
- External calls to Razorpay and S3 must not occur inside long-running database transactions.
- Use `transaction.on_commit()` for task dispatch where appropriate.
- Celery tasks must be idempotent.
- Payment state transitions must be monotonic and explicitly validated.
- Database uniqueness constraints are required even when application-level checks exist.

### 9.2 Isolation

PostgreSQL `READ COMMITTED` with explicit row locks on cart/order/payment/OTP rows is sufficient for the intended operations.

Retryable conflicts return `409`.

Financial operations must never be silently repeated.

---

## 10. File storage and validation

- Production storage: private AWS S3.
- Local storage: MinIO in Docker Compose.
- No public media URLs.
- Random UUID storage keys.
- Original filenames are metadata only.

### 10.1 Object layout

```text
quarantine/
  employee_cv/
  ticket_attachment/

cvs/
  {employee_id}/
    {uuid}.{ext}

tickets/
  {ticket_id}/
    {uuid}.{ext}
```

Backup and export objects use separate controlled prefixes or buckets.

### 10.2 Upload validation

- Presigned POST constrains key, content type, and size.
- Client-provided MIME type is not trusted.
- Celery validates size, magic bytes, and actual document structure.
- PDF/DOCX validation must reject invalid or malformed files.
- Valid files are copied from quarantine to final prefixes.
- Unvalidated objects expire through lifecycle rules.
- Upload intents are owner-scoped and expire.
- No payment proof or QR image storage exists.

### 10.3 Downloads

- Presigned GET URLs expire in approximately 60 seconds.
- `Content-Disposition` is sanitized.
- Every download requires a fresh entitlement check.
- Download audit records identify the exact CV version.
- Knowing an S3 key is insufficient for access.

### 10.4 Local MinIO

The previous MinIO community image decision is retained for local development only.

Use the pinned, digest-verified community image recorded in `docker-compose.yml`, with synthetic data.

The selected image and its maintenance status must be periodically reviewed. Production uses AWS S3 and does not depend on MinIO.

---

## 11. API design

Base path: `/api/v1`.

JSON payloads only. File bytes never travel through the API.

### 11.1 Conventions

- Session cookie + CSRF token (`X-CSRFToken`) for state-changing requests.
- Razorpay webhook is CSRF-exempt but requires a valid signature.
- Session cookie: `Secure`, `HttpOnly`, `SameSite=Lax`.
- CSRF cookie: intentionally not HttpOnly so the SPA can read it and send the header.
- Public browser origin: `https://twodots.com`.
- CSRF trusted origin: `https://twodots.com`.
- Reverse proxy must preserve the original HTTPS scheme and host information correctly.
- Backend must trust forwarded headers only from the configured reverse proxy.
- Health endpoint: `/healthz`.
- Pagination: page number, default 20, maximum 50.
- Timestamps: ISO 8601 UTC.
- Checkout idempotency: `Idempotency-Key`, scoped to authenticated employer.
- Filtering and sorting use explicit whitelists.

### 11.2 Error envelope

```json
{
  "code": "machine_code",
  "message": "human text",
  "fields": {}
}
```

The public error taxonomy is defined in `docs/design/SAAS_UI_POLICY.md` §8.

Specific input codes include `E001`–`E401`; deliberately vague public codes include:

- `E201`: sign-in failure.
- `E202`: account may exist.
- `E301`: permission denied.
- `E501`: payment failure.

Implementation status:

The current backend error envelope uses DRF-style codes (`validation_error`, `not_found`, etc.).

Mapping internal backend responses to the approved public E-code contract is a Phase 1 task. Internal debugging details remain in server logs and must never leak into public error responses.

### 11.3 Endpoint catalogue

**Authentication and accounts**

| Method | Path | Access |
|---|---|---|
| POST | `/auth/register/employee` | Public |
| POST | `/auth/register/employer` | Public |
| POST | `/auth/login` | Public, throttled |
| POST | `/auth/logout` | Authenticated |
| POST | `/auth/password-reset/request` | Public, throttled |
| POST | `/auth/password-reset/confirm` | Public, OTP verified |
| POST | `/auth/otp/verify` | Public, purpose-scoped |
| GET/PATCH | `/auth/me` | Authenticated |
| GET/PATCH | `/auth/me/profile` | Own profile |
| GET | `/auth/me/export-csv` | Own account |
| POST | `/auth/me/deletion-request` | Own account |
| GET | `/auth/me/deletion-status` | Own account |
| POST | `/auth/me/deletion-request/cancel` | Own account |

**Employee**

| Method | Path | Access |
|---|---|---|
| GET/PATCH | `/employee/profile` | Employee own |
| GET/PUT | `/employee/experience` | Employee own |
| GET/PUT | `/employee/education` | Employee own |
| POST | `/employee/cv/upload-intent` | Employee |
| POST | `/employee/cv/upload-intent/{id}/complete` | Employee own |
| GET | `/employee/cv/{id}/extraction` | Employee own |
| POST | `/employee/cv/{id}/confirm` | Employee own |
| GET | `/employee/cv` | Employee own |
| PATCH | `/employee/preferences` | Employee own |
| GET | `/employee/dashboard` | Employee own |

**Catalog and pricing**

| Method | Path | Access |
|---|---|---|
| GET | `/catalog/categories` | Authenticated |
| GET | `/catalog/skills` | Authenticated |
| GET | `/pricing/profile/{employee_id}` | Employer |

**Cart, checkout, and payments**

| Method | Path | Access |
|---|---|---|
| GET | `/cart` | Employer own |
| POST | `/cart/items` | Employer |
| DELETE | `/cart/items/{id}` | Employer owner |
| POST | `/checkout/orders` | Employer; idempotency required |
| GET | `/employer/orders` | Employer own |
| GET | `/employer/orders/{id}` | Employer owner |
| POST | `/payments/razorpay/verify` | Authenticated employer |
| POST | `/payments/razorpay/webhook` | Public; signature verified |
| GET | `/employer/payments` | Employer own |
| GET | `/employer/purchases` | Employer own |
| GET | `/employer/downloads` | Employer own |

**Discovery and protected data**

| Method | Path | Access |
|---|---|---|
| GET | `/candidates` | Employer; preview fields only |
| GET | `/candidates/{id}/preview` | Employer; preview and price |
| GET | `/candidates/{id}` | Employer with active entitlement |
| POST | `/candidates/{id}/cv/download` | Employer with active entitlement |

**Tickets**

| Method | Path | Access |
|---|---|---|
| POST | `/tickets` | Authenticated user |
| GET | `/tickets/mine` | Owner |
| GET | `/tickets/mine/{id}` | Owner |
| POST | `/tickets/mine/{id}/messages` | Owner |
| GET | `/admin/tickets` | `view_tickets` |
| GET/PATCH | `/admin/tickets/{id}` | Appropriate ticket permissions |
| POST | `/admin/tickets/{id}/messages` | `manage_tickets` |

**Administration**

The commerce administration lists below are platform-wide, read-only staff
views. Superadmins receive access through the role bypass; Subadmins require
the exact listed permission. These views expose employer/order identifiers,
money/status records, candidate profile IDs, category snapshots, and CV
download versions for operational purposes. They never return candidate
contact details, CV object keys/files, Razorpay signatures, or raw webhook
payloads. Administrative visibility does not grant CV download access.

| Method | Path | Permission |
|---|---|---|
| CRUD | `/admin/categories`, `/admin/skills` | `manage_categories` |
| CRUD | `/admin/profile-prices` | `manage_profile_prices` |
| GET | `/admin/orders` | `view_orders` |
| GET | `/admin/payments` | `view_payments` |
| GET | `/admin/purchases` | `view_purchases` |
| GET | `/admin/downloads` | `view_downloads` |
| POST | `/admin/refunds` | `manage_refunds` |
| GET | `/admin/employers` | `view_employers` |
| GET | `/admin/employees` | `view_employees` |
| CRUD | `/admin/groups` | `manage_permission_groups` |
| CRUD | `/admin/subadmins` | `manage_subadmins` |
| GET | `/admin/users` | `view_users` |
| GET/PATCH | `/admin/users/{id}` | `view_users` / `manage_users` |
| PATCH | `/admin/users/{id}/ban` | `manage_users` |
| PATCH | `/admin/users/{id}/reactivate` | `manage_users` |
| GET | `/admin/users/{id}/export-csv` | `export_user_data` |
| POST | `/admin/users/{id}/deletion-request` | `request_user_deletion` |
| DELETE | `/admin/users/{id}` | `manage_users`; DEBUG-only |
| GET | `/admin/audit-logs` | `view_audit_logs` |
| GET | `/healthz` | Public infrastructure health only |

### 11.4 Privacy contract

Preview serializer whitelist:

- Anonymous candidate label.
- Headline.
- Top skills.
- Experience.
- City.
- Category.
- Price.

The interim prototype uses anonymous labels such as `Candidate IT-104`.

Whether a real display name appears in previews remains OQ-016/OQ-004, Gate G5.

Contact details, CV, salary, and full history are excluded from previews by construction.

Full profile serializers are reachable only after entitlement verification.

Admin responses never include candidate CV contents.

Logs and errors never include secrets, CV contents, protected contact details, passwords, or session identifiers.

---

## 12. Frontend architecture

> **Status (2026-12-27):** `client/` exists as a recreated empty shell. The React application is deferred to the final implementation phase and requires client design approval. Existing Docker, Nginx, Vercel, and CI configuration files are retained from previous implementations. Their presence does not mean the frontend is implemented or deployed.

This section describes the approved target architecture.

### 12.1 Hosting and routing

- Vercel serves the React SPA.
- SPA calls same-origin `/api/v1/...`.
- Vercel rewrites `/api/*` to the EC2 backend reverse proxy.
- The browser does not use the EC2 infrastructure hostname directly.
- The existing Vercel configuration must be reviewed and validated before activation.

### 12.2 Application routes

Public routes:

- Home.
- Login.
- Employee registration.
- Employer registration.
- Password reset.

Role areas:

- `/employee/*`.
- `/employer/*`.
- `/admin/*`.

There is one permission-filtered admin area. Subadmin and Superadmin may have different visible capabilities, but they do not require separate application shells.

### 12.3 Main user journeys

Employee:

```text
Register
  -> verify email
  -> upload CV
  -> review extracted details
  -> review suggested category
  -> correct if necessary
  -> confirm profile
  -> manage profile/preferences
```

Employer:

```text
Register
  -> verify email
  -> dashboard
  -> candidate search
  -> preview
  -> cart
  -> checkout
  -> Razorpay Checkout
  -> payment confirmation
  -> purchased profiles
  -> protected CV download
```

Admin:

```text
Login
  -> permission-filtered admin area
  -> manage users/categories/prices/tickets
  -> review permitted financial records
  -> perform approved audited corrections
```

### 12.4 UX and design specification

The prototype under `docs/design/pages/` is the visual and behavioural specification.

It is governed by:

- `DESIGN_SYSTEM.md`.
- `SAAS_UI_POLICY.md`.
- `WIREFRAME_GUIDE.md`.
- `design-suggestion.md`.

The prototype is HTML/CSS/JS only and is not imported by frontend code.

It must be ported into shared React components rather than copied page-by-page.

Prototype gaps and simplifications are documented separately and must not silently become product decisions.

### 12.5 Frontend security rules

- `GET /auth/me` supplies role and permissions.
- Route guards are UX only.
- Backend enforcement remains authoritative.
- Standard-user sections are hidden.
- Partially visible admin surfaces may use disabled-with-reason states rather than dead-end 403 screens.
- TanStack Query keys cover cart, orders, payments, purchases, and downloads.
- Razorpay Checkout receives only public key, order ID, and amount from the backend.
- No financial decisions are made client-side.
- Prices, totals, permissions, and access state come from the backend.
- Protected candidate data must not be stored in localStorage.
- Query invalidation after payment confirmation refreshes order and entitlement state.

### 12.6 Frontend implementation gate

Before implementation:

1. Obtain client design approval.
2. Review the existing prototype and design system.
3. Review retained Docker/Nginx/Vercel configuration.
4. Establish the final frontend package/tooling configuration.
5. Define shared components and feature boundaries.
6. Integrate the same-origin API and CSRF strategy.
7. Implement permission-aware navigation.
8. Add Playwright coverage.

The existing client shell and infrastructure artifacts must not be unnecessarily deleted or recreated.

---

## 13. Configuration and environment

### 13.1 Environment model

| Environment | Frontend | Backend | Data |
|---|---|---|---|
| Local | Deferred; Vite when frontend begins | Django/Compose | Postgres, Redis, MinIO |
| Preview | Vercel preview when activated | Mock API or approved staging API | No production data |
| Staging | Vercel staging when activated | Approved EC2 staging environment, if provisioned | Isolated staging data |
| Production | Vercel | Single EC2 Docker Compose deployment | PostgreSQL volume, Redis, private S3 |

The current active development stack does not require a frontend Compose service.

Frontend deployment and preview integration are deferred to the final frontend phase.

Previews must not access production cookies or production data.

### 13.2 Backend environment variables

These are the variables read by `server/server/settings/base.py` via `django-environ`.

| Variable | Purpose | Notes |
|---|---|---|
| `DEBUG` | Debug flag | Dev true; production false |
| `ALLOWED_HOSTS` | Host validation | Required in production |
| `DJANGO_SECRET_KEY` | Django signing | Required in production |
| `DATABASE_URL` | PostgreSQL | Production Compose database |
| `REDIS_URL` | Redis | Production Compose Redis |
| `CELERY_BROKER_URL` | Celery broker | Redis |
| `CELERY_RESULT_BACKEND` | Task results | Redis |
| `AWS_REGION` | AWS region | `ap-south-1` |
| `AWS_STORAGE_BUCKET_NAME` | S3 bucket | Private |
| `MINIO_ENDPOINT` | Local storage endpoint | Local only |
| `MINIO_ACCESS_KEY` | Local storage | Local only |
| `MINIO_SECRET_KEY` | Local storage | Local only |
| `MINIO_BUCKET` | Local bucket | Local only |
| `MINIO_USE_SSL` | Local storage TLS | Environment dependent |
| `RAZORPAY_KEY_ID` | Public provider key identifier | Public key may be exposed |
| `RAZORPAY_KEY_SECRET` | Checkout verification secret | Server only |
| `RAZORPAY_WEBHOOK_SECRET` | Webhook verification | Server only |
| `ML_MODEL_NAME` | Model identifier | `sentence-transformers/all-MiniLM-L6-v2` |
| `ML_MODEL_CACHE_DIR` | Model cache | Persistent or managed cache |
| `EMAIL_URL` | Email backend | Console locally; SMTP in production |
| `DEFAULT_FROM_EMAIL` | Sender | |
| `SUPPORT_EMAIL` | Support contact | |
| `CORS_ALLOWED_ORIGINS` | CORS | Empty for same-origin deployment |
| `CSRF_TRUSTED_ORIGINS` | CSRF | Include public origin |

Production fails fast when required settings are missing.

### 13.3 Secrets management

- Production secrets must never be committed to Git.
- Secrets must not be copied into Docker images.
- Use AWS-managed secure parameter/secret storage.
- The EC2 instance uses an IAM instance role.
- The application receives only the permissions it requires.
- Do not store static AWS access keys in `.env` or Compose files.
- Razorpay secret and webhook secret are server-only.
- Frontend receives only the public Razorpay key identifier.
- `.env.example` contains placeholders only.

The exact parameter naming and retrieval mechanism must follow the approved AWS deployment configuration.

### 13.4 Frontend environment variables

These apply when frontend implementation resumes.

| Variable | Purpose | Notes |
|---|---|---|
| `VITE_API_BASE_URL` | API base | Usually `/api` |
| `VITE_RAZORPAY_KEY_ID` | Checkout public key | Safe to expose |
| `VITE_SENTRY_DSN` | Optional error reporting | Only if approved; no PII |

Never place secrets in `VITE_*` variables.

### 13.5 Database configuration

- PostgreSQL runs as a Docker service.
- Database data lives on a persistent production volume.
- PostgreSQL is not exposed to the public internet.
- Database backups are stored separately from the instance's primary data volume.
- Recovery must be tested.
- Database configuration is not editable through ordinary platform settings.

### 13.6 Application configuration

Configured by Superadmin or permitted Subadmin, validated, revisioned, and cached:

- Categories.
- Subcategories.
- Skills.
- Profile prices.
- Upload limits.
- Support email.

Razorpay secrets are never stored in the application database.

### 13.7 Environment selection

The backend uses `DJANGO_SETTINGS_MODULE`.

There is intentionally no bare `server.settings` default. `server/settings/__init__.py` raises `ImproperlyConfigured` when the package itself is selected.

| Module | Selected by | Purpose |
|---|---|---|
| `server.settings.dev` | `manage.py` default | Local development |
| `server.settings.prod` | Production Compose services | Production hardening |
| `server.settings.test` | pytest | Isolated tests |

**Dev**

- `DEBUG=True`.
- Insecure development-only secret fallback.
- Permissive local host configuration.
- Optional local cache.
- Optional Celery eager mode.

**Prod**

- `DEBUG=False`.
- Fail-fast on missing required secrets/configuration.
- Secure cookies.
- HTTPS redirect.
- HSTS.
- Production database.
- Production storage.
- SMTP email unless explicitly permitted for isolated local Compose use.

**Test**

- In-memory SQLite where compatible.
- Local memory cache.
- Axes disabled.
- Test password hasher.
- Celery eager mode.

How to select:

Local:

```bash
cp .env.example .env
python manage.py runserver
```

Production:

```text
DJANGO_SETTINGS_MODULE=server.settings.prod
```

Production Compose services must explicitly select the production settings module.

Tests:

```bash
pytest
```

`pytest.ini` selects `server.settings.test`.

Settings modules read `.env` from the server directory or project root according to the established settings loader.

---

## 14. Audit logging

Audit records are written in the same database transaction as the action whenever the action and audit record share a transactional boundary.

Audit coverage includes:

- Registration and activation.
- OTP failures.
- Price changes.
- Cart and checkout.
- Order creation.
- Razorpay order creation.
- Payment verification.
- Payment confirmation/failure.
- Entitlement creation.
- Protected profile views.
- CV downloads.
- Refund corrections.
- Ticket updates.
- Permission changes.
- Account bans/reactivation/deletion requests.
- Account deletion and anonymization events.

Records contain:

- Actor.
- Action code.
- Target.
- Timestamp.
- Minimal metadata.
- IP hash where appropriate.
- User agent where appropriate.

Read access requires `view_audit_logs`.

Audit APIs are read-only, paginated, and filterable.

Audit records are never edited or deleted through the application.

Production database access must be restricted to prevent ordinary application operations from modifying historical audit records.

---

## 15. Security controls

| Area | Control |
|---|---|
| Passwords | Django hashing and validators |
| Sessions | Secure, HttpOnly, SameSite cookies |
| CSRF | CSRF token on state-changing requests |
| Authorization | API + service checks; deny by default |
| Ownership | Derived from authenticated user |
| Candidate privacy | Whitelist serializers; entitlement checks |
| Payments | Server-created orders and signature verification |
| Webhooks | Raw-body HMAC verification |
| Financial integrity | Immutable snapshots and locked transitions |
| Refunds | Manual, permission-gated, audited |
| Uploads | Presigned constraints, quarantine, validation |
| Downloads | Short-lived authorized presigned GET |
| Secrets | AWS-managed secure storage and IAM role |
| Transport | HTTPS and HSTS |
| Network | Only necessary public ports on EC2 |
| Database | Not publicly exposed |
| Redis | Not publicly exposed |
| S3 | Private bucket; least-privilege access |
| Origin access | Vercel-to-EC2 origin restrictions where practical |
| Dependencies | Pinned versions and vulnerability review |
| Abuse | Throttling on auth, registration, checkout, and tickets |
| Database integrity | Constraints, transactions, backups |
| Container security | Non-root execution where practical; minimal images |
| SSH access | Restricted administrative access; no unrestricted public SSH |
| Operations | CloudWatch monitoring and recovery procedures |

### 15.1 EC2-specific security

- Use a dedicated IAM instance role.
- Restrict security-group ingress to required ports.
- Expose only HTTPS for the backend reverse proxy.
- Restrict administrative access.
- Do not expose PostgreSQL or Redis.
- Use encrypted EBS volumes.
- Require IMDSv2.
- Keep the operating system and Docker runtime updated.
- Use non-root application containers where compatible.
- Keep production environment files outside the repository.
- Do not mount the Docker socket into application containers.
- Restrict S3 access to the required bucket/prefix operations.
- Protect the backend origin from unauthorized direct API traffic where practical.

---

## 16. Performance and scalability

Proposed targets (OQ-006):

| Metric | Target |
|---|---|
| Candidate search p95 | Less than 300 ms for 20-row page |
| Other JSON endpoints p95 | Less than 200 ms |
| Candidate pool | 50,000 discoverable profiles |
| CV upload limit | 10 MB default, configurable 1–20 MB |
| List page size | 20 default, 50 maximum |
| Backup | Nightly DB + files |
| RPO | 24 hours |
| RTO | 4 hours |

### 16.1 Techniques

- Index visibility, category, city, and experience fields.
- Use appropriate M2M indexes.
- Use `distinct` for skill filtering.
- Use `select_related` and `prefetch_related`.
- Add query-count tests.
- Transfer files directly through S3.
- Run parsing in Celery.
- Cache approved settings with invalidation.
- Avoid loading the ML model separately in every web worker.
- Monitor memory and CPU consumption on EC2.
- Apply database connection limits appropriate to the single-instance deployment.

### 16.2 Scaling strategy

The initial production topology is deliberately single-instance.

The first scaling steps should be based on measured bottlenecks:

1. Optimize queries and indexes.
2. Tune Gunicorn workers and connection pools.
3. Tune Celery concurrency.
4. Move resource-heavy ML workloads to separately sized compute if justified.
5. Add more compute capacity or separate services only after a documented capacity review.
6. Consider managed database or cache services only when operational or performance requirements justify them.

Moving away from the single-instance architecture requires an explicit architecture decision and updated documentation.

---

## 17. Testing strategy

| Layer | Scope | Examples |
|---|---|---|
| Unit | Validators, serializers, permissions, paise helpers | Invalid file, negative price, unconfirmed-category guard |
| ML pipeline | Extraction, categorisation, confirmation | Draft never auto-applied; fallback; employee override |
| Service/integration | Financial/state transitions | Order snapshot, invalid signature, duplicate webhook |
| Concurrency | PostgreSQL with real threads | Simultaneous checkout, duplicate fulfillment |
| Authorization matrix | Role × permission × endpoint | Unauthorized Subadmin 403 |
| Privacy | Response assertions | Preview excludes contact/CV |
| Payment security | Provider verification | Tampered callback, invalid webhook, amount mismatch |
| API contract | Status, errors, pagination | Stable machine-readable responses |
| E2E | Playwright; final frontend phase | Registration through protected CV download |
| Upload pipeline | Presigned upload and validation | Invalid MIME/size rejected |
| Infrastructure smoke | Compose and production image | Migrations, worker, `/healthz` |
| Recovery | Backup/restore | Restore PostgreSQL and required S3 objects |

### 17.1 Critical security tests

Explicitly test:

- Employer A cannot retrieve Employer B's order using an idempotency key.
- Employer A cannot access Employer B's cart, payment, or purchase records.
- A client cannot create an entitlement by submitting a successful-payment flag.
- Duplicate webhook delivery does not create duplicate entitlements.
- Concurrent webhook and Checkout verification produce one fulfillment.
- An unconfirmed category cannot be priced.
- Refunded/revoked entitlements cannot access protected resources.
- Knowing a CV storage key does not grant access.
- A disabled account cannot authenticate or perform protected operations.
- A Subadmin cannot assign permissions it does not possess.
- Self-service deletion cannot destroy protected financial history.

### 17.2 Coverage expectations

- At least 90% for financial/authentication service code.
- At least 70% overall.
- Permission-matrix coverage for new endpoints.
- Relevant tests must pass before a phase is marked complete.

---

## 18. Deployment and operations

### 18.1 Local development

Compose services:

- `postgres`.
- `redis`.
- `minio`.
- `minio-init`.
- `api`.
- `worker`.
- `beat`.

The frontend service is excluded from the active development stack until frontend implementation begins.

Verify:

```bash
docker compose up -d --build
docker compose ps
curl http://localhost:8000/healthz
```

Expected:

- Required services running.
- PostgreSQL healthy.
- Redis healthy.
- MinIO healthy.
- API healthy.
- Worker running.
- Beat running.

Additional rules:

- `.env.example` contains safe placeholders.
- Seed command creates categories, skills, sample prices, admin users, and labelled demo users.
- No sample packages or token balances.
- Razorpay testing uses sandbox credentials or a mocked provider.
- Never use live Razorpay credentials locally.
- ML testing uses a mock scorer or selected self-hosted model.
- Never send real CVs to an unapproved external service.
- Webhook testing uses a documented local tunnel or mock endpoint.

### 18.2 Production topology

| Layer | Service |
|---|---|
| DNS/CDN/SPA | Vercel; activated in final frontend phase |
| Edge rewrite | Vercel `/api/*` → EC2 reverse proxy |
| Compute | One AWS EC2 instance |
| Container runtime | Docker + Compose |
| Reverse proxy | Caddy or Nginx |
| Application | Django/Gunicorn |
| Worker | Celery |
| Scheduler | Celery beat |
| Database | PostgreSQL container with persistent EBS-backed volume |
| Broker/cache | Redis container |
| Storage | Private AWS S3 |
| Secrets | AWS-managed secure parameter/secret storage |
| IAM | EC2 instance role |
| Logs/metrics | CloudWatch |
| Instance storage | Encrypted EBS |
| Region | `ap-south-1` |

No ALB, ECS, RDS, or ElastiCache is part of the selected initial topology.

### 18.3 Production Compose requirements

- Production Compose configuration must use `server.settings.prod`.
- API, worker, and beat must use the same application image version.
- PostgreSQL and Redis must not expose public ports.
- Database data must use persistent volumes.
- Redis persistence/configuration must be explicit according to its broker/cache role.
- Application containers must use health checks.
- Services must restart appropriately after failures.
- Secrets must be injected securely.
- The reverse proxy must route only intended traffic.
- Logs must be collected and retained according to the operational policy.
- Deployments must not delete persistent volumes.
- Production migrations must be run as an explicit deployment step.
- A backup must exist before risky migrations.

### 18.4 CI/CD

**Backend**

GitHub Actions:

1. Checkout.
2. Install dependencies.
3. Ruff/Black checks.
4. Tests.
5. Django system checks.
6. `makemigrations --check`.
7. Build production image.
8. Publish immutable image.
9. Deploy through the approved EC2 deployment mechanism.
10. Apply migrations as an explicit step.
11. Restart/update Compose services.
12. Verify health.
13. Report deployment status.

Use GitHub OIDC for AWS access where supported. Do not store long-lived AWS access keys in GitHub secrets.

The production deployment mechanism must not allow unreviewed arbitrary commands.

**Frontend**

- Existing Vercel configuration and CI wiring are retained from previous implementations.
- They must be reviewed and validated when frontend implementation resumes.
- PR previews and production deployments are activated in the final frontend phase.
- Production deployment requires approval.

### 18.5 Operations

- Nightly database backups.
- S3 versioning and lifecycle policies.
- Backup retention must follow OQ-013.
- Restore drill required before launch.
- CloudWatch alarms for:
  - EC2 CPU and memory.
  - Disk capacity.
  - Container restarts.
  - API 5xx errors.
  - Request latency.
  - PostgreSQL availability.
  - Redis availability.
  - Celery queue depth.
  - Payment verification failures.
  - Webhook processing failures.
  - S3 errors.
- No production deployment without explicit approval.
- No backup is considered valid until a restore test succeeds.

### 18.6 Recovery

Recovery documentation must cover:

- EC2 instance failure.
- EBS volume failure.
- PostgreSQL corruption.
- Redis loss.
- Container image rollback.
- S3 object recovery.
- Secrets recovery.
- Database restore and migration compatibility.

Database backups must be stored separately from the primary instance volume.

The recovery process must not depend on the failed EC2 instance being available.

### 18.7 Migration discipline

- Review every schema change for locking and data-loss risk.
- Destructive migrations require explicit approval and backup.
- Data backfills are separate, idempotent, and logged.
- `AUTH_USER_MODEL` must precede the first migration.
- Seed data is a separate command.
- Production migrations must run before application code requiring the new schema.
- Rollback procedures must be documented.
- Database migrations must not be executed independently by multiple deployment agents.

---

## 19. Risks and mitigations

| Risk | Impact | Mitigation |
|---|---|---|
| Duplicate payment fulfillment | Financial loss/disputes | Idempotency, unique provider IDs, locked transitions |
| Cross-employer IDOR | Unauthorized order disclosure | Employer-scoped queries and authorization tests |
| Webhook forgery/replay | Unauthorized access | Raw-body signature verification and unique event IDs |
| Price drift | Incorrect charges | Cart snapshots and checkout revalidation |
| Candidate data leakage | Privacy harm | Whitelist serializers and entitlement checks |
| Unresolved business rules | Rework | Decision gates and explicit open questions |
| ML cost/privacy/accuracy failure | Incorrect classification or data exposure | Self-hosted model, draft-only output, confirmation |
| Razorpay secret exposure | Payment compromise | Server-only secrets and IAM |
| Single EC2 failure | Application downtime | Backups, recovery plan, health monitoring |
| Disk exhaustion | Database/application failure | Disk alarms, retention and cleanup |
| Container data loss | Financial/data loss | Persistent volumes and independent backups |
| Deployment failure | Service outage | Health checks and immutable image rollback |
| Vercel rewrite breaks sessions/CSRF | Authentication failure | Same-origin integration tests |
| Reverse proxy misconfiguration | Incorrect headers/authentication | Trusted proxy configuration and integration tests |
| Proxy limits | Failed uploads | Direct S3 transfers |
| ML model memory consumption | EC2 resource exhaustion | Dedicated worker lifecycle and resource monitoring |
| Scope creep | Delay | Documented non-goals and approval requirements |
| Documentation drift | Incorrect implementation | Update documentation with behavior changes |

---

## 20. Traceability

| Business area | Modules | Verification |
|---|---|---|
| BR-GEN, BR-PER | accounts, permissions, all views | Authorization matrix |
| BR-EMP, BR-FILE | employees, core storage | Upload, extraction, confirmation |
| BR-ER | employers, accounts | Direct registration and OTP tests |
| BR-CAT | catalog, pricing, ML | Confirmed-category and price resolution |
| BR-CART, BR-ORD | discovery, payments | Snapshots, price changes, idempotency |
| BR-PAY | payments | Signature, webhook, duplicate-event tests |
| BR-ACC, BR-CAN | discovery | Entitlement and privacy tests |
| BR-CV | discovery, employees | Authorized download and version history |
| BR-ADM, BR-AUD | audit, admin APIs | Audit and permission tests |
| BR-TKT | tickets | Ticket permissions, privacy, audit |
| BR-INFRA | core, deployment configuration | Compose, health checks, backups, restore |
| BR-ML | employees, Celery, ML pipeline | Extraction, categorisation, confirmation |

Unresolved decisions: `docs/OPEN_QUESTIONS.md`.

Implementation sequencing: `docs/IMPLEMENTATION_PLAN.md`.

---

## 21. Final architecture invariants

The following invariants are mandatory across all implementation phases.

1. Backend authorization is authoritative.
2. Object ownership comes from the authenticated user.
3. No cross-employer order, payment, cart, or entitlement access.
4. Checkout idempotency is scoped to the employer.
5. No payment is considered successful based solely on client input.
6. Checkout verification and webhooks share one fulfillment implementation.
7. Entitlements are created only after verified successful payment.
8. No unconfirmed ML category can determine price.
9. No candidate CV or contact information is exposed without valid entitlement.
10. Financial and audit history is preserved.
11. All monetary values use integer paise.
12. Razorpay secrets remain server-side.
13. Production files remain in private S3.
14. PostgreSQL and Redis are not publicly exposed.
15. Production runs on the approved single-EC2 Docker Compose topology.
16. The frontend remains deferred until client design approval.
17. Existing client infrastructure artifacts are retained and reviewed, not unnecessarily deleted or recreated.
18. No production deployment occurs without explicit approval.
19. No architectural decision is silently changed by an implementation agent.
20. Documentation must be updated in the same change as any approved architectural or behavioral change.

**End of document.**
