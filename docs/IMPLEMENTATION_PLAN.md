# Twodots — Implementation Plan

**Document:** `docs/IMPLEMENTATION_PLAN.md`
**Project:** Twodots Recruitment & Talent Discovery Platform
**Status:** Pay-as-you-go/Razorpay plan — baseline governance retained; Phase 0 foundation and Phase 1 authentication implemented; Phase 2 (categories, pricing, platform settings) implemented — tasks 2.1–2.8 Done (§6)
**Companion documents:** `docs/PROJECT.md`, `docs/BUSINESS_RULES.md`, `docs/ARCHITECTURE.md`, `docs/OPEN_QUESTIONS.md`

---

## 1. Purpose and ground rules

This document sequences the build so that the platform's riskiest properties — Razorpay payment verification, duplicate-fulfillment prevention, purchase integrity, and candidate privacy — are correct before UI polish.

Rules:

1. Work follows the phases below; phases may overlap only where dependencies allow.
2. A phase is complete only when its **exit criteria** are met, tests are executed successfully, and affected documentation is updated.
3. Decisions in `docs/OPEN_QUESTIONS.md` are resolved at the gate that precedes the phase needing them. Undecided behavior is **not implemented by guesswork**; the feature stays partial and the gap is reported.
4. No production deployment, commit, or push without explicit request/authorization.
5. Each phase keeps the app runnable and migrations reversible unless a destructive change is explicitly approved.

**Status legend:** `Not started` · `In progress` · `Blocked (decision)` · `Done`

---

## 2. Phase summary

| Phase | Scope | Depends on | Primary gate |
|---|---|---|---|
| 0 | Foundation, environment, documentation, user model | — | Done |
| 1 | Authentication, direct employer registration, permission administration | 0 | G1 |
| 2 | Categories, skills, profile pricing, platform settings | 1 | G2 |
| 3 | Employee profiles, CV upload, ML extraction/categorisation, review and confirmation | 1, 2 | G4 |
| 4 | Candidate discovery, previews, price display, cart | 2, 3 | G5 |
| 5 | Checkout, Razorpay orders, verification, webhooks, payment state | 4 | G3 |
| 6 | Purchase entitlements, protected profiles, CV downloads, histories | 5 | G6 |
| 7 | Administrative management, audit review, tickets, refund records | 5, 6 | G7 |
| 8 | Hardening, E2E verification, deployment readiness | all | G8 |

Critical path: **0 → 1 → 2 → 3 → 4 → 5 → 6 → 8**. Phase 7 overlaps Phase 6 once order/payment data exists.

---

## 3. Decision gates

A gate is cleared when every listed item is resolved or explicitly deferred with documented interim behavior.

| Gate | Required before | Decisions |
|---|---|---|
| **G0** (resolved 2026-12-14) | Phase 0 code | OQ-007 env/secrets, OQ-008 SPA/API, OQ-009 session/CSRF, OQ-010 PostgreSQL, OQ-012 integer paise only, OQ-017 Vercel+AWS, OQ-021 docs in git, OQ-024 single environment, D15–D20. Token portion of OQ-012 superseded. |
| **G1** | Phase 1 code | Direct employer account creation approved. Remaining: OQ-022 preview API target, OQ-023 rewrite/session/CSRF and ALB-origin verification, permission-catalogue sign-off, E-code error-contract mapping (`SAAS_UI_POLICY.md` §8 → backend envelope), and confirmation that `wireframe.css` tokens are the prototype source of truth (`DESIGN_SYSTEM.md` §11). |
| **G2** | Phase 2/3 code | OBR-022 pricing authority/override rules and OQ-025 ML model/provider are resolved; remaining: OQ-006 NFR targets, OQ-014 upload limits, OQ-028 confidence/override UX. |
| **G3** | Phase 5 code | OQ-026 Razorpay mode/capture/status mapping. OBR-023 fee/GST treatment is resolved (platform-side costs, not buyer-facing line items). Razorpay credentials available for sandbox/mock testing. |
| **G4** | Phase 3 code | OBR-018 visibility approach (resolved), OBR-009 latest-CV rule (resolved), OQ-003 visibility toggles vs invariant, OQ-011/OQ-028 extraction fields, confidence, and override UX. |
| **G5** | Phase 4 code | OQ-004 preview field set, OQ-016 candidate name in preview, price-display contract. |
| **G6** | Phase 6 code | OBR-021 is resolved: one-time purchase, lifetime access, no repurchase. OBR-006/008/009 purchase-access and download rules are resolved; entitlement creation on verified payment is not gated. |
| **G7** | Phase 7 code | OBR-014 ticket scope, OBR-024 refund approval/evidence rules, OBR-016 permission assignability, OQ-013 retention. |
| **G8** | Phase 8 | OQ-015 email delivery, OQ-020 account deletion/export (resolved: 31-day grace + CSV export), OQ-027 Razorpay onboarding/KYC data collection, final commercial confirmation. |

Superseded gates: previous G2/G3/G6/G8 decisions about packages, QR/screenshot proof, manual approval, token expiry/carry-forward, repurchase/renewal, and unlock pricing are retained only as history in `docs/OPEN_QUESTIONS.md`.

---

## 4. Phase 0 — Foundation and governance

**Goal:** a clean, versioned, containerised, environment-driven baseline with the correct user model before feature schema exists.

### Tasks

| # | Task |
|---|---|
| 0.1 | Initialize/verify git baseline; `docs/` tracked; first commit only when explicitly requested |
| 0.2 | Add pinned server dependency manifests, including the Razorpay SDK once version compatibility is checked |
| 0.3 | Split settings into `base/dev/prod/test`; read secrets/hosts/database from environment |
| 0.4 | Add `.env.example` files covering database, Redis, S3, email, and Razorpay placeholders — no real secrets |
| 0.5 | Add Docker/Compose: Postgres 16, Redis, MinIO, API, worker, beat, client |
| 0.6 | Add S3/MinIO adapter with private buckets and presigned URL support |
| 0.7 | Add `client/vercel.json` with SPA fallback, `/api/*` rewrite placeholder, security headers |
| 0.8 | Create custom `accounts.User` with email login, role, active flags; set `AUTH_USER_MODEL` before first migration |
| 0.9 | Add `core` primitives: timestamps, paise helpers, storage validators, permission/audit helpers |
| 0.10 | Wire DRF, `/api/v1`, error envelope, `/healthz`; CORS disabled; session/CSRF rewrite settings |
| 0.11 | Add Celery app and a no-op task proving worker wiring |
| 0.12 | Add lint/format/test tooling and a baseline test |
| 0.13 | Add seed command for categories, skills, sample profile prices, admin accounts, demo users — no sample package |
| 0.14 | Keep agent/project docs synchronized with structure |

### Exit criteria

- `docker compose up` starts the local stack with no committed secrets.
- `manage.py check`, migrations, and baseline tests pass.
- Production settings fail fast on missing required configuration.
- `AUTH_USER_MODEL` is set and a superuser can log into Django admin.
- `/healthz` returns 200 and the Celery task completes.

### Phase 0 remediation (2026-12-17)

Phase 0 remediation pass completed; full audit in `docs/ENGINEERING_CONTEXT.md` §9.
Summary:

- FK `on_delete` corrections: `Subcategory.category` nullable with a custom
  `on_delete` that deactivates (not deletes) referencing subcategories and
  severs their FK; `ProfilePrice.category`/`subcategory` and the user FKs on
  `SubadminProfile`, `EmployeeProfile`, `EmployerProfile` use `PROTECT`.
- DB-level `CheckConstraint`s on `ProfilePrice` (scope type, positive price,
  INR currency, scope/references consistency) and on
  `EmployeeProfile.expected_salary_paise` (null or > 0).
- Pagination: default 20, max 50 (`apps.core.pagination.TwodotsPagination`).
- SimpleJWT removed (session auth only); `django-health-check` removed from
  requirements; `default_app_config` removed; duplicate `/api/v1/healthz`
  endpoint removed (only `/healthz` is canonical); `MEDIA_URL`/`MEDIA_ROOT`
  removed; local `.env` synchronized with `.env.example`; 0-byte
  `server/db.sqlite3` removed; migration header normalized.
- `client/vercel.json` gained a `/healthz` rewrite.

G1 decisions and OQ recommendations (OQ-015, OQ-022, OQ-023, OQ-029,
OQ-031, permission catalogue, E-code mapping, design token ownership) are
recorded in `docs/ENGINEERING_CONTEXT.md` §11-§14.

---

## 5. Phase 1 — Authentication, direct employer registration, permissions

**Goal:** every actor can authenticate, employers can register directly, and Subadmin authorization is permission-group driven on the backend.

### Tasks

| # | Task |
|---|---|
| 1.1 | Employee and employer registration endpoints; employer registration atomically creates `User` + `EmployerProfile` |
| 1.2 | Login/logout, session + CSRF, throttling, password change |
| 1.3 | Password reset request/confirm with single-use expiring tokens and configured email backend |
| 1.4 | `GET /auth/me` returning role and permissions for navigation |
| 1.5 | Central permission catalogue from `docs/ARCHITECTURE.md` §7.2 |
| 1.6 | Permission-group CRUD and Subadmin assignment APIs |
| 1.7 | Permission helper/DRF permission class and object-ownership checks |
| 1.8 | Audit entries for group/assignment changes and employer registration |
| 1.9 | Frontend public layout, login, both registration forms, password reset, role routing shell. **Design source:** port from `docs/design/pages/` prototypes (`landing`, `login`, `register`, `employee-register`, `employer-register`, `forgot-password`) into shared React components — do not copy per-page HTML/JS. Prototype gaps (reset-confirm page, Terms/Privacy, 404) are added in this phase; simplifications proposed in `docs/design/design-suggestion.md` are adopted only if decided there. Registration wizards are phased on the backend: account creation (+ employer shell) here, profile/CV steps in Phase 3 — skipping a wizard step must never block login |
| 1.10 | Authorization matrix tests for every endpoint added here |
| 1.11 | Verify sessions/CSRF through Vercel rewrite; document ALB restriction/fallback result |
| 1.12 | Design-implementation alignment: map backend error envelope to the `E001`–`E501` taxonomy (`SAAS_UI_POLICY.md` §8) without leaking hidden detail; extract shared frontend shell/UI-kit from `states-components.html`; confirm token source of truth and the Tailwind-vs-plain-CSS decision (`ARCHITECTURE.md` §4) |

### Exit criteria

- Employer accounts are usable immediately after registration without admin action.
- Each role reaches only permitted areas; Superadmin bypass works without group membership.
- Subadmin permissions are enforced server-side by parametrized tests.
- No public endpoints exist beyond the documented set.
- No pending employer state or approval endpoint exists.
- Auth/error responses match the `E201`/`E202`/`E301` shapes in `SAAS_UI_POLICY.md` §8 (no account/permission enumeration).

**Frontend settings port (TD-frontend-settings-001):** re-implemented the authenticated settings experience as a single role-adaptive `client/src/pages/SettingsPage.tsx` rendered inside `RoleShell` (sidebar + topbar + pagehead + content), replacing the `AuthSplit` split-screen `SettingsPanel`. `RoleShell` sidebar is now role-adaptive per wireframe (items, icons, badges/counts, `aria-current="page"`). Verified locally: `npm run build` PASS, `npm run lint` exit 0 (pre-existing warnings only). Remaining: container/visual verification (Phase 8.5).

---

## 6. Phase 2 — Categories, pricing, and platform settings

**Goal:** all commercial values and master data are administrable, validated, revisioned, and never hardcoded.

### Tasks

| # | Task | Status |
|---|---|---|
| 2.1 | `Category`, `Subcategory`, `Skill` CRUD with deactivation and `PROTECT` behavior. **Includes correcting the Phase 0 scaffold drift:** current `catalog`/`pricing` FKs use `CASCADE` (see `ARCHITECTURE.md` §6.4 known-drift note) — changed to `PROTECT`/deactivation before exposing admin CRUD | Done |
| 2.2 | `ProfilePrice` model/service with versioning, effective dates, validation, and active-scope rules | Done |
| 2.3 | Field-level permissions for category and price management | Done |
| 2.4 | `PlatformSetting` singleton + `SettingRevision` for upload limits, support email, non-secret settings | Done |
| 2.5 | Price-resolution service for employee-confirmed active categories, with admins as price authority and subcategory price overriding category fallback (OBR-022) | Done |
| 2.6 | Public/employer endpoints for categories and backend-resolved profile price | Done |
| 2.7 | Frontend admin screens for categories, skills, prices, settings; permission-aware | Done |
| 2.8 | Tests: validation bounds, permission splits, revisions, price-version immutability, unpriced-profile guard | Done |

### Exit criteria

- No hardcoded price or default fallback remains.
- Unauthorized roles and under-permissioned Subadmins are rejected on every write.
- Price/category changes create audit entries and revisions.
- Historical price versions remain readable and immutable.

**Phase 2 completion note (2026-12-25):** tasks 2.1–2.8 implemented and verified
(backend catalog/pricing/settings APIs + services, migrations `core` 0001/0002 and
`catalog`/`pricing` 0004, three frontend admin screens; 250 tests passed, frontend
lint/typecheck/build PASS — no live E2E run, Phase 8.1). Accepted deviations and
deferrals are recorded in `docs/phase2-spec.md` §"Implemented deviations": the
employee-scoped resolve endpoint (spec P5, `GET /pricing/resolve/{employee_id}/`)
is deferred to Phase 3 task 3.1 under OQ-032 (`docs/OPEN_QUESTIONS.md` §5) because
`EmployeeProfile` is still a Phase 1 shell without confirmed-category fields
(`server/apps/employees/models.py:10-15`); the implemented interim is the preview
endpoint `GET /pricing/resolve?category=&subcategory=&at=`
(`server/apps/pricing/views.py:187`). The `allowed_cv_types` setting is stored and
validated but not yet consumed by any upload validator (hardcoded
`{".pdf", ".docx"}` at `server/apps/core/validators.py:6`) — the Phase 3 CV upload
must read the setting (also tracked in OQ-032).

---

## 7. Phase 3 — Employee profiles, ML CV extraction, categorisation, and confirmation

**Goal:** employees can build a complete, discoverable profile through the approved flow: signup → upload CV → ML scan/extraction → category suggestion from administrator-configured categories → employee review/correction → final confirmation.

### Tasks

| # | Task |
|---|---|
| 3.1 | `EmployeeProfile` with structured fields, skills, jobs/experience, location, salary, category and confirmation fields |
| 3.2 | Experience/education CRUD |
| 3.3 | Job status and visibility per OBR-018 |
| 3.4 | Confirm that pre-listed categories/subcategories exist from Phase 2; employee may change suggestions only within active configured categories (OBR-025) |
| 3.5 | CV upload-intent flow, presigned S3, Celery validation, versioning, `is_current`, sha256 |
| 3.6 | Selected ML pipeline from OQ-025: deterministic PDF/DOCX parsing + self-hosted `sentence-transformers/all-MiniLM-L6-v2` constrained category matching; store draft fields, suggested category, model version, and confidence on `EmployeeCV`; no auto-apply |
| 3.7 | Employee review/correction flow: edit extracted details and category if needed, then give final confirmation; audit confirmed and changed values |
| 3.8 | Low-confidence/model-failure fallback: employee can fill fields and choose a category manually |
| 3.9 | Profile completion calculation and employee dashboard endpoint |
| 3.10 | Frontend upload status, extraction result, suggested category, correction UI, confirmation step, preferences/visibility screens |
| 3.11 | Tests: upload validation, versioning, draft never auto-applied, employee override within configured categories, confirmation required before pricing, model failure fallback, privacy in logs, ownership, hidden profiles |

**Carried over / not started:** a dedicated permission-group management UI screen is planned (Administration/Phase 7 task 7.4); Phase 2 did not build it — see 7.4. Phase 1 left the management API only, so Subadmin/permission-group management is exercised solely through the backend API (authoritative enforcement).

### Exit criteria

- Employee can register, upload a CV, review ML-extracted details and suggested category, correct them if needed, and confirm.
- Only confirmed fields and category become effective; unconfirmed suggestions cannot drive discovery or price.
- Only approved CV formats/sizes are accepted server-side.
- ML failure or low confidence leaves a working manual path.
- Visibility settings demonstrably affect discovery eligibility.
- Model selection is resolved in OQ-025; confidence/fallback/override UX must satisfy OQ-028 before full activation.

---

## 8. Phase 4 — Discovery, previews, and cart

**Goal:** employers find eligible candidates and build a priced cart without seeing protected data.

### Tasks

| # | Task |
|---|---|
| 4.1 | Discovery query service with visibility/job-state eligibility predicates |
| 4.2 | Filters: keyword/skill, category, subcategory, location, experience; deterministic ordering/pagination |
| 4.3 | Preview serializer whitelist per OQ-004/OQ-016, plus backend-provided price |
| 4.4 | Cart and cart-item models/APIs with ownership and duplicate protection |
| 4.5 | Add-to-cart price snapshot and price-version capture |
| 4.6 | Remove-item and cart-total endpoints; no protected fields in responses |
| 4.7 | Indexes/query optimization and query-count tests |
| 4.8 | Frontend search, filters, preview, price display, cart screen |
| 4.9 | Privacy tests: preview/cart contain no contact, CV, salary, or protected fields |

### Exit criteria

- Search returns only eligible, discoverable profiles.
- Preview responses expose exactly the approved field set.
- Cart items are employer-owned, unique, and price-snapshotted.
- Hidden profiles never appear and cannot be added by direct ID.

---

## 9. Phase 5 — Checkout and Razorpay payments

**Goal:** the financial core is correct, verifiable, and idempotent. This is the highest-risk phase and receives the most test depth.

### Tasks

| # | Task |
|---|---|
| 5.1 | `Order`/`OrderItem` models with immutable snapshots, status transitions, and idempotency key |
| 5.2 | Checkout service: cart lock, price revalidation, price-change response, already-purchased guard |
| 5.3 | Razorpay order creation with integer paise and `INR`; store unique provider order ID |
| 5.4 | Razorpay Checkout integration using only the public key in the browser |
| 5.5 | Checkout response signature verification on the backend |
| 5.6 | Webhook endpoint with raw-body signature verification, event-ID uniqueness, and safe error responses |
| 5.7 | `Payment` model and state machine; amount/currency/order matching |
| 5.8 | Idempotent fulfillment hook: create one entitlement per paid order item after verified payment; do not gate on unresolved expiry policy |
| 5.9 | Failure/cancellation/retry handling without granting access |
| 5.10 | Frontend checkout, payment status, order history screens |
| 5.11 | Tests: invalid signature, invalid webhook, replayed event, amount mismatch, concurrent checkout, provider failure rollback |

### Exit criteria

- A client-reported success without valid signature never changes payment state or grants access.
- Invalid or replayed webhooks do not create duplicate fulfillment.
- Order totals match Razorpay order amounts exactly in paise.
- Failed/cancelled payments leave no entitlement.
- Razorpay secrets are absent from client bundles, logs, and source.

---

## 10. Phase 6 — Purchase entitlements and protected access

**Goal:** paid profiles grant backend-enforced access, and every download is attributable.

### Tasks

| # | Task |
|---|---|
| 6.1 | `PurchaseEntitlement` model and creation service after verified payment; one purchase per employer–candidate pair, lifetime access, no expiry/repurchase (OBR-021) |
| 6.2 | Full candidate profile endpoint gated by active entitlement |
| 6.3 | Protected contact fields excluded from all other serializers |
| 6.4 | `CVDownload` logging and authorized presigned download endpoint |
| 6.5 | Employer purchase, order/payment, and download history endpoints |
| 6.6 | Frontend purchased-profiles, full profile, CV download, and history screens |
| 6.7 | Tests: no access before payment, cross-employer denial, cross-candidate denial, repeat access, CV version logging |
| 6.8 | Tests: refunded/inactive entitlement denies access once refund workflow is implemented |

### Exit criteria

- Protected profiles and CVs are unreachable without a valid entitlement, including by direct URL/ID.
- Successful verified payment creates the correct entitlement once.
- Every download is logged with employer, candidate, CV version, and entitlement.
- Lifetime access is enforced after one verified purchase; no expiry or repurchase flow exists (OBR-021).

---

## 11. Phase 7 — Administration, audit, tickets, refunds

**Goal:** Superadmin and permitted Subadmins operate the platform without database access.

### Tasks

| # | Task |
|---|---|
| 7.1 | Employer/employee management lists and detail views with permission scoping |
| 7.2 | Category/price management screens and order/payment/purchase views |
| 7.3 | Download history and audit-log viewer with filters; no mutation endpoints |
| 7.4 | **Permission-group management UI (planned, not started)** — first-class Superadmin/Subadmin list, create, edit, deactivate/delete for permission groups over the existing backend `PermissionGroupViewSet` (`server/apps/accounts/views.py:474-630`), which enforces catalogue membership + actor-subset (`_validate_group_codenames`, :59-84), a CURRENT-set guard preventing a non-superadmin from renaming/destroying a group containing permissions they do not hold (`_ensure_actor_may_manage_group`, :87-105), truthful rename audit, app_label-scoped permission lookups, and atomic fail-closed `permission_group.created/.updated/.deleted` audits (superadmin bypass). Not built: Phase 1 left the API only, and management is exercised solely through it (authoritative enforcement); `/app/admin/permission-groups` remains a Phase-1 placeholder. Acceptance: permission-aware list/create/edit/deactivate/delete, current-set guard shown as 403 with no mutation, truthful rename audit, catalogue-scoped codenames, fail-closed audit, server-side authorization (UI is not a security boundary). Inherit API verification: 281 backend tests green and a 25/25 real-browser e2e on build Y confirming the API boundary (403 denial on rename/destroy of a powerful group; positive-control rename of a self-contained group); re-verify through the UI. |
| 7.5 | Dashboard summaries for Superadmin/permitted Subadmins |
| 7.6 | Frontend permission-aware navigation driven by backend permissions |
| 7.7 | Tickets (OBR-014): models, owner APIs, staff queue/detail, messages, internal notes, status transitions, audit |
| 7.8 | Refund records (OBR-024): permission-gated, ticket-linked, audited manual workflow; no automatic money movement |
| 7.9 | Tests: every admin screen permission matrix, refund audit, ticket privacy, no forged payment/entitlement API |

### Exit criteria

- Admin workflows are available without shell/database access.
- Subadmin sees and does only what their groups allow; Superadmin sees everything.
- Refund/cancellation tickets never automatically change money or entitlements.
- Audit review is read-only, paginated, and complete for financial actions.

---

## 12. Phase 8 — Hardening and deployment readiness

**Goal:** production-conscious delivery with reproducible verification.

### Tasks

| # | Task |
|---|---|
| 8.1 | Playwright journeys: direct registration → profile/category → search → cart → Razorpay sandbox/mock → paid access → download |
| 8.2 | Full authorization and privacy regression run |
| 8.3 | Performance checks on search/cart/checkout/dashboards; index review |
| 8.4 | Security review: settings, cookies, CSRF, webhook signature, uploads, secrets, dependency audit |
| 8.5 | Accessibility and responsive verification against wireframes: execute the `DESIGN_SYSTEM.md` §9 WCAG 2.1 AA checklist (currently unverified) and the `WIREFRAME_GUIDE.md` responsive contract (360/390/768/1280px, no page-level horizontal scroll) against the React port, not the prototype |
| 8.6 | Deployment scripts/docs: Docker images, ECS task definitions, Vercel config, migrations, health checks, secrets wiring |
| 8.7 | Backup/restore procedure with tested restore drill (RDS + S3) |
| 8.8 | Retention implementation for orders, payments, webhook events, purchases, downloads, tickets, audit per OQ-013 |
| 8.9 | Final documentation synchronization and UAT script |
| 8.10 | Resolve or document deferral for OQ-015, OQ-020 (resolved: 31-day grace + CSV export), OQ-027, and refund policy details; OBR-023 fee/GST treatment is resolved as platform-side cost only |

### Exit criteria

- All critical journeys pass end-to-end on a clean database.
- No high-severity security finding remains unresolved.
- A restore from backup is demonstrated.
- Documentation matches implemented behavior and all open decisions are recorded.
- Deployment requires only documented steps and environment variables.

---

## 13. Cross-cutting workstreams

| Workstream | Practice |
|---|---|
| Testing | Every phase adds service, permission, and privacy tests; payment replay/concurrency tests are mandatory |
| Documentation | Update PROJECT/BUSINESS_RULES/ARCHITECTURE/OPEN_QUESTIONS in the same change as behavior |
| Audit coverage | New financial, purchase, permission, and access actions get action codes and audit entries |
| Privacy review | New candidate-data endpoints are checked against the preview/full-profile whitelist |
| Configuration | New commercial values go into settings/pricing tables, never code |
| Payment security | Secrets stay server-side; provider responses are verified; fulfillment is idempotent |
| Migrations | Reviewed for locking/reversibility; destructive changes need approval plus backup |
| Dependency hygiene | Pin, review, and justify each addition |

---

## 14. Definition of done

A task is done when:

- Behavior is implemented on the backend with authorization enforced.
- Validation/error handling cover documented edge cases.
- Relevant tests are written and executed successfully.
- Audit entries exist for consequential actions.
- No protected data is exposed through responses, logs, or files.
- Documentation affected by the change is updated.
- Any unresolved dependency on an open decision is reported explicitly.

A phase is done when its exit criteria are met and the app remains deployable from the current commit.

---

## 15. Risk register

| Risk | Trigger | Response |
|---|---|---|
| Decisions deferred too long | Gate item still open at phase start | Implement unaffected parts; keep gated behavior out of UI with explicit "policy pending" state |
| Duplicate payment fulfillment | Replayed webhook, retry, or concurrency failure | Stop feature work; fix idempotency first; add regression test |
| Webhook/signature defect | Invalid payload accepted or valid payload rejected | Treat as release blocker; verify raw body and secrets; test tampering |
| Price drift | Cart/order/payment amounts differ | Treat as release blocker; revalidate and snapshot prices |
| Privacy regression | Preview/cart response contains protected fields | Treat as release blocker |
| ML cost/privacy/accuracy issue | Unapproved external service, CV data used for training, or auto-applied wrong category | Use only the OQ-025 selected self-hosted model; resolve OQ-028; enforce draft-only output and employee confirmation |
| Scope creep | Jobs/ATS/AI/manual payment requested | Escalate for approval; do not implement |
| Single-developer bottleneck | Frontend/backend serialization | Keep phases independently testable; parallelize admin UI where possible |
| Documentation drift | Behavior change without doc update | Block phase completion until docs are synchronized |

---

## 16. Immediate next actions

**Planned carry-over (not started — do not forget):** a dedicated permission-group management UI (list, create, edit, deactivate/delete over the existing backend `PermissionGroupViewSet`) is **PLANNED / NOT STARTED** — Administration/Phase 7 task **7.4**; Phase 1 left the API only and no UI screen exists. Do not lose it in later-phase planning. See 7.4.

1. Confirm remaining G1 items: OQ-022 (preview API target), OQ-023 (rewrite/session/CSRF and ALB restriction verification), and sign off the permission catalogue.
2. Treat G2 pricing/ML model decisions as resolved (OBR-022, OQ-025); resolve OQ-028 confidence and override UX before Phase 3 activation.
3. Resolve G3 OQ-026 Razorpay mode/capture/status mapping and provision sandbox credentials; OBR-023 fee/GST treatment is resolved as platform-side settlement cost only.
4. Implement OBR-021 lifetime access (one purchase per employer–candidate pair, no expiry/repurchase).
5. Phase 0 is implemented and verified end-to-end (2026-12-15): custom `User`, env-driven base/dev/prod/test settings, Docker/Compose definitions, Postgres/Redis/MinIO wiring, seed command, and baseline tests. `docker compose up -d --build` starts the full stack (all services healthy; `/healthz` 200; S3 put/get and presigned POST/GET verified against local MinIO). MinIO's official community images were discontinued upstream (Oct 2025), so local Compose uses a pinned community `alpine/minio` build for synthetic-data development only; production storage remains AWS S3. The remaining Phase 0 clean-up items (model `clean()` message duplication, console-email fail-fast in prod settings, seed robustness, test-media path) were completed on 2026-12-15 with tests (30 passing). See `phase_0_progress.md` (2026-12-15 follow-ups) for details.
6. Keep docs in sync as each open decision is resolved. No commit, push, or deployment without explicit request.
