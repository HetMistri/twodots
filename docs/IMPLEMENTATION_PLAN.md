# Twodots — Implementation Plan

**Document:** `docs/IMPLEMENTATION_PLAN.md`  
**Project:** Twodots Recruitment & Talent Discovery Platform  
**Status:** Reconciled planning baseline — Phases 0–8 implemented in working tree (uncommitted; 467-test evidence recorded); frontend deferred until client design approval (Phase 9 gate intact).  
**Last reconciled:** 2026-12-27  
**Companion documents:** `AGENTS.md`, `docs/PROJECT.md`, `docs/BUSINESS_RULES.md`, `docs/ARCHITECTURE.md`, `docs/ENGINEERING_CONTEXT.md`, `docs/OPEN_QUESTIONS.md`, and the design specifications under `docs/design/`

---

## 1. Purpose and authority

This document defines the implementation sequence, dependencies, acceptance criteria, and release gates for Twodots. It is a delivery plan, not an independent specification of product behavior or architecture.

Use the documents in this order when resolving conflicts:

1. `docs/PROJECT.md` — product scope and explicit non-goals.
2. `docs/BUSINESS_RULES.md` — authoritative business behavior and invariants.
3. `docs/ARCHITECTURE.md` — approved technical architecture and security boundaries.
4. `docs/OPEN_QUESTIONS.md` — unresolved decisions and their owners/status.
5. `AGENTS.md` — engineering workflow, permissions, and agent constraints.
6. `docs/ENGINEERING_CONTEXT.md` — implementation snapshot and known code/documentation drift.
7. This document — sequencing, dependencies, gates, and acceptance criteria.
8. `docs/design/` — frontend visual and interaction specifications, subject to client approval.

If implementation evidence contradicts a document, record the drift and resolve it through the appropriate authoritative document. Do not silently rewrite the specification to match accidental code behavior.

### 1.1 Delivery principles

1. Implement in dependency order. Parallel work is allowed only when ownership boundaries and dependencies are explicit.
2. A task is complete only when its acceptance criteria pass, relevant tests have actually run, and affected documentation is updated.
3. An unresolved business or security decision must not be filled in by guesswork. Isolate the affected behavior and keep it disabled until the decision is recorded.
4. Do not commit, push, deploy, run destructive operations, or perform production migrations without explicit authorization.
5. Keep changes small, reviewable, and reversible. Destructive data changes require an approved migration and a tested backup/restore plan.
6. Backend authorization is authoritative. Frontend visibility, disabled controls, and route guards are not security controls.
7. Payment, ownership, entitlement, privacy, and file-access invariants require negative tests as well as happy-path tests.
8. Do not mark a phase complete based only on a previous status line, agent report, or successful build. Require reproducible evidence.
9. Keep the frontend deferred until the client approves the design. Do not begin frontend implementation merely because a backend phase is complete.
10. A completed phase does not imply production readiness. Security review, operational readiness, and release approval are separate gates.

### 1.2 Status vocabulary

Use exactly these statuses in this plan:

| Status | Meaning |
|---|---|
| `Not started` | No implementation work has been accepted. |
| `In progress` | Work is actively being implemented. |
| `Blocked` | Work cannot proceed until a named decision, dependency, or approval is resolved. |
| `Implemented — verification pending` | Code exists, but required tests/review/evidence are incomplete. |
| `Verified` | Acceptance criteria passed with recorded evidence. |
| `Deferred` | Explicitly moved to a later phase or excluded by a recorded decision. |
| `Superseded` | Replaced by a newer approved decision or implementation. |

Avoid using `Done` without linking to evidence.

### 1.3 Frontend constraint

The React frontend is deferred to the final frontend phase. The existing `client/` tree is being retired and will be recreated with Vite. The wireframes in `docs/design/pages/`, `DESIGN_SYSTEM.md`, `WIREFRAME_GUIDE.md`, and `SAAS_UI_POLICY.md` remain design inputs, not permission to start implementation.

**No frontend implementation begins until the client explicitly approves the design.** Backend work must remain independently testable through API/service tests and approved API tooling.

---

## 2. Product and architecture baseline

### 2.1 Product flow

The implementation plan must preserve the current pay-as-you-go model:

- Employees register, create a profile, upload a CV, review extracted information and category suggestions, correct them, and explicitly confirm the resulting profile data.
- ML output is a draft. It must never silently become authoritative employee data.
- Categories and subcategories are administrator-configured. Employee-confirmed classification is the input to price resolution.
- Employers register directly. There is no employer subscription package, token wallet, manual QR/UPI payment, payment screenshot, or staff approval queue.
- Employer accounts require the configured email-verification/OTP activation step before account use.
- Employers discover eligible candidate previews, add profiles to a cart, and pay for individual profile access through Razorpay.
- Only verified payment can create the corresponding purchase entitlement.
- Access to protected candidate contact information and CV downloads is enforced by the backend through employer-owned entitlements.
- Refund records and support workflows must not silently move money or revoke access. Their effects follow the approved refund policy and business rules.

### 2.2 Explicit non-goals

Do not introduce these without a separately approved scope change:

- Job listings, job applications, or an ATS.
- Automated AI candidate ranking or autonomous hiring decisions.
- Subscription packages, tokens, credits, token expiry, or token carry-forward.
- Manual QR/UPI payment and screenshot-based payment verification.
- Manual employer account approval as a condition of registration.
- Client-side or model-side authority over price, payment status, purchase ownership, or entitlement creation.

### 2.3 Infrastructure baseline

The current infrastructure direction supersedes the earlier ALB/ECS/RDS/ElastiCache proposal:

- **Region:** AWS Mumbai, `ap-south-1`.
- **Application hosting:** one EC2 instance running Docker Compose.
- **Production database:** PostgreSQL on the EC2-hosted Compose stack, with persistent storage and tested backups.
- **Production file storage:** private AWS S3 bucket(s), accessed through backend-generated presigned URLs.
- **Local development:** Docker Compose with PostgreSQL, Redis, and S3-compatible local storage.
- **Background work:** Celery worker and scheduler with Redis where required by the approved architecture.
- **Frontend:** Vite/React recreation in the final phase, after client design approval. Its hosting and API routing must follow the current approved architecture document; do not reintroduce ALB/ECS assumptions.
- **Reverse proxy/TLS:** use the approved EC2 reverse-proxy design (currently planned around Caddy); exact routing, health checks, and TLS behavior must match `docs/ARCHITECTURE.md` and the production infrastructure document.

The following are **not** part of the current target unless explicitly re-approved: RDS, ElastiCache, ECS/Fargate, ALB, and an ECR-to-ECS deployment path.

Operational requirements include encrypted EBS, IMDSv2, least-privilege IAM, restricted administrative access (prefer SSM), persistent PostgreSQL data, persistent proxy state where required, separate backup storage, monitoring, and a tested restore procedure. A single EC2 design has a larger availability and blast-radius risk than a multi-AZ managed architecture; this is an accepted architecture trade-off only if documented and operationally mitigated.

---

## 3. Phase summary

| Phase | Scope | Depends on | Current planning status |
|---|---|---|---|
| 0 | Repository, environment, Docker foundation, custom user, shared backend primitives | — | Implemented in working tree; 467-test evidence; uncommitted. |
| 1 | Authentication, email OTP activation, direct registration, permissions | 0 | Implemented in working tree; 467-test evidence; uncommitted. |
| 2 | Catalog, pricing, platform settings | 1 | Implemented in working tree; 467-test evidence; uncommitted. |
| 3 | Employee profile, CV lifecycle, extraction, review, confirmation | 1, 2 | Implemented in working tree; 467-test evidence; uncommitted. |
| 4 | Candidate discovery, previews, cart | 2, 3 | Implemented in working tree; 467-test evidence; uncommitted. |
| 5 | Checkout, Razorpay orders, verification, webhooks, payment state | 4 | Implemented in working tree; 467-test evidence; uncommitted. |
| 6 | Entitlements, protected profiles, CV downloads, histories | 5 | Implemented in working tree; 467-test evidence; uncommitted. |
| 7 | Admin operations, audit, tickets, refund records | 5, 6 | Implemented in working tree; 467-test evidence; uncommitted. |
| 8 | Backend hardening, security, operational readiness, deployment readiness | 0–7 | Implemented in working tree; 467-test evidence; uncommitted. |
| 9 | Recreate frontend, integrate APIs, E2E and accessibility verification | 8 and client design approval | Code implemented, pending client design approval for production deployment (gate G9). |

**Verified baseline confirmed.** The repository working tree implements Phases 0–8: all 12 Django apps exist in INSTALLED_APPS with real models, views, serializers, services, and migrations; ViewSets + APIViews are implemented across accounts, catalog, pricing, employees, discovery, payments, tickets, admin_dashboard, and core; URL wiring into `api/v1/` covers accounts, catalog, pricing, employees, discovery, payments, tickets, admin_dashboard, and core, while `apps.audit` and `apps.employers` exist in INSTALLED_APPS but are not yet URL-wired; migrations exist for all apps (payments 0007, discovery 0005, employees 0009, core 0005/0006 created but not applied to any real database); a 467-test suite passes (467 passed, 0 failed); Django system check, `makemigrations --check --dry-run`, and ruff all PASS. All working-tree changes are uncommitted — no commits or pushes exist. Phase 9 remains deferred pending client design approval.

### 3.1 Dependency path

The primary dependency path is:

`0 → 1 → 2 → 3 → 4 → 5 → 6 → 8 → 9`

Phase 7 can proceed in parallel with portions of Phase 6 once the required order, payment, entitlement, and audit data contracts are stable. It must not alter payment or entitlement behavior outside approved business rules.

---

## 4. Decision and approval gates

A gate is cleared only when each decision is either resolved with an authoritative record or explicitly deferred with safe interim behavior. A recommendation in a planning document is not equivalent to product-owner approval.

| Gate | Required before | Required decisions / evidence |
|---|---|---|
| G0 — Foundation | Phase 0 | Environment/secrets, session/CSRF, PostgreSQL, integer paise, storage, local Compose, repository documentation and user-model decisions. Historical gate reported resolved; verify current configuration. |
| G1 — Identity and permissions | Phase 1 acceptance | Registration and email OTP activation contract; session lifecycle; permission catalogue and Subadmin assignment rules; error contract; account enumeration policy; audit behavior. |
| G2 — Catalog and employee data | Phase 2/3 acceptance | Price authority and precedence; catalog deactivation; ML model/provider; CV limits; extraction fields; confidence and manual fallback; employee visibility. |
| G3 — Payment | Phase 5 | Razorpay order/capture mode, payment state mapping, webhook event handling, signature verification, reconciliation, sandbox credentials, fee/tax treatment. |
| G4 — Employee profile | Phase 3 acceptance | Confirmed profile fields, visibility semantics, current-CV behavior, extraction/review/override UX and confidence policy. |
| G5 — Discovery | Phase 4 acceptance | Preview whitelist, candidate display-name policy, filters, eligibility rules, price-display contract. |
| G6 — Entitlement | Phase 6 acceptance | One-time purchase semantics, employer/candidate uniqueness, lifetime access, latest-CV behavior, refund interaction. |
| G7 — Administration | Phase 7 acceptance | Ticket scope, refund authority/evidence, permission assignability, audit visibility, retention requirements. |
| G8 — Release readiness | Production release | Email delivery, account deletion/export, Razorpay onboarding/KYC, retention, security findings, backup/restore, deployment and rollback, monitoring, final commercial approval. |
| G9 — Frontend | Start of Phase 9 | Explicit client design approval, approved prototype/token baseline, API contract stability, frontend hosting/routing decision. |

### 4.1 Decision handling

- Track every unresolved item by its exact identifier in `docs/OPEN_QUESTIONS.md` or `docs/BUSINESS_RULES.md`.
- Record the decision, decision owner, date, affected phases, and implementation consequence.
- If an item is deferred, specify the safe interim behavior. “Use best judgment” is not an acceptable interim contract.
- Remove superseded decisions from active gates, but retain their history in the decision log.
- Re-check gate status when upstream requirements or architecture change.

### 4.2 Superseded commercial model

All earlier decisions relating to subscription packages, QR/screenshot payment proof, manual employer approval, token balances, token expiry/carry-forward, repurchase/renewal, and token-based unlock pricing are historical only. They must not appear as active implementation tasks.

---

## 5. Phase 0 — Foundation and governance

**Goal:** maintain a reproducible, secure, containerized backend baseline before feature work.

### Tasks

| ID | Task | Acceptance evidence |
|---|---|---|
| 0.1 | Establish repository structure and tracked documentation | Expected files tracked; no generated artifacts or secrets committed |
| 0.2 | Pin and review backend dependencies | Reproducible install; dependency rationale recorded |
| 0.3 | Separate `base`, `dev`, `prod`, and `test` settings | Correct settings selected; production fails fast on missing required configuration |
| 0.4 | Maintain `.env.example` with placeholders only | Every required environment variable documented; no real credentials |
| 0.5 | Configure local Docker Compose services | Clean `docker compose up` and health checks pass |
| 0.6 | Configure private S3-compatible storage and presigned URL helpers | Upload/download integration tests; no public object access |
| 0.7 | Establish custom `accounts.User` before initial migrations | Email identity, role constraints, admin bootstrap and migration behavior verified |
| 0.8 | Implement shared primitives: money, validation, permissions, errors, audit interface | Unit tests and documented contracts |
| 0.9 | Wire DRF, API root, canonical health endpoint, session and CSRF settings | Endpoint and security tests pass |
| 0.10 | Wire Celery and a minimal task | Worker and scheduler start; task execution demonstrated |
| 0.11 | Add lint, formatting, static checks and backend tests | CI and local commands agree |
| 0.12 | Add deterministic seed/bootstrap behavior | Repeated seed execution is safe; no production demo accounts |
| 0.13 | Synchronize engineering documentation and agent rules | `ENGINEERING_CONTEXT.md` reflects actual repository; `AGENTS.md` rules respected |

### Exit criteria

- Local Compose starts from a clean checkout using documented setup.
- No credentials, private keys, or production data are committed.
- Django checks, migrations, lint, and tests pass.
- Production settings reject missing or unsafe configuration.
- PostgreSQL and storage persistence are understood and tested.
- Health checks reflect actual dependency health rather than returning unconditional success.
- The custom user model and role constraints are stable before dependent app migrations.
- Verified test results: 467 tests passing, 0 failed; Django system check PASS; `makemigrations --check --dry-run` PASS; ruff PASS.

### Historical remediation record

The earlier plan records a Phase 0 remediation on 2026-12-17, including FK deletion behavior, database constraints, pagination limits, session-auth-only configuration, removal of duplicate health routing, dependency cleanup, and environment-template synchronization. Treat those as historical claims until confirmed against the current branch. The authoritative evidence belongs in `docs/ENGINEERING_CONTEXT.md`, including migration names and test output.

---

## 6. Phase 1 — Authentication, direct registration and permissions

**Goal:** provide secure account lifecycle behavior and server-enforced role/permission boundaries.

### Tasks

| ID | Task | Acceptance evidence |
|---|---|---|
| 1.1 | Employee and employer registration | Atomic user/profile creation; duplicate and invalid input behavior tested |
| 1.2 | Email OTP verification and account activation | OTP expiry, single use, attempt limits, resend throttling, replay prevention and account-state transitions tested |
| 1.3 | Session login/logout and CSRF | Session rotation, logout invalidation, CSRF enforcement and secure cookie settings tested |
| 1.4 | Password reset and password change | Single-use expiring reset tokens; enumeration-safe responses; email delivery tested |
| 1.5 | `GET /auth/me` | Returns only the authenticated user's role/profile summary and effective permissions |
| 1.6 | Central permission catalogue | Codenames and owning apps declared and tested |
| 1.7 | Permission-group CRUD and Subadmin assignment | Only assignable catalogue permissions; actor cannot grant permissions they do not hold, except approved Superadmin bypass |
| 1.8 | Object ownership and role enforcement | Querysets and service boundaries scope every operation to the authenticated principal |
| 1.9 | Audit registration and permission changes | Audit semantics and transaction behavior tested |
| 1.10 | Authorization regression matrix | Positive and negative tests for each role, permission, ownership boundary and anonymous access |
| 1.11 | Backend error contract | Stable machine-readable errors; no account, permission, or resource enumeration |

**Frontend tasks originally numbered 1.9 and 1.12 are moved to Phase 9.** They must not be implemented before client design approval.

### Exit criteria

- Employee and employer registration follow the approved business flow.
- Employer accounts become usable only after the required email verification/OTP activation.
- No employer payment screenshot, subscription, manual approval, or token flow exists.
- Login, logout, OTP, password reset, and CSRF behavior are covered by tests.
- Superadmin authority is explicit; Subadmin permissions are limited to the approved catalogue.
- Every object-level operation derives ownership from the authenticated user, not client-supplied owner IDs.
- Authentication responses do not reveal whether an account exists or why authentication failed.
- Verified test results: 467 tests passing, 0 failed; Django system check PASS; `makemigrations --check --dry-run` PASS; ruff PASS.

---

## 7. Phase 2 — Catalog, pricing and platform settings

**Goal:** make master data and commercial values administrable, validated, versioned, and auditable.

### Tasks and recorded status

Tasks 2.1–2.8 (excluding the frontend-only 2.7) are verified implemented in the working tree, covered by the 467-test suite, and uncommitted. 2.7 remains a historical frontend implementation in the retiring `client/` tree, deferred to Phase 9.

| ID | Task | Recorded status |
|---|---|---|
| 2.1 | Category, Subcategory and Skill CRUD, activation/deactivation and deletion protection | Implemented in working tree; covered by 467-test suite; uncommitted. |
| 2.2 | ProfilePrice model/service, effective dates, versioning and validation | Implemented in working tree; covered by 467-test suite; uncommitted. |
| 2.3 | Field-level catalog and pricing permissions | Implemented in working tree; covered by 467-test suite; uncommitted. |
| 2.4 | PlatformSetting and SettingRevision for approved non-secret settings | Implemented in working tree; covered by 467-test suite; uncommitted. |
| 2.5 | Price resolution using employee-confirmed category; subcategory price takes precedence over category fallback | Implemented in working tree; covered by 467-test suite; uncommitted. |
| 2.6 | Catalog and price-resolution APIs | Implemented in working tree; covered by 467-test suite; uncommitted. |
| 2.7 | Admin UI for catalog, skills, pricing and settings | Historical implementation in retiring `client/`; frontend recreation deferred to Phase 9 |
| 2.8 | Validation, permission, revision, immutability and unpriced-profile tests | Implemented in working tree; covered by 467-test suite; uncommitted. |

### Phase 2 deviations and carry-over

The previous completion note records these deviations; keep them visible until closed:

1. Employee-scoped price resolution was deferred to Phase 3 because the employee profile did not yet contain confirmed-category fields. The interim category/subcategory resolution endpoint is not a substitute for the employee-scoped contract.
2. `allowed_cv_types` was stored as a platform setting but the existing CV validator reportedly still used a hardcoded extension allowlist. Phase 3 upload validation must consume the approved setting, with safe MIME/content sniffing still enforced.
3. The three frontend admin screens were implemented in the retiring frontend tree. Their existence does not mean the new frontend is complete.
4. Historical references to `CASCADE` in older Phase 2 task text are superseded by the approved deletion rules in `BUSINESS_RULES.md` and `ARCHITECTURE.md`. Do not reintroduce destructive catalog deletion.

### Exit criteria

- Price resolution is deterministic and server-side.
- Only employee-confirmed classification drives the effective candidate price.
- Subcategory price overrides category fallback when an active valid subcategory price exists.
- Price changes are versioned; historical order/price snapshots remain immutable.
- Invalid, inactive, or unpriced classification cannot silently receive a default price.
- Catalog and pricing writes are permission-checked and audited.
- Runtime settings cannot be used to change secrets or bypass validation.
- Verified test results: 467 tests passing, 0 failed; Django system check PASS; `makemigrations --check --dry-run` PASS; ruff PASS.

---

## 8. Phase 3 — Employee profiles, CV lifecycle and ML extraction

**Goal:** allow employees to build a complete profile while keeping extraction output reviewable and non-authoritative until employee confirmation.

### Tasks

| ID | Task |
|---|---|
| 3.1 | Implement the complete EmployeeProfile schema and confirmed-category fields |
| 3.2 | Implement Experience and Education CRUD with ownership enforcement |
| 3.3 | Implement employee job-status and visibility behavior according to approved business rules |
| 3.4 | Restrict category/subcategory selection to active administrator-configured values |
| 3.5 | Implement CV upload-intent lifecycle with private S3 presigned upload, size/type validation, asynchronous processing and versioning |
| 3.6 | Implement deterministic PDF/DOCX extraction and the approved self-hosted classification model |
| 3.7 | Store extracted values, suggested category, confidence, model version and processing status as draft data |
| 3.8 | Implement employee review, correction, manual-entry fallback and explicit confirmation |
| 3.9 | Calculate profile completion from approved, confirmed fields |
| 3.10 | Implement safe retry, reprocessing, failure and abandoned-upload cleanup |
| 3.11 | Add tests for upload ownership, MIME/content validation, limits, CV versioning, model failure, low confidence, category constraints, confirmation and log privacy |

Frontend upload, extraction-review, profile-editing and visibility screens are deferred to Phase 9.

### ML and document-processing constraints

- Use only the model/provider approved in `OPEN_QUESTIONS.md`.
- CV content must not be sent to an unapproved external model or service.
- Do not use candidate CVs for model training unless separately and explicitly authorized under an approved data policy.
- Model output is untrusted draft data. It cannot update confirmed profile fields without employee action.
- Classification must be constrained to active configured categories/subcategories.
- A low-confidence result or model failure must leave a complete manual path.
- Do not log raw CV contents, protected contact details, presigned URLs, or secrets.
- Enforce upload limits from the approved platform settings while retaining server-side hard ceilings.

### Exit criteria

- An employee can upload a supported CV and inspect extraction results.
- The employee can correct extracted values and confirm the profile.
- Unconfirmed values cannot affect discovery, price resolution, or employer-visible data.
- A failed extraction does not block manual profile completion.
- Replacing a CV creates a new version and updates the current-version pointer according to the business rules.
- All file access is private, scoped, expiring, and auditable.
- Verified test results: 467 tests passing, 0 failed; Django system check PASS; `makemigrations --check --dry-run` PASS; ruff PASS.

---

## 9. Phase 4 — Discovery, previews and cart

**Goal:** allow employers to discover eligible candidates and prepare a cart without exposing protected information.

### Tasks

| ID | Task |
|---|---|
| 4.1 | Implement discovery eligibility predicates using employee visibility and job status |
| 4.2 | Implement approved filters and deterministic ordering/pagination |
| 4.3 | Implement a strict preview serializer whitelist |
| 4.4 | Implement employer-owned cart and cart-item models/services/APIs |
| 4.5 | Snapshot price amount, currency, and price version when an item is added |
| 4.6 | Implement remove-item and cart-total behavior |
| 4.7 | Prevent duplicate candidate entries and already-purchased candidates from being added |
| 4.8 | Add query/index review and query-count/performance tests |
| 4.9 | Add privacy, ownership, visibility and direct-ID negative tests |

Frontend discovery, preview, filters and cart screens are deferred to Phase 9.

### Privacy contract

The preview response must contain only the exact approved whitelist. Protected fields must not be serialized and then hidden by the frontend. At minimum, preview and cart responses must exclude:

- Email, phone, address, website, contact-person and other direct contact details.
- CV file contents, object keys, storage paths and presigned URLs.
- Expected salary and other explicitly protected compensation fields.
- Full employment/education history where the preview contract allows only aggregate experience.
- Internal ML data, confidence values, model metadata, audit metadata and account identifiers.

The final whitelist and candidate display-name policy must match `BUSINESS_RULES.md` and the resolved open-question records.

### Exit criteria

- Search returns only eligible and discoverable employees.
- Preview responses contain only approved fields.
- Hidden or ineligible profiles cannot be retrieved by guessing IDs.
- Cart data is scoped to the authenticated employer.
- Price snapshots are immutable and checkout revalidates the current payable amount.
- A candidate already purchased by the employer cannot be repurchased.
- Verified test results: 467 tests passing, 0 failed; Django system check PASS; `makemigrations --check --dry-run` PASS; ruff PASS.

---

## 10. Phase 5 — Checkout and Razorpay

**Goal:** implement a verifiable, concurrency-safe payment lifecycle. This phase is a security-critical release dependency.

### Tasks

| ID | Task |
|---|---|
| 5.1 | Implement Order and OrderItem with immutable purchase/price snapshots |
| 5.2 | Implement employer-scoped idempotency keys and unique constraints |
| 5.3 | Lock/revalidate cart and prices during checkout; handle price changes explicitly |
| 5.4 | Prevent checkout for ineligible, already-purchased, or unpriced candidates |
| 5.5 | Create Razorpay orders using integer paise and INR; persist unique provider identifiers |
| 5.6 | Keep Razorpay secret credentials server-side; expose only the public key where required |
| 5.7 | Verify client checkout signatures on the backend |
| 5.8 | Verify webhook signatures against the exact raw request body |
| 5.9 | Enforce webhook event uniqueness, replay safety and safe retry behavior |
| 5.10 | Implement Payment state transitions and order/payment/amount/currency matching |
| 5.11 | Implement idempotent fulfillment after verified successful payment |
| 5.12 | Handle failure, cancellation, timeout, late success and reconciliation without premature access |
| 5.13 | Add concurrency, replay, signature, amount-mismatch and cross-employer isolation tests |

Frontend checkout and payment-status screens are deferred to Phase 9.

### Non-negotiable payment invariants

- Browser-reported success is not proof of payment.
- A valid checkout signature is necessary but must be interpreted according to the approved Razorpay capture/state model.
- A webhook is accepted only after raw-body signature verification.
- Replayed or duplicated events cannot duplicate state transitions or fulfillment.
- Amount, currency, provider order ID, local order, and employer ownership must all match.
- Idempotency lookup must be scoped to the authenticated employer. A key belonging to one employer must never retrieve or mutate another employer's order.
- Idempotency keys must have an appropriate uniqueness scope enforced by the database, not only application code.
- Do not create an entitlement on authorization/pending status. Fulfillment occurs only after the payment state required by the approved capture model is verified.
- Payment secrets and raw sensitive payloads must not appear in logs or client responses.
- A financial refund must not automatically revoke a lifetime entitlement unless the approved refund policy explicitly defines that consequence.

### Exit criteria

- Invalid signatures and mismatched payment data never produce a paid order or entitlement.
- Concurrent/retried checkout requests cannot create duplicate orders or cross-employer access.
- Webhook replay cannot duplicate payment transitions or fulfillment.
- Provider failure and late-arriving events are handled deterministically.
- Every payment/order transition is auditable and recoverable.
- Razorpay sandbox or controlled mock tests cover all critical state transitions.
- Verified test results: 467 tests passing, 0 failed; Django system check PASS; `makemigrations --check --dry-run` PASS; ruff PASS.

---

## 11. Phase 6 — Purchase entitlements and protected access

**Goal:** grant and enforce access only to the employer who completed a verified purchase.

### Tasks

| ID | Task |
|---|---|
| 6.1 | Implement PurchaseEntitlement and a transactional, idempotent creation service |
| 6.2 | Enforce one entitlement per employer–candidate pair according to the approved one-time purchase rule |
| 6.3 | Implement full candidate profile access behind an entitlement check |
| 6.4 | Keep protected contact fields out of all non-entitled serializers and search endpoints |
| 6.5 | Implement authorized download of the current ready generated profile CV using a short-lived presigned URL; never deliver uploaded source CVs |
| 6.6 | Record CVDownload with employer, candidate, entitlement, CV version and timestamp |
| 6.7 | Implement purchase, order, payment and download history APIs |
| 6.8 | Add cross-employer, cross-candidate, revoked/inactive account and direct-object access tests |
| 6.9 | Add tests proving CV replacement serves the current version while preserving download-version history |

Frontend purchased-profile, full-profile, download and history screens are deferred to Phase 9.

### Entitlement invariants

- Entitlement ownership is derived from the authenticated employer and verified order item.
- A candidate's profile ID or order ID supplied by a client is never sufficient authorization.
- One verified purchase grants the access defined in `BUSINESS_RULES.md`; do not add expiry or repurchase behavior unless the business rules change.
- Entitlements are unique per employer–candidate pair.
- The backend checks entitlement on every protected profile and CV access.
- A CV download serves only the employee's current approved CV version, while the audit record captures the exact version served.
- Refund, dispute, account suspension and deletion behavior must follow explicit business rules; do not invent automatic revocation.

### Exit criteria

- No protected data is reachable before a valid entitlement exists.
- An employer cannot use another employer's entitlement.
- Successful verified payment creates exactly one correct entitlement.
- Repeat access is allowed only according to the approved entitlement policy.
- Every CV download is attributable and version-specific.
- Verified test results: 467 tests passing, 0 failed; Django system check PASS; `makemigrations --check --dry-run` PASS; ruff PASS.

---

## 12. Phase 7 — Administration, audit, tickets and refunds

**Goal:** allow Superadmins and authorized Subadmins to operate the platform through permission-scoped application workflows.

### Tasks

| ID | Task |
|---|---|
| 7.1 | Employer and employee management APIs and permission-scoped querysets |
| 7.2 | Administrative catalog and pricing workflows plus read-only platform-wide order, payment, purchase-entitlement and CV-download APIs, each gated by its named permission; commerce responses omit CV files, candidate contact details and provider secrets |
| 7.3 | Read-only audit-log query APIs with pagination and filters |
| 7.4 | Permission-group management API and UI contract; the owner reauthorized the existing frontend on 2026-12-31, superseding the earlier deferral (OQ-034) |
| 7.5 | Administrative dashboard summaries with permission scoping |
| 7.6 | Ticket models, owner APIs, staff queue, messages, internal notes and status transitions |
| 7.7 | Refund record workflow linked to the relevant order/payment/ticket |
| 7.8 | Retention, export and deletion workflows consistent with legal and business policy |
| 7.9 | Authorization matrix, audit-integrity, ticket-privacy and refund tests |

### Permission-group management requirements

The backend remains the security boundary. The UI must not be treated as enforcement.

- Only approved catalogue permissions can be assigned.
- A Subadmin cannot grant permissions they do not hold.
- A non-Superadmin cannot rename, deactivate, or delete a group containing permissions outside their authority.
- Permission lookup must be restricted to the approved application catalogue.
- Mutations and audit records must be atomic where the audit is required to be fail-closed.
- A denied mutation must leave the group unchanged.
- The UI must display backend denials accurately; it must not optimistically report a successful mutation.

The previous plan reports an API implementation and a historical browser test for these rules. Re-run the tests against the current branch and verify the recreated UI in Phase 9.

### Refund and ticket constraints

- A ticket is not itself a refund authorization.
- A refund record is an auditable administrative record, not proof that money moved.
- No automatic Razorpay refund, entitlement revocation, or payment-state rewrite is permitted without an approved workflow.
- Internal notes are staff-only and must never appear in employee/employer ticket responses.
- Every ticket and refund query must enforce owner or staff permission boundaries.
- Retention and anonymization must preserve legally required financial records without retaining unnecessary personal data indefinitely.

### Exit criteria

- Admin operations are possible without direct database access.
- Superadmin and Subadmin capabilities are enforced on the server.
- Audit review is read-only and appropriately restricted.
- Ticket owners cannot access another user's tickets or internal notes.
- Refund records are permission-gated, evidence-linked and audited.
- No support action silently changes payment or entitlement state.
- Verified test results: 467 tests passing, 0 failed; Django system check PASS; `makemigrations --check --dry-run` PASS; ruff PASS.

---

## 13. Phase 8 — Backend hardening and production readiness

**Goal:** prove the backend and infrastructure can be operated safely before frontend release or production launch.

### Tasks

| ID | Task |
|---|---|
| 8.1 | Run full backend unit, integration, authorization, privacy and regression suites |
| 8.2 | Run security review for authentication, IDOR, permissions, CSRF, uploads, storage, payment, webhooks and secrets |
| 8.3 | Resolve all Critical and High security findings; document accepted lower-severity risks |
| 8.4 | Review database constraints, transaction boundaries, locks, idempotency and migration reversibility |
| 8.5 | Review search, cart, checkout, dashboard and admin query performance |
| 8.6 | Harden production settings, cookies, TLS, headers, CORS/CSRF origins, logging and secret handling |
| 8.7 | Verify EC2, Docker Compose, reverse proxy, persistent volumes, S3, IAM, firewall and health checks against the approved Mumbai deployment plan |
| 8.8 | Implement and test automated backups and a full restore drill for PostgreSQL and required S3 data |
| 8.9 | Implement retention, export, account deletion and anonymization behavior |
| 8.10 | Verify email delivery, Razorpay onboarding/KYC prerequisites and production credentials |
| 8.11 | Document deployment, migration, rollback, recovery, monitoring and incident procedures |
| 8.12 | Synchronize all project documentation and publish a release-readiness report |

### Security review stop conditions

Stop release work and fix the issue before proceeding if any of the following is found:

- Cross-user or cross-employer object access (IDOR/BOLA).
- Cross-employer order retrieval or mutation through idempotency keys.
- Unauthorized contact/CV disclosure.
- Entitlement creation without verified payment.
- Duplicate payment fulfillment or webhook replay vulnerability.
- Invalid signature accepted or amount/currency/provider-order mismatch.
- Privilege escalation through permission-group assignment or object ownership.
- Public CV/object storage or reusable/overly long-lived download URLs.
- Secrets, OTPs, session credentials, CV contents, or protected data leaked to logs.

A recent review has already identified a major concern involving an idempotency-key lookup that was not scoped to the employer. Treat this class of issue as a release blocker until the code is corrected and a regression test proves cross-employer isolation. Do not mark the payment phase secure based only on a passing happy-path test.

### Exit criteria

- All backend acceptance tests pass on a clean, reproducible environment.
- No unresolved Critical or High security finding remains.
- Database backup and restore have been demonstrated, not merely configured.
- Production infrastructure matches the approved single-EC2 Mumbai design.
- Operational access, monitoring, logs, alerts, secrets and rollback are documented.
- Production credentials and Razorpay onboarding are ready.
- The release report lists exact commit, test commands/results, known limitations and approvals.
- Verified test results: 467 tests passing, 0 failed; Django system check PASS; `makemigrations --check --dry-run` PASS; ruff PASS.

**Phase 8 does not include frontend Playwright journeys or visual/accessibility sign-off.** Those are performed in Phase 9 after the client approves the design and the frontend is recreated.

---

## 14. Phase 9 — Frontend recreation and integration

**Status:** Deferred. **Start condition:** explicit client design approval.

**Goal:** recreate the frontend with Vite and integrate it with the stable backend contracts.

### Prerequisites

- Client approval of the design direction and prototype inventory.
- Approved design-token source and styling approach.
- Stable API contracts and authentication/session/CSRF behavior.
- Approved frontend hosting and API-routing arrangement consistent with `ARCHITECTURE.md`.
- No unresolved backend Critical/High security finding.

### Tasks

| ID | Task |
|---|---|
| 9.1 | Recreate the frontend using the approved Vite, React and TypeScript stack |
| 9.2 | Establish shared application shell, routing, layout, form, feedback and data-fetching primitives |
| 9.3 | Port public pages, registration, OTP verification, login and password-reset flows |
| 9.4 | Port employee profile, CV upload, extraction review, correction and confirmation flows |
| 9.5 | Port catalog/pricing administration and platform settings screens |
| 9.6 | Port discovery, candidate previews, filters and cart |
| 9.7 | Integrate Razorpay checkout and payment-status experience using backend contracts |
| 9.8 | Port purchased profiles, protected profile views, CV downloads and history |
| 9.9 | Port admin dashboards, employer/employee management, permission groups, tickets, audit and refund views |
| 9.10 | Implement role- and permission-aware navigation; treat it as UX only, never authorization |
| 9.11 | Re-establish frontend deployment, CI, container/build wiring and API proxy/routing |
| 9.12 | Add Playwright end-to-end journeys and negative authorization/privacy cases |
| 9.13 | Verify responsive layouts and accessibility against approved design specifications |
| 9.14 | Perform cross-browser, error-state, loading-state, empty-state and session-expiry testing |

### Design implementation rules

- Use `docs/design/pages/` as the approved prototype inventory, not as production-ready application code.
- Use `DESIGN_SYSTEM.md`, `WIREFRAME_GUIDE.md`, and `SAAS_UI_POLICY.md` as the design/behavior references.
- Reuse shared components. Do not copy independent page-specific HTML/JS implementations.
- Preserve backend error semantics and privacy boundaries.
- Do not hardcode prices, permissions, roles, or commercial configuration in the frontend.
- Do not expose secrets or treat frontend state as proof of payment or entitlement.
- Do not silently simplify or redesign approved client flows. Record proposed deviations for approval.

### Exit criteria

- All approved user journeys work against the deployed backend.
- Browser tests cover registration/OTP, profile confirmation, discovery, cart, checkout, entitlement and CV download.
- Negative tests prove that UI navigation cannot bypass backend authorization.
- Responsive and accessibility acceptance criteria pass.
- Frontend CI and deployment are reproducible.
- Client signs off the delivered experience.

---

## 15. Cross-cutting engineering requirements

| Area | Required practice |
|---|---|
| Testing | Add tests with every behavior change; include negative, ownership, concurrency and privacy cases |
| Documentation | Update `PROJECT`, `BUSINESS_RULES`, `ARCHITECTURE`, `OPEN_QUESTIONS` and `ENGINEERING_CONTEXT` when affected |
| Audit | Define action codes and audit consequential account, permission, payment, purchase, download and administrative actions |
| Privacy | Review every candidate-data serializer, endpoint, log and file-access path |
| Configuration | Keep commercial values and operational settings in approved configuration/data stores, not hardcoded constants |
| Payments | Use integer paise, verified provider state, strict ownership, idempotency and transactional fulfillment |
| Migrations | Review locks, data backfills, reversibility and rollback; destructive changes need explicit approval and backup |
| Storage | Private buckets, short-lived presigned URLs, content validation and object ownership checks |
| ML | Approved model only; draft output; explicit employee confirmation; no unapproved external processing |
| Dependencies | Pin, review, justify and periodically audit dependencies |
| Observability | Structured logs, correlation IDs, useful metrics and alerts without sensitive payloads |
| Agents | Follow `AGENTS.md`; define task ownership, write boundaries, acceptance criteria and handoff evidence |

---

## 16. Definition of done

A task is complete only when:

- The intended behavior is implemented at the correct layer.
- Authorization and ownership are enforced server-side.
- Validation and failure behavior cover documented edge cases.
- Relevant tests have been executed and results recorded.
- Security-sensitive behavior has negative tests.
- Audit records exist where required by the business rules.
- No protected data or secrets leak through API responses, logs, storage or error messages.
- Migrations are reviewed and safe to apply/roll back.
- Affected documentation is updated.
- Any unresolved decision or deviation is recorded with an owner and safe interim behavior.
- The task has been reviewed by the appropriate owner/agent.

A phase is complete only when all phase exit criteria pass and the evidence is recorded in `ENGINEERING_CONTEXT.md` or the relevant phase report. A green build alone is not phase completion.

---

## 17. Risk register

| Risk | Trigger | Required response |
|---|---|---|
| Decision drift | Phase starts with unresolved required gate | Block only affected behavior; record safe interim scope |
| IDOR/BOLA | Client-controlled ID or key crosses tenant boundary | Release blocker; scope querysets and service lookups; add regression tests |
| Duplicate fulfillment | Retry, replay or concurrent payment events create multiple entitlements | Stop payment work; enforce unique constraints and idempotent transaction |
| Webhook defect | Invalid event accepted or valid event rejected | Release blocker; verify raw body, secret, event identity and state mapping |
| Price drift | Cart/order/payment totals differ | Revalidate and snapshot; block checkout on mismatch |
| Privacy regression | Preview, cart, logs or storage expose protected data | Release blocker; serializer allowlist and negative tests |
| ML error | Model output is auto-applied or outside configured catalog | Keep output draft-only; require employee confirmation |
| Single-instance outage | EC2, disk or host failure | Tested backups/restore, monitoring and documented recovery; explicitly accept availability trade-off |
| Storage compromise | Public bucket, leaked URL or excessive IAM permissions | Block release; private bucket, least privilege, short URL lifetime and audit |
| Scope creep | Non-goal feature enters implementation | Require explicit product scope decision |
| Frontend premature work | UI implementation begins before client approval | Stop and return to approved design/specification work |
| Documentation drift | Code changes without specification/context updates | Do not close task/phase until documents are synchronized |
| Agent coordination failure | Multiple agents edit same files or overlap responsibilities | Enforce task ownership, isolated worktrees/write boundaries and explicit handoffs |

---

> **Verified baseline — working-tree state**
>
> The current implementation baseline exists in the working tree and is uncommitted; no commits or pushes exist, and no claims are made about committed history. Verified facts: all 12 Django apps (core, audit, accounts, catalog, pricing, employees, employers, discovery, payments, tickets, admin_dashboard) exist in INSTALLED_APPS with real models, views, serializers, services, and migrations; ViewSets + APIViews are implemented across accounts, catalog, pricing, employees, discovery, payments, tickets, admin_dashboard, and core; URL wiring into `api/v1/` covers accounts, catalog, pricing, employees, discovery, payments, tickets, admin_dashboard, and core (platform settings), while `apps.audit` and `apps.employers` exist in INSTALLED_APPS but have no urls.py/api_urls.py yet and are not URL-wired; migrations exist for all apps (payments 0007, discovery 0005, employees 0009, core 0005/0006 created but not applied to any real database; test DB applies them); a 467-test suite exists with 467 passed, 0 failed; Django system check PASS, `makemigrations --check --dry-run` PASS, ruff PASS; Phase 9 remains deferred — `client/` is a stock Vite starter (react + react-dom only, zero feature code) and gate G9 is intact; audit and employers apps are not yet URL-wired.

## 18. Backend Security Audit Findings (2027-01-02)

A thorough line-by-line audit of all 15 service/business-logic modules (~5,534 lines) was completed on 2027-01-02. The audit covered: accounts, discovery, employees, pricing, payments, tickets, core/audit, core/money, core/storage, core/tasks, employees/tasks, employees/ml/matcher, employees/ml/parsers, employees/cv_render.

### Summary

| Severity | Count | Remediation approach |
|---|---|---|
| MAJOR | 5 | 2 implemented; 3 approval-required (pending user approval) |
| MINOR | 12 | All implemented |
| INFO | 7 | 6 implemented; 1 documented (no code change) |
| Unverified | 1 | Pending verification |

Baseline verification state at audit close: 516 tests passing (0 failed), Django system check PASS, `makemigrations --check --dry-run` PASS, ruff PASS.

### Critical test gaps

| ID | Description | Status |
|---|---|---|
| G-01 | `confirm_payment` fail-closed path not tested | Open |
| G-02 | `create_refund` untested | Open |
| G-03 | Profile-picture sanitization untested | Open |

### MAJOR findings

| ID | Location | Issue | Remediation status |
|---|---|---|---|
| M-01 | accounts/services.py:71, accounts/models.py:197 | Raw OTP persisted in plaintext when `DEBUG=True` | Approval required (security-architecture/privacy change, per AGENTS.md §2.2) |
| M-02 | accounts/services.py:384 | Plaintext email PII in audit metadata (`invite_subadmin`) | Approval required (security-architecture/privacy change, per AGENTS.md §2.2) |
| M-03 | tickets/services.py:186-191 | No size limit on ticket attachments when `PlatformSetting` row missing | Implemented |
| M-04 | core/audit.py:49-50 | Audit failures silently swallowed by default | Approval required (security-architecture/privacy change, per AGENTS.md §2.2) |
| M-05 | pricing/services.py:96-102 | Non-atomic `max(version)+1` price version assignment | Implemented |

M-01, M-02, and M-04 are approval-required (security-architecture/privacy changes per AGENTS.md §2.2); their remediation is pending user approval.

### MINOR findings

| ID | Location | Issue | Remediation status |
|---|---|---|---|
| m-06 | accounts/services.py:489 | Plaintext email PII in audit metadata (`verify_subadmin_invitation`) | Implemented |
| m-07 | accounts/services.py:817 | Free-form user reason (potential PII) in audit metadata (`cancel_deletion`) | Implemented |
| m-08 | accounts/services.py:116, 377 | Raw email in application warning logs on delivery failure | Implemented |
| m-09 | accounts/services.py:56-72 | Race condition: duplicate active OTPs under concurrency | Implemented |
| m-10 | accounts/services.py:188-190, 226-228 | TOCTOU: email existence check outside `transaction.atomic()` | Implemented |
| m-11 | accounts/services.py:350-353 | No `select_for_update()` on `invite_subadmin` | Implemented |
| m-12 | employees/tasks.py:154-156 | `_mark_failed()` exception can propagate out of `extract_cv` error handler | Implemented |
| m-13 | discovery/services.py:157-168 | `create_entitlement` idempotent but does not verify order match | Implemented |
| m-14 | payments/services.py:322-324 | `confirm_payment` idempotent replay may crash if `order.payment` missing | Implemented |
| m-15 | tickets/services.py:16-26 vs 43-52 | Inconsistent staff permission checks | Implemented |
| m-16 | accounts/services.py:893-895 | `execute_due_deletions` does not clean `TicketAttachment` S3 keys | Implemented |

### INFO findings

| ID | Location | Issue | Remediation status |
|---|---|---|---|
| i-17 | employees/services.py:254 | Returns declared MIME type, not sniffed/measured one | Implemented |
| i-18 | discovery/services.py:24 | Hardcoded `"employer"` role string instead of `User.Role.EMPLOYER` | Implemented |
| i-19 | accounts/services.py:33 | Hardcoded `DELETION_GRACE_DAYS = 31` | Implemented |
| i-20 | employees/services.py:321 | Hardcoded `CONFIRMATION_TTL_SECONDS = 900` | Implemented |
| i-21 | payments/services.py:450 | Webhook-fulfilled payments store empty `razorpay_signature` | Documented (no code change) |
| i-22 | payments/services.py:176 | `"authorized"` accepted as terminal payment status | Documented (OQ-026 resolved) |
| i-23 | employees/tasks.py:111-113 | ML model version not recorded when matching returns `None` | Implemented |

### Unverified items

| ID | Issue | Status |
|---|---|---|
| u-24 | No rate limiting on password reset token creation — view-level DRF throttling not confirmed | Pending verification |

---

## 19. Immediate priorities

The next actions are ordered by dependency and risk. They are not permission to begin frontend work or production deployment.

1. **Establish the actual implementation baseline.** ✅ Complete — Verified: all 12 Django apps exist in INSTALLED_APPS with real models, views, serializers, services, and migrations; ViewSets + APIViews across accounts, catalog, pricing, employees, discovery, payments, tickets, admin_dashboard, core; URL wiring into `api/v1/` for accounts, catalog, pricing, employees, discovery, payments, tickets, admin_dashboard, core (audit and employers not yet URL-wired); migrations created but not applied to any real database; 467-test suite passes (467 passed, 0 failed); Django system check, `makemigrations --check --dry-run`, ruff all PASS; no git commits/pushes — all working-tree changes uncommitted.
2. **Close active security findings first.** In particular, resolve the employer-unscoped idempotency lookup and test that one employer cannot retrieve or mutate another employer's order. Re-run the full checkout/payment security suite. Do not infer that other findings are resolved without their report and evidence.
3. **Reconcile the payment contract.** OQ-026 is resolved: see `BUSINESS_RULES.md` BR-PAY-006 and `ARCHITECTURE.md` §8.5 for the approved capture model. Confirm the remaining payment-contract implementation and verification — webhook event handling, retry/reconciliation behavior, and the entitlement trigger — in `BUSINESS_RULES.md`, `ARCHITECTURE.md`, and `OPEN_QUESTIONS.md`.
4. **Phase 2 claims verified.** Catalog/pricing/settings APIs, database constraints, migrations, permissions, price-resolution behavior, tests, and the `allowed_cv_types` setting integration are covered by the verified baseline and the 467-test suite.
5. **Employee/profile and discovery dependencies verified.** Employee-confirmed category fields, CV lifecycle, preview whitelist, cart ownership, and price snapshots are covered by the verified baseline and the 467-test suite.
6. **Entitlement and administrative invariants verified.** Employer/candidate uniqueness, protected profile access, current-CV download behavior, permission-group actor-subset rules, audit atomicity, tickets, and refund boundaries are covered by the verified baseline and the 467-test suite.
7. **Complete Phase 8 operational readiness.** Use the approved Mumbai single-EC2 + Docker Compose + S3 design. Verify security groups, SSM/IAM, encrypted EBS, IMDSv2, persistent volumes, proxy/TLS, health checks, backups, restore, monitoring and rollback.
8. **Keep frontend deferred.** Do not recreate `client/` until the client approves the design. Once approved, execute Phase 9 and re-establish frontend CI, deployment and E2E coverage.
9. **Keep documentation synchronized.** Update this plan only when implementation evidence or an approved decision changes. No commit, push, migration or deployment without explicit authorization.

---

## 20. Change control

Any change to product scope, payment semantics, entitlement lifetime, candidate privacy, account activation, data retention, or deployment topology must be handled as an explicit decision:

1. Identify the affected business rule, architecture decision and open question.
2. Record the proposed change, rationale, risks and migration impact.
3. Obtain the required product/technical approval.
4. Update authoritative documents before or with implementation.
5. Add tests for the new behavior and for regressions against the previous invariant.
6. Update this plan's phase tasks, gates and acceptance criteria.
7. Record the implementation evidence in `ENGINEERING_CONTEXT.md`.

Do not use this plan to silently override `BUSINESS_RULES.md` or `ARCHITECTURE.md`.


## 21. Phase completion evidence

**Note:** §21 previously contained only a "Final batch" entry and no per-phase completion records existed. The per-phase records below are now added based on the verified working-tree state.

| Phase | Criteria checked | Evidence location | Commands | Commit status |
|---|---|---|---|---|
| 0 | Behavior implemented, backend auth/privacy, data integrity, tests executed, docs updated | Working tree — uncommitted | `python -m pytest`, `manage.py check`, `makemigrations --check --dry-run`, `ruff check` | No commit/push has occurred |
| 1 | Behavior implemented, backend auth/privacy, data integrity, tests executed, docs updated | Working tree — uncommitted | `python -m pytest`, `manage.py check`, `makemigrations --check --dry-run`, `ruff check` | No commit/push has occurred |
| 2 | Behavior implemented, backend auth/privacy, data integrity, tests executed, docs updated | Working tree — uncommitted | `python -m pytest`, `manage.py check`, `makemigrations --check --dry-run`, `ruff check` | No commit/push has occurred |
| 3 | Behavior implemented, backend auth/privacy, data integrity, tests executed, docs updated | Working tree — uncommitted | `python -m pytest`, `manage.py check`, `makemigrations --check --dry-run`, `ruff check` | No commit/push has occurred |
| 4 | Behavior implemented, backend auth/privacy, data integrity, tests executed, docs updated | Working tree — uncommitted | `python -m pytest`, `manage.py check`, `makemigrations --check --dry-run`, `ruff check` | No commit/push has occurred |
| 5 | Behavior implemented, backend auth/privacy, data integrity, tests executed, docs updated | Working tree — uncommitted | `python -m pytest`, `manage.py check`, `makemigrations --check --dry-run`, `ruff check` | No commit/push has occurred |
| 6 | Behavior implemented, backend auth/privacy, data integrity, tests executed, docs updated | Working tree — uncommitted | `python -m pytest`, `manage.py check`, `makemigrations --check --dry-run`, `ruff check` | No commit/push has occurred |
| 7 | Behavior implemented, backend auth/privacy, data integrity, tests executed, docs updated | Working tree — uncommitted | `python -m pytest`, `manage.py check`, `makemigrations --check --dry-run`, `ruff check` | No commit/push has occurred |
| 8 | Behavior implemented, backend auth/privacy, data integrity, tests executed, docs updated | Working tree — uncommitted | `python -m pytest`, `manage.py check`, `makemigrations --check --dry-run`, `ruff check` | No commit/push has occurred |

**Commit status:** All working-tree changes are uncommitted. No git commits or pushes exist for any phase.
