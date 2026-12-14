# Twodots — Implementation Plan

**Document:** `docs/IMPLEMENTATION_PLAN.md`
**Project:** Twodots Recruitment & Talent Discovery Platform
**Status:** Baseline approved 2026-12-14 (G0 decisions resolved)
**Companion documents:** `docs/PROJECT.md`, `docs/BUSINESS_RULES.md`, `docs/ARCHITECTURE.md`, `docs/OPEN_QUESTIONS.md`

---

## 1. Purpose and ground rules

This document sequences the build so that the platform's riskiest properties — payment approval, token accounting, and candidate privacy — are correct before UI polish.

Rules:

1. Work follows the phases below; phases may overlap only where the dependency table allows.
2. A phase is complete only when its **exit criteria** are met, tests are executed successfully, and affected documentation is updated.
3. Decisions in `docs/OPEN_QUESTIONS.md` are resolved at the decision gate that precedes the phase that needs them. Undecided behavior is **not implemented by guesswork**; the feature stays partial and the gap is reported.
4. No production deployment, commit, or push without explicit request/authorization.
5. Each phase keeps the app runnable and migrations reversible unless a destructive change is explicitly approved.

**Status legend:** `Not started` · `In progress` · `Blocked (decision)` · `Done`

---

## 2. Phase summary

| Phase | Scope | Depends on | Primary decision gate |
|---|---|---|---|
| 0 | Foundation, environment, documentation, user model | — | G0 (resolved 2026-12-14) |
| 1 | Authentication, roles, permission administration | 0 | G1 |
| 2 | Platform configuration and catalogue | 1 | G2 |
| 3 | Employer registration, payment proof, approval, token ledger | 2 | G3 |
| 4 | Employee profiles, CV upload and basic extraction | 1 (parallel with 2–3) | G4 |
| 5 | Candidate discovery and previews | 3, 4 | G5 |
| 6 | Unlock, protected profile, CV download, histories | 5 | G6 |
| 7 | Administrative management surfaces and audit review | 3, 6 | G7 |
| 8 | Hardening, end-to-end verification, deployment readiness | all | G8 |

A useful critical path: **0 → 1 → 2 → 3 → 5 → 6 → 8**. Phase 4 can run in parallel with 2–3 once authentication exists. Phase 7 partially overlaps Phase 6 but its payment/token views depend on Phase 3.

---

## 3. Decision gates

Decisions are tracked in `docs/OPEN_QUESTIONS.md`. A gate is cleared when every listed item is resolved or explicitly deferred with a documented interim behavior.

| Gate | Required before | Decisions |
|---|---|---|
| **G0** (resolved 2026-12-14) | Phase 0 code | OQ-007 (env/secrets), OQ-008 (SPA/API), OQ-009 (session/CSRF), OQ-010 (PostgreSQL), OQ-012 (paise/tokens), OQ-017 (Vercel+AWS), OQ-021 (docs in git), containerisation, D15–D20. Remaining: OQ-024 (env tiers/AWS account). |
| **G1** | Phase 1 code | OQ-001 resolved (status-only pending access) and OQ-019 resolved (all-requests queue). Remaining: OQ-022 (preview API target), OQ-023 (rewrite/ALB restriction verification), final permission-catalogue sign-off. |
| **G2** | Phase 2 code | OBR-003 (when package is selected), OBR-005 (package snapshot policy), OBR-004 (QR/config snapshot policy), OQ-006/OQ-014 (file-size limits and NFR targets) |
| **G3** | Phase 3 code | OBR-001/OBR-002/OBR-015 (rejected resubmission, pending edits), OBR-017 (verification note requirement), OQ-002 (company document upload), OQ-015 (email delivery) |
| **G4** | Phase 4 code | OBR-018/OQ-003 (visibility options and whether unlock protections are employee-toggleable), OQ-011 (CV parsing details) |
| **G5** | Phase 5 code | OQ-004 (preview field set), OQ-016 (candidate name in preview) |
| **G6** | Phase 6 code | OBR-006 (repeat unlock), OBR-007 (access expiry), OBR-008 (download limits), OBR-009 (CV replacement), OBR-020 (unlock price changes) |
| **G7** | Phase 7 code | OBR-016 (Subadmin token adjustments), OQ-013 (retention), remaining admin scope confirmations |
| **G8** | Phase 8 | OBR-010/OBR-011/OBR-012/OBR-013/OBR-014/OBR-019 (token expiry, carry-forward, multiple packages, renewal, refunds, expired-subscription access), OQ-020 (account deletion/export) |

---

## 4. Phase 0 — Foundation and governance

**Goal:** a clean, versioned, containerised, environment-driven baseline with the correct user model, before any feature schema exists.

### Tasks

| # | Task | Notes |
|---|---|---|
| 0.1 | Initialize git history and commit the baseline (scaffold + docs) | `docs/` un-ignored (OQ-021 resolved); first commit requires explicit instruction |
| 0.2 | Add server dependency manifests (`server/requirements.txt`, `server/requirements-dev.txt`) | Pin Django, DRF, psycopg, django-environ, Celery, boto3, pytest stack |
| 0.3 | Split settings into `settings/{base,dev,prod,test}.py`; read secrets/hosts/database from environment | Remove committed `SECRET_KEY`; `DEBUG` default false; fail fast in prod |
| 0.4 | Add root/client/server `.env.example` files and document every variable | No real secrets; production values come from AWS Secrets Manager |
| 0.5 | Add containerisation: `server/Dockerfile`, `client/Dockerfile` (dev), `docker-compose.yml` | Compose services: `db` (Postgres 16), `redis`, `minio`, `api`, `worker`, `beat`, `client` |
| 0.6 | Add MinIO bucket/bootstrap and S3 storage adapter config | Same boto3 code path locally and in production; buckets private |
| 0.7 | Add `client/vercel.json` (SPA fallback + `/api/*` rewrite placeholder + security headers) | Vercel builds the client from source; Dockerfile is for local parity |
| 0.8 | Create the `accounts` app with custom `User` (email login, role, active flags), set `AUTH_USER_MODEL` | **Must precede the first migration** |
| 0.9 | Add shared primitives in `core`: timestamps, paise helpers, file/storage validators, permission helper, audit helper | |
| 0.10 | Wire DRF, `/api/v1` routing, error envelope, `/healthz` | CORS disabled; CSRF/session settings compatible with the Vercel rewrite |
| 0.11 | Add Celery app and a no-op task to prove worker wiring | `worker` and `beat` services start cleanly |
| 0.12 | Add lint/format/test tooling (ruff, black, pytest-django) and a baseline test | |
| 0.13 | Add seed command (categories, skills, sample package, admin account) marked non-production | |
| 0.14 | Update `.opencode`/agent docs if the project layout changes | Keep sources of truth current |

### Exit criteria

- `docker compose up` starts the local stack (db/redis/minio/api/worker/beat/client) with no committed secrets.
- `manage.py check`, migrations, and the baseline test suite pass inside the container/venv.
- The server runs with environment-provided configuration only; missing required prod settings fail fast.
- `AUTH_USER_MODEL` is set, and a superuser can log into Django admin.
- `/healthz` returns 200 and a Celery no-op task completes.
- Documentation reflects any structural change.

### Risks

- Changing the user model after feature migrations is expensive; task 0.7 is non-negotiable.
- Git history starting late means the first commit is large; acceptable for a scaffold.

---

## 5. Phase 1 — Authentication, roles, and permission administration

**Goal:** every actor can authenticate, and Subadmin authorization is genuinely permission-group driven on the backend.

### Tasks

| # | Task |
|---|---|
| 1.1 | Registration endpoints: employee, employer (creates `User` + pending `EmployerRequest`; see OQ-001) |
| 1.2 | Login/logout, session + CSRF, throttling, password change |
| 1.3 | Password reset request/confirm with single-use expiring tokens and email delivery |
| 1.4 | `GET /auth/me` returning role and employer status; pending-employer redirect contract |
| 1.5 | Permission catalogue in `permissions.py` (codenames from ARCHITECTURE §7.2) |
| 1.6 | Permission group CRUD and Subadmin assignment APIs (`manage_permission_groups`, `manage_subadmins`) |
| 1.7 | Permission enforcement helper + DRF permission class; object-ownership checks |
| 1.8 | Audit entries for group creation/updates and Subadmin assignment changes |
| 1.9 | Frontend: public layout, login, both registration forms, forgot/reset password, role routing shell |
| 1.10 | Authorization matrix tests for every endpoint added in this phase |
| 1.11 | Restricted pending-employer access surface (status + payment config + proof upload) per OQ-001 |

### Exit criteria

- Each role reaches only its own area; Superadmin bypass works without group membership.
- Subadmin permissions are enforced server-side and proven by parametrized tests.
- Pending employer cannot reach the employer dashboard or discovery.
- Password reset works end-to-end with the configured email backend.
- No endpoint is accessible to an unauthenticated user except the documented public set.

---

## 6. Phase 2 — Platform configuration and catalogue

**Goal:** commercial values and master data are administrable, validated, revisioned, and never hardcoded.

### Tasks

| # | Task |
|---|---|
| 2.1 | `PlatformSetting` singleton + `SettingRevision` with typed fields, validation, cache invalidation |
| 2.2 | Settings APIs with field-level permissions (QR, instructions, unlock cost, file limits) |
| 2.3 | QR image upload with magic-byte/size validation and atomic replacement |
| 2.4 | `Package` CRUD with activation/deactivation, price/token/validity permission split, audit |
| 2.5 | Category/subcategory/skill CRUD with deactivation and `PROTECT` behavior |
| 2.6 | Public/pending payment config endpoint returning current QR + instructions |
| 2.7 | Snapshot helpers for packages and payment configuration (used by Phase 3) |
| 2.8 | Frontend: admin settings, package management, categories/skills screens (Superadmin first, permission-aware for Subadmin) |
| 2.9 | Tests: validation bounds, permission splits, revision history, snapshot immutability |

### Exit criteria

- Every value listed in PROJECT.md §7 and BUSINESS_RULES BR-SUB/BR-QR is database-driven and editable through the API.
- Unauthorized roles and under-permissioned Subadmins are rejected on every write.
- Configuration changes produce audit entries and revisions.
- No hardcoded price, token amount, unlock cost, QR path, or file limit remains in code.
- Historical snapshot behavior is unit-tested.

---

## 7. Phase 3 — Employer registration, payment proof, approval, and token ledger

**Goal:** the financial core. This is the highest-risk phase and receives the most test depth.

### Tasks

| # | Task |
|---|---|
| 3.1 | `EmployerRequest` model with status enum, snapshots, constraints, one-way transitions |
| 3.2 | `PaymentProof` upload via presigned S3 intent (JPG/PNG, size limit, sha256, immutable after validation) |
| 3.3 | `PaymentVerification` and decision fields (reviewer, timestamps, note, reason) |
| 3.4 | `TokenWallet` + `TokenTransaction` ledger with constraints, idempotency keys, reconciliation command |
| 3.5 | Approval service: atomic activation + profile + subscription + credit + verification + audit |
| 3.6 | Rejection service: locked transition, required reason, audit, no credit |
| 3.7 | Verification queue/detail APIs scoped by `view_employer_requests` |
| 3.8 | Employer status/proof endpoints for pending users |
| 3.9 | Tests: double approval, concurrent approval, forced failure rollback, rejection, snapshot preservation, ledger invariant, permission checks |
| 3.10 | Frontend: employer registration with package/payment step (per OBR-003), proof upload, pending status; admin queue and review screen |
| 3.11 | Documentation: record resolved decisions affecting the request lifecycle |

### Exit criteria

- Approval credits tokens exactly once under concurrent and repeated requests; rejection credits nothing.
- A failure mid-approval leaves no partial financial state.
- Wallet balance equals ledger sum in every test scenario; negative balance is rejected at the database level.
- Package and payment configuration used by a request remain historically identifiable after configuration changes.
- Every decision is attributable to a permitted administrator with timestamp and note/reason.
- Pending employers still cannot access discovery or the employer dashboard.

---

## 8. Phase 4 — Employee profiles, CV upload, and basic extraction

**Goal:** employees can build a complete, discoverable profile with a reviewed CV auto-fill.

### Tasks

| # | Task |
|---|---|
| 4.1 | `EmployeeProfile` with structured fields, skills, location, experience, salary, category |
| 4.2 | Experience/education CRUD |
| 4.3 | Job status and visibility preferences per OBR-018 |
| 4.4 | CV upload-intent flow (presigned S3), validation in Celery, versioning, `is_current`, private storage, sha256 |
| 4.5 | Basic extraction (pdfplumber/python-docx) in Celery with page/time caps; draft-only output |
| 4.6 | Review-and-apply flow: employee edits draft, then explicitly saves |
| 4.7 | Profile completion calculation and employee dashboard endpoint |
| 4.8 | Frontend: dashboard, profile form, CV upload status (queued/validated/parsed), extracted-details preview, preferences/visibility screens |
| 4.9 | Tests: upload validation, versioning, parse failure fallback, draft never auto-applied, ownership enforcement, presigned flow |

### Exit criteria

- An employee can register, complete a profile, upload a CV, review extracted fields, and save.
- Only PDF/DOCX within the configured limit are accepted; invalid files are rejected server-side.
- Extraction failure leaves the employee with a working manual path and a clear message.
- Visibility settings demonstrably affect discovery eligibility (verified against the Phase 5 predicate).
- Employees cannot access another employee's data.

### Parallelism

Phase 4 depends only on Phase 1. It can proceed alongside Phases 2–3 with a separate developer or after the Phase 3 gate if staffing is single-threaded.

---

## 9. Phase 5 — Candidate discovery and previews

**Goal:** approved employers can find eligible candidates and see a deliberately limited preview.

### Tasks

| # | Task |
|---|---|
| 5.1 | Discovery query service with visibility/job-state eligibility predicates |
| 5.2 | Filters: keyword/skill, category, location, experience range; deterministic ordering; pagination |
| 5.3 | Preview serializer whitelist per OQ-004/OQ-016 |
| 5.4 | Approved-employer authorization gate on all discovery endpoints |
| 5.5 | Indexes and query optimization for the filter set; query-count tests |
| 5.6 | Frontend: candidate search screen with filters, result table, preview detail |
| 5.7 | Privacy tests: preview responses contain no contact, CV, salary, or protected fields; hidden profiles never appear |

### Exit criteria

- Search returns only eligible, discoverable profiles.
- Preview endpoints expose exactly the approved field set — verified by response assertions, not UI review.
- Pending/rejected employers receive 403 on all discovery endpoints.
- Pagination and filters behave predictably with empty and large result sets.
- Page performance meets the agreed target under seed data.

---

## 10. Phase 6 — Unlock, protected profile, CV download, and histories

**Goal:** token-priced access with correct accounting, enforced privacy, and complete history.

### Tasks

| # | Task |
|---|---|
| 6.1 | `Unlock` model and unlock service per the approved repeat-access policy (OBR-006) |
| 6.2 | Cost display endpoint (current configured cost) and confirmation contract |
| 6.3 | Atomic debit with wallet lock, insufficient-balance rejection, idempotency key |
| 6.4 | Full candidate profile endpoint gated by valid unlock |
| 6.5 | `CVDownload` logging and authorized streaming download endpoint |
| 6.6 | Employer token balance, token transaction history, download history endpoints |
| 6.7 | Frontend: unlock confirmation, full profile view, CV download, token history and download history screens |
| 6.8 | Tests: concurrent unlocks, insufficient balance, repeated unlock behavior, cost snapshot, unauthorized download attempts, download logging |
| 6.9 | Ledger reconciliation test against unlock history |

### Exit criteria

- Unlock cost is read from configuration and recorded per unlock; historical charges never change.
- Concurrent unlock attempts cannot produce a negative or inconsistent balance.
- Insufficient balance blocks the unlock with no deduction.
- Protected contact data and CVs are unreachable without a valid unlock, including by direct URL.
- Every download is recorded and attributable to an unlock.

---

## 11. Phase 7 — Administrative management and audit surfaces

**Goal:** Superadmin and permitted Subadmins can operate the platform without database access.

### Tasks

| # | Task |
|---|---|
| 7.1 | Employer/employee management lists and detail views with permission scoping |
| 7.2 | Payment request and payment history views with proof access controls |
| 7.3 | Subscription and token views; manual adjustments with required reason and idempotency (OBR-016) |
| 7.4 | Download history view |
| 7.5 | Audit log viewer with filters (date, actor, action) and no mutation endpoints |
| 7.6 | Subadmin and permission-group management UI (if not fully delivered in Phase 1) |
| 7.7 | Dashboard summaries for Subadmin and Superadmin (counts, pending actions) |
| 7.8 | Frontend permission-aware navigation driven by backend-returned permissions |
| 7.9 | Tests: every admin screen's permission matrix, manual adjustment audit, proof access restriction |

### Exit criteria

- Administrative workflows from SRS §3.4–3.5 are available without shell/database access.
- A Subadmin sees and can do only what their groups allow; a Superadmin sees everything.
- Manual token adjustments always carry a reason, an actor, and a ledger entry.
- Audit review is read-only and paginated.

---

## 12. Phase 8 — Hardening, E2E verification, and deployment readiness

**Goal:** production-conscious delivery with reproducible verification.

### Tasks

| # | Task |
|---|---|
| 8.1 | Playwright suites for critical journeys (registration → approval → search → unlock → download; employee CV flow) |
| 8.2 | Full authorization and privacy regression run |
| 8.3 | Performance checks on search and dashboards with seed data; index review |
| 8.4 | Security review: settings, cookies, CSRF, uploads, error leakage, dependency audit |
| 8.5 | Accessibility and responsive verification against wireframes |
| 8.6 | Deployment scripts/docs: Docker images, ECS task definitions, Vercel config, migrations, health checks, secrets wiring |
| 8.7 | Backup and restore procedure with a tested restore drill (RDS + S3) |
| 8.8 | Retention policy implementation for files/history per OQ-013 (S3 lifecycle + DB retention job) |
| 8.9 | Final documentation synchronization and UAT script for stakeholder sign-off |
| 8.10 | Resolve final commercial policy decisions (token expiry, renewals, refunds) or document deferral |

### Exit criteria

- All critical journeys pass end-to-end on a clean database.
- No high-severity finding from the security review remains unresolved.
- A restore from backup is demonstrated.
- Documentation matches implemented behavior, and every remaining open decision is recorded with its interim behavior.
- Deployment requires only the documented steps and environment variables.

---

## 13. Cross-cutting workstreams

These run throughout, not as a final phase.

| Workstream | Practice |
|---|---|
| Testing | Every phase adds service, permission, and privacy tests; financial concurrency tests are mandatory |
| Documentation | Update PROJECT/BUSINESS_RULES/ARCHITECTURE/OPEN_QUESTIONS in the same change as behavior |
| Audit coverage | Any new administrative, financial, or permission-changing action gets an action code and audit entry |
| Privacy review | Any new endpoint returning candidate data is reviewed against the whitelist rule |
| Configuration | Any new commercial value goes into settings, never code |
| Migrations | Reviewed for locking and reversibility; destructive changes need approval plus backup |
| Dependency hygiene | Pin, review, and justify each addition |

---

## 14. Definition of done (per task and phase)

A task is done when:

- The behavior is implemented on the backend with authorization enforced.
- Validation and error handling cover the documented edge cases.
- Relevant tests are written and executed successfully.
- Audit entries exist for consequential actions.
- No protected data is exposed through responses, logs, or files.
- Documentation affected by the change is updated.
- Any unresolved dependency on an open decision is reported explicitly.

A phase is done when its exit criteria are met and the app remains deployable from the current commit.

---

## 15. Risk register (delivery view)

| Risk | Trigger | Response |
|---|---|---|
| Decisions deferred too long | Gate items still open at phase start | Implement unaffected parts; keep gated behavior out of the UI with an explicit "policy pending" state |
| Token accounting defects | Any test failure in ledger invariants | Stop feature work; fix integrity first; add regression test |
| Privacy regression | Any preview response containing protected fields | Treat as a release blocker |
| Scope creep | Requests for jobs/ATS/AI | Escalate for approval; do not implement |
| Single-developer bottleneck | Phase 4 serialization | Keep Phase 4 independently testable; parallelize admin UI work |
| Documentation drift | Behavior change without doc update | Block phase completion until docs are synchronized |

---

## 16. Immediate next actions

1. Resolve **G0** decisions so Phase 0 can start (OQ-007, OQ-008, OQ-009, OQ-010, OQ-012, OQ-021).
2. Approve or amend `docs/ARCHITECTURE.md` decisions D1–D14.
3. Resolve **G1** decisions in the same session if possible (OQ-001, OQ-019, permission catalogue).
4. Initialize git history and commit the documentation set as the project baseline.
5. Begin Phase 0 with the custom `User` model and environment-driven settings.
