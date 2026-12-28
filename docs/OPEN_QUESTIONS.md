# Twodots — Open Questions and Pending Decisions

**Document:** `docs/OPEN_QUESTIONS.md`
**Project:** Twodots Recruitment & Talent Discovery Platform
**Status:** Active decision register — baseline approved 2026-12-14, pay-as-you-go/Razorpay amendment approved 2026-12-14
**Companion documents:** `docs/PROJECT.md`, `docs/BUSINESS_RULES.md`, `docs/ARCHITECTURE.md`, `docs/IMPLEMENTATION_PLAN.md`

---

## 1. Purpose and protocol

This document is the single operational tracker for unresolved product, business, and technical decisions.

- `OBR-###` items originate from `docs/BUSINESS_RULES.md` §17 and retain those IDs where the underlying decision still matters.
- `OQ-###` items are project, SRS-clarification, and technical decisions introduced during documentation and architecture work.
- `D##` items are architecture decisions in `docs/ARCHITECTURE.md` §2.
- Each active item states a recommendation, the implementation gate it blocks, and its status.

**Status values:** `Open` · `In discussion` · `Resolved` · `Resolved with revised wording` · `Deferred (interim behavior documented)` · `Superseded`

**To resolve an item:**

1. Record the decision and date in §7 (Decision log).
2. Change its status here and, where applicable, the status of the matching architecture decision in `docs/ARCHITECTURE.md`.
3. Update `docs/BUSINESS_RULES.md` and/or `docs/PROJECT.md` if the decision changes approved behavior.
4. Remove the item from its decision gate in `docs/IMPLEMENTATION_PLAN.md`.

**Rule:** implementation must not invent an answer. Where a decision is pending, the affected behavior stays unimplemented or explicitly disabled, and the gap is reported.

---

## 2. Approved baseline and pay-as-you-go amendment

### 2.1 Approved baseline (2026-12-14)

The project owner approved the following baseline. These items are closed; implementation must follow them.

| ID | Decision | Resolution | Architecture |
|---|---|---|---|
| OQ-007 | Configuration and secrets | Environment-driven settings via `django-environ`, split `base/dev/prod/test`, `.env.example`, fail-fast validation; AWS Secrets Manager → ECS task environment in production; committed scaffold `SECRET_KEY` rotated | D18 |
| OQ-008 | Application shape | Django REST API + React SPA | D1 |
| OQ-009 | Authentication | Django sessions + CSRF, first-party cookies behind the Vercel rewrite | D2 |
| OQ-010 | Database | PostgreSQL 16+; AWS RDS in production. Row locking supports payment/order integrity; token-integrity wording is superseded | D8 |
| OQ-012 | Money representation | Integer paise only; no floats. The token half of the original decision is superseded | D7 |
| OQ-017 | Deployment topology | Vercel SPA + `/api` rewrite → AWS ALB → ECS Fargate (web/worker/beat) → RDS, S3, ElastiCache, CloudWatch | D14, D16–D20 |
| OQ-021 | Documentation in git | `docs/` tracked in version control | — |
| OQ-024 | Environment tiers | Single environment with documented risk; production safeguards required | D14/D20 |
| — | Containerisation | Dockerfiles for `server/` and, for the retired React implementation, `client/`; Docker Compose for local development. **2026-12-27:** the `client/` Dockerfiles are historical — `client/` is being removed and the frontend will be recreated with Vite in the final frontend phase (owner decision 2026-12-27); server/worker/beat containerisation and Compose remain valid. | D15 |

**G0 status:** resolved. Remaining items below are G1+.

### 2.2 Pay-as-you-go/Razorpay amendment (2026-12-14)

The project owner approved a change to the commercial model. This amendment is authoritative and supersedes the earlier token/package/manual-payment decisions listed in §3.

| Amendment | Approved decision | Current source |
|---|---|---|
| Commercial model | Remove tokens, packages, QR payments, payment screenshots, manual verification, and administrator payment approval. Candidate profiles are priced individually by category/subcategory; employers add profiles to a cart and pay through Razorpay. | D21–D23, `docs/PROJECT.md` §7, `docs/BUSINESS_RULES.md` §§5–8 |
| Employer onboarding | Employer accounts are created directly. There is no pending payment state and no administrator approval step for account creation. | D24, BR-ER-001/002 |
| Payments | All payments use Razorpay. Checkout responses and webhooks are verified on the backend. Fulfillment is idempotent. | D22, D27, BR-PAY |
| Purchased access | Protected candidate data is granted only after a verified successful payment creates a purchase entitlement. | D25, BR-ACC |
| Refunds/corrections | Manual, permission-gated, audited ticket-linked workflow; no automatic money movement. Detailed rules remain open under OBR-024. | D26, BR-TKT |

### 2.3 ML-assisted CV extraction and categorisation amendment (2026-12-14)

The project owner approved the employee categorisation workflow. This supersedes the earlier "basic auto-fill only; no AI" and "skills/jobs classification algorithm" wording.

| Amendment | Approved decision | Current source |
|---|---|---|
| Employee flow | Signup → upload resume → approved ML model scans → extracts information → suggests category/subcategory from active categories configured by Superadmin or permitted Subadmin → details are shown for confirmation → employee may manually change details and category if needed → employee confirms. | D28–D30, `docs/PROJECT.md` §4.1, `docs/BUSINESS_RULES.md` BR-EMP-004/BR-CAT-002 |
| Draft-only ML output | ML output is advisory. Extracted fields and suggested category are never auto-applied as final profile data. | D28 |
| Employee override and confirmation | Employee may correct details and change the suggested category within the active administrator-configured category list before final confirmation. No administrator re-approval is required. | D29, OBR-025 |
| Pricing source | Only the employee-confirmed active category/subcategory drives backend price resolution. An unconfirmed ML suggestion must not be priced. | D30, BR-CAT-003/006 |
| Selected ML model | Owner approved a pre-trained model and delegated the choice. Selected baseline: self-hosted `sentence-transformers/all-MiniLM-L6-v2` for constrained category/subcategory matching, with deterministic PDF/DOCX parsing for text/field extraction. No external paid API or CV training is required. | OQ-025 |
| Remaining ML decisions | Confidence thresholds/fallback, resume-data retention, and detailed override/audit UX remain open. | OQ-028, OQ-013 |

---

## 3. Superseded decisions (history only)

The following decisions were approved earlier for the token/package/manual-verification model. They are retained here for audit history and must **not** be implemented as current behavior.

| Old ID(s) | Superseded decision | Current replacement |
|---|---|---|
| OBR-001, OBR-002, OBR-015, OBR-017 | Pending employer requests, resubmission, no pending edits, rejected-payment requests, and approval/rejection notes | Direct employer registration with an active account; normal account-status controls only (BR-ER, D24) |
| OBR-003, OBR-004 | Package selected before payment; static QR; manual amount entry; payment-success screenshot; QR/instructions snapshot at request submission | Cart checkout and Razorpay order/payment records; no QR or screenshots (BR-CART, BR-PAY, D21/D22) |
| OBR-005 | Immutable package price/token/validity snapshot at request submission | Immutable order-item price snapshot at checkout (D23, BR-ORD-002) |
| OBR-007, OBR-010, OBR-011, OBR-012, OBR-013, OBR-019 | No access expiry, no token expiry, token carry-forward, multiple active packages, renewal, and subscription-expiry behavior | No tokens or packages; one-time purchase/lifetime access resolved under OBR-021 |
| OBR-016 (token-adjustment part only) | Manual token adjustments assignable to Subadmins | Permission-driven Subadmin access remains; token adjustments are removed (ARCHITECTURE §7.2) |
| OBR-020 | Unlock-price changes apply to future unlocks only | Profile-price changes apply to future carts/orders; completed orders keep snapshots (BR-CAT-005, BR-ORD-004, D23) |
| OQ-001 | Pending employer can authenticate with status-only access | No pending employer state; direct active employer account (D24) |
| OQ-002 | Company document required at signup and verified during payment-request review | No document verification is part of account creation; any later company-verification feature needs explicit approval (BR-ER-002) |
| OQ-012 (token part only) | Integer tokens alongside integer paise | Integer paise only; no token representation |
| OQ-013 (old artifacts) | Retain payment proofs, token ledger, and unlock history | Retention now covers orders, payments, webhook events, purchases, CV versions, downloads, and audit logs; duration is OQ-013 |
| OQ-014 (old limits) | Payment-proof and QR-image upload limits | CV and ticket-attachment limits only; no proof/QR uploads |
| OQ-019 | Subadmin verification queue for pending payment requests | No payment-verification queue exists |
| D4, D5 | Token wallet/ledger and atomic approval with token-credit idempotency | Razorpay order/payment integrity and idempotent entitlement fulfillment (D22) |
| D6 (old trigger) | Snapshot at request submission | Snapshot at cart add and immutable order creation (D23) |
| D10/D11 (old wording) | QR/instructions/unlock-cost settings and unlock-based privacy checks | Category pricing/Razorpay config and purchase-entitlement checks |

---

## 4. Active business decisions (OBR)

| ID | Decision required | Current position | Gate | Status |
|---|---|---|---|---|
| OBR-006 | Can a previously purchased candidate profile be accessed again without paying again? | Yes. One paid purchase per employer–candidate pair. Access is lifetime after successful purchase (OBR-021). The same profile is not offered for purchase again. | G6 | **Resolved 2026-12-14 (owner)** — one-time purchase, lifetime access |
| OBR-008 | Are CV downloads unlimited after purchase? | Yes. Unlimited downloads after a successful purchase; every download is logged with employer, candidate, CV version, entitlement, and timestamp. No extra charge. | G6 | **Resolved with revised wording** |
| OBR-009 | What happens when an employee replaces their CV? | The latest current CV is always shown/downloaded after purchase. Each download log records the exact CV version downloaded. Optional notifications are deferred. | G4/G6 | **Resolved 2026-12-14 (owner)** |
| OBR-014 | What are the refund and cancellation rules? | A ticket system is required. Direction accepted: manual, permission-gated, audited resolution; no automatic money movement or entitlement change from a browser action. Razorpay-specific approval/evidence rules are OBR-024. | G7/G8 | **Direction accepted; details open** |
| OBR-016 (retained part) | How is Subadmin access granted? | Permission groups control all Subadmin access. Superadmin may assign catalogue permissions. No hardcoded Subadmin restriction; sensitive actions are audited. Token adjustments are removed. | G7 | **Resolved with revised wording** |
| OBR-018 | What are the exact candidate visibility options? | Follow the SRS for now: employee-controlled visibility plus employer filters/search. No algorithmic matching in MVP. | G4 | **Resolved for now (owner)** |
| OBR-021 | Does purchased access expire, or is it permanent while the account is active? | One-time purchase, lifetime profile access. No expiry and no repurchase flow for the same purchased profile. | G6 | **Resolved 2026-12-14 (owner)** |
| OBR-022 | Who sets profile prices, and how do category/subcategory overrides work? | Superadmin and permitted Subadmins (`manage_profile_prices`) set profile prices. Prices are configured by category/subcategory; the most specific active price wins (subcategory price overrides category fallback). If no active price applies, the profile is not purchasable. | G2 | **Resolved 2026-12-14 (owner + CTO detail)** |
| OBR-023 | Are Razorpay fees/GST shown to employers, absorbed, or handled another way? | Employer pays the cart/order total (sum of backend-resolved profile prices) in INR. Razorpay transaction fees/GST are platform-side settlement costs and are not added as separate buyer-facing line items. The Razorpay fee/GST values in `docs/RAZORPAY.md` are client reference notes only; accounting/tax handling is outside the app. | G3 | **Resolved 2026-12-14 (owner: implement as fit)** |
| OBR-024 | What evidence and approval rules apply to Razorpay refunds/cancellations? | Open. Must define who may initiate/approve, required evidence, partial-refund behavior, entitlement effect, and audit metadata. | G7 | **Open** |

---

## 5. Active project and technical questions (OQ)

| ID | Question | Context | Recommendation / interim behavior | Gate | Status |
|---|---|---|---|---|---|
| OQ-003 | Are protected-profile rules employee toggles? | SRS visibility wireframe presents contact/CV controls as checkboxes; BR-EMP-007/BR-CAN-004 make protection a platform invariant. | Treat them as fixed platform rules, not toggles. Only general profile visibility is employee-controlled. The current prototype (`employee-visibility-preferences.html`) already states this invariant ("Visibility decides discoverability. It does not control contact/CV protection — that's always purchase-gated"), so no prototype label change is needed; remaining step is owner confirmation to close. | G4 | **Open** (invariant enforced in docs + prototype; awaiting confirmation) |
| OQ-004 | Exact candidate preview field set? | SRS preview shows candidate, skills, experience, location; docs say “limited preview”. | Display name, headline, top skills, total experience, city, category, and backend-provided price. Exclude contact, CV, salary, and full history. **Interim prototype behaviour:** anonymous candidate label (e.g. `Candidate IT-104`) instead of a name, headline/skills/experience/city/category/price/locked-contact block (`employer-candidate-preview.html`) — pending this decision with OQ-016. | G5 | **Open** (interim behaviour in prototype) |
| OQ-005 | Documentation filename mismatch and missing docs | Renamed `BUSINESS_RULE.md` and created missing canonical docs. | Done. | — | **Resolved 2026-12-14** |
| OQ-006 | Non-functional targets | SRS gives only “fast” and “regular backups”. | Use §6 defaults unless the owner amends them. | G2 | **Open** |
| OQ-011 | CV extraction and confirmation UX | ML-assisted extraction/categorisation is approved (D28). Exact extracted fields, review screen behavior, low-confidence/manual fallback, and supported document limitations still need confirmation. | Draft output only; employee can correct details/category and must confirm; manual fallback always available; no auto-apply. | G4 | **Open** (reframed) |
| OQ-013 | Retention of orders, payments, webhook events, purchases, CV versions, downloads, and audit logs | Financial, privacy, and audit records need a defined duration. | Propose 3 years for financial/audit records, subject to legal/accounting confirmation; deletion only through an approved retention job. | G7/G8 | **Open** |
| OQ-014 | Default upload size limits | “Set in admin settings” but no values. | CV 5 MB; ticket attachments 5 MB; configurable within 1–20 MB. No payment-proof or QR limits. | G2 | **Open** |
| OQ-015 | Email delivery for password reset and notifications | Scaffold uses console backend. | SMTP via environment; console locally. | G8 | **Open** |
| OQ-016 | Is the candidate’s name visible in previews? | SRS preview column implies an identifier but does not define masking. | Show full name in previews; keep contact details and CV protected. **Interim prototype behaviour:** anonymous label, no name (`employer-candidate-search.html`, `employer-candidate-preview.html`) — the recommendation above is **not** yet reflected in the prototype and must not be implemented from the wireframe alone. | G5 | **Open** (prototype uses interim anonymous label) |
| OQ-018 | Are order/payment/confirmation notification emails required? | Previous approval/rejection emails are superseded. | In-app order/payment status is the source of truth for MVP; transactional emails optional and deferred. | G8 | **Open** (reframed) |
| OQ-020 | Is account deletion or data export required? | Listed as an open decision in `PROJECT.md` §10. | **Resolved (2026-12-23):** Self-service deletion implemented with 31-day grace: `POST /auth/me/deletion-request` (pending + sends `account_deletion` OTP), `POST /auth/otp/verify` (purpose `account_deletion`) schedules hard delete 31 days out; `GET /auth/me/deletion-status`; `POST /auth/me/deletion-request/cancel`. Account stays active during grace; daily Celery task `apps.accounts.tasks.process_scheduled_deletions` performs hard delete. Admin-initiated requests remain pending-only. Data export (CSV) implemented (`GET /auth/me/export-csv`, `GET /admin/users/{id}/export-csv`). | G8/TD-ACC-001 | **Resolved** |
| OQ-022 | How do Vercel preview deployments get an API? | Single-environment decision; previews must not use production data/cookies. | Use mocked API or local fixtures. Never point previews at production. | G1 | **Open** |
| OQ-023 | Does the Vercel rewrite preserve sessions/CSRF, and how is the ALB restricted? | Proxy behavior and public ALB reachability need verification. | Verify end-to-end; restrict ALB plus shared header; API subdomain is fallback. | G1 | **Open** |
| OQ-025 | Which approved ML model/provider handles CV extraction and categorisation, and under what hosting/cost/privacy terms? | Approved flow requires ML scan, extraction, and category suggestion from active admin-configured categories. Owner approved a pre-trained model and asked for the best fit for this implementation. Context7's current Sentence Transformers docs confirm `all-MiniLM-L6-v2` loads locally and supports `encode`/`similarity`, which fits a self-hosted constrained matcher. | **Selected baseline (best fit for small-team/ECS constraints):** pre-trained `sentence-transformers/all-MiniLM-L6-v2` (self-hosted) for semantic matching of extracted resume text (skills/job titles/summary/experience) against active admin-configured category/subcategory names + descriptions; return top suggestions with confidence scores. Use deterministic PDF/DOCX parsing (`pdfplumber`/`python-docx`) for text/field extraction. No CV data used for training; no external paid API required; run as a backend/Celery service behind an interface with mock in dev. Record model/version/confidence. If later quality is insufficient, swap implementation behind the same interface (no product-rule change). | G2/G4 | **Resolved 2026-12-14 (owner selected pre-trained class; engineering selected this fit)** |
| OQ-028 | What confidence, fallback, and override rules apply to ML suggestions? | Confidence thresholds, low-confidence UI, manual category selection behavior, and audit metadata need to be explicit. | Employee can override details/category within active configured categories and must confirm (OBR-025). Define confidence bands, “needs review” states, and fallback before activation; never block manual completion. | G4 | **Open** |
| OQ-026 | What Razorpay mode, capture mode, and payment-status mapping should be used? | Required before checkout/payment state can be finalized. | Resolved: support both auto-capture and manual capture. Auto-capture handled via `payment.captured`; manual capture supported via `payment.authorized`. Both events trigger entitlement creation. FAILED is treated as terminal for security reasons; late-authorized payments (a payment marked "Failed" later becoming "Authorized") require manual re-verification via the Razorpay dashboard and are not auto-fulfilled, consistent with our security model (never grant access without verified payment). | G3 | **Resolved** |
| OQ-027 | What Razorpay KYC/onboarding data must Twodots collect or store? | Preserved notes require GST only if registered/can register as individual business, proof of address, and bank details. These are operational onboarding items, not employer checkout fields. | Collect through Razorpay’s approved onboarding flow; do not add app-owned KYC storage without explicit approval. | G8 | **Open** |
| OQ-029 | Who owns Terms of Service and Privacy Policy content, and when are they published? | `design-suggestion.md` §3: signup links and candidate PII/CV promises need policies behind them; routes are planned in Phase 1 (plan task 1.9) but no wording exists. Legal copy must not be invented in code. | Owner/legal drafts both documents; Phase 1 ships routes with an owner-approved skeleton only, final wording before public launch. | G1 (routes) / G8 (final wording) | **Open** (added 2026-12-17 from design-suggestion review) |
| OQ-030 | Are in-app notifications in scope (bell, notifications page/API)? | Prototype bell renders on 22 app pages as a review artifact with no destination (design-suggestion §3). OQ-018 reframed notification emails as deferred; OBR-009 defers optional notifications. | Omit the bell and notifications until scope is approved; support tickets cover help. Building them requires explicit approval. | G8 | **Open** (default: omit — recorded in design-suggestion §10) |
| OQ-031 | Session-expiry behaviour and saved-draft scope? | Cookie sessions expire mid-task (long CV review, cart). Promising draft preservation without scope loses user work or overpromises. | Redirect to login with safe `next` return; promise only server-saved drafts (e.g. wizard step saves). No unsaved-form-state guarantee. | G1 | **Open** (added 2026-12-17 from design-suggestion review) |
| OQ-032 | Employee-scoped price resolution endpoint and `allowed_cv_types` consumption? | Phase 2 implemented the preview-scope resolve `GET /pricing/resolve?category=&subcategory=&at=` (`server/apps/pricing/views.py:187`) instead of the spec's employee-scoped `GET /pricing/resolve/{employee_id}/` (phase2-spec P5): `EmployeeProfile` is a Phase 1 shell with no category/ML fields (`server/apps/employees/models.py:10-15`), so an employee-scoped resolve cannot be backed by data yet. Separately, the `allowed_cv_types` platform setting is stored/validated but not consumed — `server/apps/core/validators.py:6` hardcodes `{".pdf", ".docx"}`. | **Interim (Phase 2, in place):** preview-scope resolve only (`category`/`subcategory`/`at` query params, subcategory precedence, parent-category label); no employee-scoped pricing and no price is ever resolved from an unconfirmed suggestion (BR-CAT-003/006). `allowed_cv_types` remains stored-but-unconsumed. **At Phase 3:** add `GET /pricing/resolve/{employee_id}/` once task 3.1 lands confirmed category fields on `EmployeeProfile`, and make the CV upload validator read the `allowed_cv_types` setting instead of the hardcoded set. | Phase 3 (task 3.1 / G4) | **Deferred (interim behavior documented)** — recorded 2026-12-25 (Phase 2 deviation B7); see `docs/phase2-spec.md` "Implemented deviations" |
| OQ-033 | Is Subadmin/permission-group management a dedicated planned UI task, and what must it re-verify? | Phase 1 implemented the backend only: `PermissionGroupViewSet` (`server/apps/accounts/views.py:474-630`) with server-side authorization (`_validate_group_codenames`, :59-84; `_ensure_actor_may_manage_group`, :87-105), a current-set guard, truthful rename audit, app_label-scoped permission lookups, and atomic fail-closed `permission_group.created/.updated/.deleted` audits. `/app/admin/permission-groups` remains a Phase-1 placeholder; no dedicated UI exists. Phase 7 task 7.4 was upgraded from the earlier placeholder text "Subadmin and permission-group management UI if not complete in Phase 1" to a dedicated planned task — see `docs/IMPLEMENTATION_PLAN.md` §11 task 7.4. | **Planned, not started:** treat it as a dedicated UI task — Administration/Phase 7, task 7.4 in `docs/IMPLEMENTATION_PLAN.md`. Acceptance: permission-aware (superadmin full; permitted subadmin per current group perms) list/create/edit/deactivate/delete; current-set guard shown as 403 with no mutation; truthful rename audit; catalogue-scoped codename assignment; fail-closed audit; authorization enforced server-side (UI is not a security boundary). Re-verify through the UI the API boundary already confirmed: 281 backend tests green (incl. MINOR-2/3/4 regressions + R-1 scoping) and a 25/25 real-browser e2e on build Y (403 denial on rename/destroy of a powerful group; positive-control rename of a self-contained group). | Phase 7 (task 7.4 / G7) | **Open** (planned, not started — UI not built) |
| OQ-034 | Is the React frontend deferred, and how will it be recreated? | The existing `client/` React implementation was retired rather than evolved. The owner decided to defer the frontend to the final phase and recreate it with Vite, removing the current `client/`. The wireframes, design system, SaaS UI policy, and `design-suggestion.md` remain the specification for the recreation; backend is complete. | **Resolved 2026-12-27 (owner)** — defer the React frontend to the final (last) phase; recreate it with Vite; remove the current `client/` directory. Design prototypes and design docs are the source of truth for the recreation. No frontend application code exists in the repository now. | Final frontend phase | **Resolved 2026-12-27 (owner)** |

---

## 6. Proposed non-functional defaults (for OQ-006)

| Parameter | Proposed value | Notes |
|---|---|---|
| Search API p95 | < 300 ms | 20-row page under seed load |
| Other JSON endpoints p95 | < 200 ms | |
| Candidate profile scale | 50,000 discoverable profiles | No redesign required |
| CV upload limit | 5 MB (configurable 1–20 MB) | PDF/DOCX |
| Ticket attachment limit | 5 MB (configurable 1–20 MB) | If attachments enabled; approved formats only |
| Default list page size | 20 (max 50) | |
| Backup | Nightly database + files | RPO 24 h, RTO 4 h |
| Financial/audit retention | 3 years proposed | Orders, payments, webhook events, purchases, downloads, audit logs; confirm before implementation |
| Session lifetime | 7 days sliding, idle timeout 24 h | Adjust per client preference |
| Login throttling | 5 failures/minute per IP+email | Progressive lockout optional |

No QR image or payment-proof limits remain.

---

## 7. Decision log

New entries are added at the top. Historical entries are preserved as audit history; entries contradicted by the pay-as-you-go amendment are superseded by the 2026-12-14 amendment row.

| Date | ID | Decision | Approved by | Documents updated |
|---|---|---|---|---|
| 2026-12-28 | OQ-003 — visibility is a fixed platform invariant (RESOLVED) | **Owner decision (RESOLVED).** Visibility is a fixed platform invariant, not an employee toggle (BR-EMP-006/BR-EMP-007). Discovery eligibility = `visibility=public` AND `job_status != not_looking`. Employee visibility default stays `PRIVATE` (opt-in discoverability); changing the default needs separate approval. Only general profile visibility is employee-controlled; contact/CV protection is always purchase-gated and is never employee-toggleable. | Project owner | `docs/OPEN_QUESTIONS.md §7` (this entry) |
| 2026-12-28 | OQ-014 — upload size limits (ADOPTED as recorded interim) | **Adopted as recorded interim (owner-accepted).** CV max 5 MB and ticket attachment max 5 MB, both configurable within 1–20 MB; no payment-proof or QR limits. Matches model defaults: `FIVE_MB` default with 1–20 MB range validators. | Project owner | `docs/OPEN_QUESTIONS.md §6` (defaults already recorded), §7 (this entry) |
| 2026-12-28 | OQ-006 — non-functional targets (ADOPTED §6 defaults as interim) | **Adopted §6 proposed defaults as interim (owner-accepted).** Search API p95 < 300 ms; other JSON endpoints p95 < 200 ms; 50,000 discoverable profiles; page size 20 / max 50; nightly database + files backup, RPO 24 h / RTO 4 h; financial/audit retention proposed 3 years (pending legal); session 7-day sliding, idle 24 h; login throttling 5 failures/minute per IP + email. | Project owner (retention 3 years pending legal) | `docs/OPEN_QUESTIONS.md §6`, §7 (this entry) |
| 2026-12-28 | OQ-032 — price resolution scope and `allowed_cv_types` (DEFERRED, note corrected) | **DEFERRED with documented interim; no new code.** Employee-scoped `GET /pricing/resolve/{employee_id}/` deferred to Phase 3 task 3.1; Phase 2 uses preview-scope resolve `GET /pricing/resolve?category=&subcategory=&at=`. Correction to the stale §5 note: `allowed_cv_types` consumption is already in place via `server/apps/core/validators.py:_resolve_allowed_cv_extensions` (reads `PlatformSetting` pk=1, falls back to hardcoded defaults); only the employee-scoped endpoint remains deferred. | Project owner (documentation correction accepted) | `docs/OPEN_QUESTIONS.md §5` (OQ-032 note stale — correction pending), §7 (this entry) |
| 2026-12-28 | OQ-013 — financial/audit retention (PROPOSED interim) | **Proposed interim (owner-accepted, pending legal/accounting confirmation).** 3-year retention for financial/audit records (orders, payments, webhook events, purchases, CV versions, downloads, audit logs); deletion only via an approved retention job. Interim cleanup deletes expired `UploadIntent` rows immediately; CV/record retention owner decision pending. | Project owner (interim), pending legal/accounting confirmation | `docs/OPEN_QUESTIONS.md §6` (retention row), §7 (this entry) |
| 2026-12-28 | OBR-024 — refund evidence/approval rules (KEPT OPEN) | **Kept open (owner-accepted).** Refund evidence/approval rules are genuinely open. Implement only the record/intent path (permission-gated, audited, no automatic money movement, no entitlement change); do not invent approval/evidence rules. | Project owner (direction accepted; detail open) | `docs/OPEN_QUESTIONS.md §4` (OBR-024 row remains Open), §7 (this entry) |
| 2026-12-28 | OQ-028 — ML confidence, fallback, and override (KEPT OPEN) | **Kept open (owner-accepted).** No invented ML confidence threshold; ML output is suggestion-only; employee override within active categories; employee must confirm; manual fallback never blocked. | Project owner | `docs/OPEN_QUESTIONS.md §7` (this entry) |
| 2026-12-28 | OQ-011 — CV extraction and confirmation UX (INTERIM) | **Interim (owner-accepted).** Draft ML output only; employee corrects and confirms; manual fallback always available; no auto-apply. Contract = `EmployeeProfile` fields (headline, summary, skills, experience, education, expected salary, city/country); do not invent beyond the model. | Project owner | `docs/OPEN_QUESTIONS.md §7` (this entry) |
| 2026-12-28 | OQ-004/OQ-016 — candidate preview whitelist (INTERIM) | **Interim (owner-accepted).** Preview whitelist: anonymous label + headline + top skills + total experience + city + category + backend-resolved price; exclude contact, CV, salary, full history. Display name masked (anonymous label interim; full name recommended but not yet reflected). | Project owner | `docs/OPEN_QUESTIONS.md §7` (this entry) |
| 2026-12-28 | OQ-029/OQ-030/OQ-031/OQ-022/OQ-023 — legal content, notifications, sessions, Vercel/CSRF (DEFERRED/INTERIM) | **Deferred/interim (owner-accepted).** ToS/Privacy content needs owner/legal approval — do not invent legal text. Notifications scoped to email via the existing `send_notification_email` task. Sessions 7-day sliding / 24h idle (OQ-031). Vercel preview/rewrite/CSRF deferred to frontend Phase 9; OQ-034 resolved: frontend deferred to the last phase. | Project owner (interim), pending legal for ToS/Privacy content | `docs/OPEN_QUESTIONS.md §7` (this entry) |
| 2026-12-28 | SQLite concurrency limitation (RECORDED) | **Recorded (technical note, owner-accepted).** Concurrency tests may be flaky/unsupported on SQLite (row-level locking/`select_for_update` semantics differ from PostgreSQL). Run for basic correctness but record results as an environmental limitation, not conclusive evidence; do not block Phase 5 on SQLite alone. | Project owner | `docs/OPEN_QUESTIONS.md §7` (this entry) |
| 2026-12-27 | OQ-034 / frontend deferral and recreation | **Owner decision:** the React frontend is deferred to the LAST phase. The current `client/` React tree is being REMOVED; the frontend will be recreated with Vite in that final phase. The backend is complete. The wireframes, `DESIGN_SYSTEM.md`, `SAAS_UI_POLICY.md`, and `design-suggestion.md` remain the specification for the recreation. Do not treat the retired `client/` implementation as current and do not assume its components exist. | Project owner | `docs/OPEN_QUESTIONS.md` (OQ-034, this log), `docs/IMPLEMENTATION_PLAN.md` (frontend phase note), `docs/frontend-revamp.md` (historical reframing), `docs/bugs.md` (frontend rows retired), `docs/phase2-spec.md` (5.6 retired), `docs/PHASE_1_PROGRESS.md`, `docs/phase_0_progress.md` |
| 2026-12-25 | OQ-033 (permission-group management UI tracking) | Permission-group management UI recorded as a PLANNED, dedicated, NOT-STARTED UI task (Administration/Phase 7, `docs/IMPLEMENTATION_PLAN.md` task 7.4; carried over — do not forget). Phase 1 implemented the `PermissionGroupViewSet` API only; `/app/admin/permission-groups` remains a placeholder and no UI exists. The task inherits the API contract and verification (281 backend tests green; 25/25 real-browser e2e on build Y confirming the API boundary) and must re-verify through the UI; authorization is server-side and the UI is not a security boundary. | Documentation update (task TD-docs-permgroup-ui-002) | `docs/OPEN_QUESTIONS.md` §5 (OQ-033), this file §7, `docs/IMPLEMENTATION_PLAN.md` §7 (cross-reference), §11 task 7.4, §16 (carry-over marker) |
| 2026-12-25 | OQ-032 (Phase 2 deviation B7) | Employee-scoped price resolution `GET /pricing/resolve/{employee_id}/` deferred to Phase 3 task 3.1: `EmployeeProfile` has no confirmed-category fields yet (`server/apps/employees/models.py:10-15`). Interim Phase 2 behaviour is the preview-scope `GET /pricing/resolve?category=&subcategory=&at=` (`server/apps/pricing/views.py:187`). `allowed_cv_types` consumption by the upload validator (currently hardcoded `{".pdf", ".docx"}` at `server/apps/core/validators.py:6`) is deferred to the Phase 3 CV upload flow under the same item. | Phase 2 implementation review (orchestrator-accepted deviation) | `docs/OPEN_QUESTIONS.md` §5 (OQ-032), `docs/phase2-spec.md` "Implemented deviations", `docs/IMPLEMENTATION_PLAN.md` §6 completion note |
| 2026-12-17 | Phase 0 remediation | FK `on_delete` corrections: `Subcategory.category` nullable with a custom `on_delete` that deactivates (not deletes) referencing subcategories and severs their FK; `ProfilePrice.category`/`subcategory` and user FKs on profile models use `PROTECT`; DB-level constraints added for `ProfilePrice` (scope type, positive price, INR currency, scope/references consistency) and `EmployeeProfile.expected_salary_paise` (null or > 0); pagination default 20/max 50; SimpleJWT removed; duplicate `/api/v1/healthz` removed (only `/healthz` is canonical); CSRF cookie kept non-HttpOnly (SPA reads it for `X-CSRFToken`); `django-health-check`, `default_app_config`, `MEDIA_URL`/`MEDIA_ROOT`, 0-byte `db.sqlite3` removed; `.env` synchronized with `.env.example`. | Project owner (technical remediation authority for Phase 0 issues) | `ARCHITECTURE.md` §6.4, `ENGINEERING_CONTEXT.md` §§8, §9, §17; `phase_0_progress.md` |
| 2026-12-17 | G1/OQ-022/OQ-023/OQ-015/OQ-029/OQ-031/permission catalogue/E-code mapping/design tokens | Decisions recorded (documentation only): preview whitelist = anonymous label + headline + top skills + total experience + city + category + backend-resolved price; display name masked (OQ-016 open); email console locally / SMTP in production; OQ-029 requires owner/legal-approved Terms and Privacy; OQ-031 recommends 7-day sliding sessions with 24h idle timeout; permission catalogue (23 codenames) documented with deny-by-default rules; E-code mapping documented; `wireframe.css` `:root` is the prototype token source of truth. None of the corresponding Phase 1 features implemented. | Project owner (documentation decisions; frontend design sign-off deferred — the frontend is being recreated in the final frontend phase, where a fresh design review will be required; display-name policy and legal copy still need owner/legal approval) | `ENGINEERING_CONTEXT.md` §§11-§14; `ARCHITECTURE.md` §11.1, §11.3, §11.4 (alignment note updated) |
| 2026-12-14 | OBR-021/022/023 | One-time purchase with lifetime access, admin-set category/subcategory prices with subcategory precedence, and Razorpay fees/GST as platform-side settlement costs only. | Project owner | `PROJECT.md`, `BUSINESS_RULES.md`, `ARCHITECTURE.md`, `IMPLEMENTATION_PLAN.md`, this file |
| 2026-12-14 | OQ-025 | Owner selected a pre-trained model and delegated the best-fit choice to engineering. Selected self-hosted `sentence-transformers/all-MiniLM-L6-v2` for constrained category matching with deterministic PDF/DOCX parsing for extraction. | Project owner (model class) / engineering (specific fit) | `ARCHITECTURE.md`, `IMPLEMENTATION_PLAN.md`, this file |
| 2026-12-14 | ML-assisted CV workflow amendment (D28–D30) | Approved ML scan/extraction/categorisation into admin-configured categories, draft-only output, employee review/correction/final confirmation, and confirmed-category pricing. | Project owner | `PROJECT.md`, `BUSINESS_RULES.md`, `ARCHITECTURE.md`, `IMPLEMENTATION_PLAN.md`, this file |
| 2026-12-14 | Pay-as-you-go amendment (D21–D27) | Tokens, packages, QR/manual payment verification, and administrator payment approval removed. Direct employer accounts, category/subcategory profile prices, cart checkout, Razorpay payments, purchase entitlements, and manual audited refund workflow approved. Earlier conflicting decisions superseded. | Project owner | `PROJECT.md`, `BUSINESS_RULES.md`, `ARCHITECTURE.md`, `IMPLEMENTATION_PLAN.md`, this file |
| 2026-12-14 | OQ-002 | Company-supporting document was previously required at signup and verified during request review. **Superseded:** no document verification is part of direct employer account creation. | Project owner (historical) | Historical entries below; current behavior in `PROJECT.md`/`BUSINESS_RULES.md` |
| 2026-12-14 | OBR-001/002/003/004/005/010/011/012/013/015/017/019/020 | Earlier package, QR, token, approval, and expiry decisions were approved. **Superseded** by the pay-as-you-go amendment; retained in §3 only. | Project owner (historical) | Historical entries below; current behavior in this file §§2–5 |
| 2026-12-14 | OBR-006/008/009/018 | Earlier one-time access, unlimited logged downloads, latest-CV, and SRS visibility decisions retained with revised terminology where still applicable. | Project owner | `BUSINESS_RULES.md`, `ARCHITECTURE.md`, this file |
| 2026-12-14 | OBR-014 | Ticket-system direction accepted; implementation phased and permission/audit driven. Razorpay refund details remain open as OBR-024. | Project owner (direction) | `PROJECT.md`, `BUSINESS_RULES.md`, `ARCHITECTURE.md`, `IMPLEMENTATION_PLAN.md` |
| 2026-12-14 | OQ-005 | Renamed `docs/BUSINESS_RULE.md` to `docs/BUSINESS_RULES.md`; created `ARCHITECTURE.md`, `IMPLEMENTATION_PLAN.md`, `OPEN_QUESTIONS.md`. | Project owner (documentation task) | `AGENTS.md` references now resolve |
| 2026-12-14 | OQ-007/OQ-008/OQ-009/OQ-010/OQ-012/OQ-017/OQ-021 | Approved baseline: SPA+DRF same-origin, session+CSRF, PostgreSQL, integer paise, env-driven config/secrets, docs tracked in git, Vercel+AWS ECS deployment. Token portion of OQ-012 superseded. | Project owner | `ARCHITECTURE.md`, this file, `IMPLEMENTATION_PLAN.md`, `.gitignore` |
| 2026-12-14 | D15–D20 | Approved containerisation and deployment details: Docker/Compose, Vercel rewrites, presigned S3, Secrets Manager, GitHub Actions+ECR+ECS, CloudWatch/RDS/S3 baselines. | Project owner | `ARCHITECTURE.md`, `IMPLEMENTATION_PLAN.md` |
| 2026-12-14 | OQ-001/OQ-019 | Pending-employer status-only access and Subadmin payment-verification queue were approved for the old model. **Superseded:** no pending employer state or payment-verification queue exists. | Project owner (historical) | `ARCHITECTURE.md`, this file |
| 2026-12-14 | OQ-024 | Single environment selected; risk documented (no staging). Requires strict production safeguards. | Project owner | `OPEN_QUESTIONS.md`, `IMPLEMENTATION_PLAN.md`, `ARCHITECTURE.md` |

---

## 8. Decision impact index

Use this when a decision is resolved to find everything that must change.

| Area | Affected documents | Affected modules |
|---|---|---|
| Direct employer onboarding | `PROJECT.md` §§3.2/4.2, `BUSINESS_RULES.md` BR-ER, `ARCHITECTURE.md` §§6.3/8.1, this file | accounts, employers, client registration screens |
| Category/subcategory and skills | `PROJECT.md` §§4.3/7, `BUSINESS_RULES.md` BR-CAT, `ARCHITECTURE.md` §§6.2/6.4, this file (OQ-025 selected model) | employees, catalog, pricing, ML categorisation |
| Profile pricing | `BUSINESS_RULES.md` BR-CAT/BR-CART, `ARCHITECTURE.md` §6.4, this file (OBR-022) | pricing, discovery, cart UI |
| Cart and checkout | `PROJECT.md` §§4.4/4.5, `BUSINESS_RULES.md` BR-CART/BR-ORD, `ARCHITECTURE.md` §§6.5/8.2/8.3 | discovery, payments, client cart/checkout |
| Razorpay configuration and fees | `PROJECT.md` §7.3, `BUSINESS_RULES.md` BR-PAY, `ARCHITECTURE.md` §§13.2/13.3, this file (OBR-023, OQ-026, OQ-027) | payments, environment/secrets |
| Payment verification and fulfillment | `BUSINESS_RULES.md` BR-PAY, `ARCHITECTURE.md` §§6.6/8.4/9/17 | payments, webhook handler, audit |
| Purchase access and candidate privacy | `BUSINESS_RULES.md` BR-ACC/BR-CAN, `ARCHITECTURE.md` §§6.7/8.5/11.3, this file (OBR-021) | discovery, candidate endpoints |
| CV upload, extraction, and download | `BUSINESS_RULES.md` BR-EMP/BR-CV/BR-FILE, `ARCHITECTURE.md` §§6.2/8.5/8.6/10, this file (OQ-025 selected model, OQ-028 confidence/override, OQ-011/OQ-013/OQ-014) | employees, core storage, discovery, ML service |
| Tickets, refunds, and cancellations | `PROJECT.md` §4.7, `BUSINESS_RULES.md` BR-TKT, `ARCHITECTURE.md` §6.9, this file (OBR-014, OBR-024) | tickets, payments, admin UI |
| Visibility and preview fields | `BUSINESS_RULES.md` BR-EMP-006/BR-CAN, `ARCHITECTURE.md` §11.3, this file (OQ-003, OQ-004, OQ-016, OBR-018) | employees, discovery, client preview |
| Design prototype vs. implementation | `docs/design/DESIGN_SYSTEM.md`, `SAAS_UI_POLICY.md`, `WIREFRAME_GUIDE.md`, `design-suggestion.md` (suggestions only), `ARCHITECTURE.md` §§4–5, 11–12, `IMPLEMENTATION_PLAN.md` Phase 1/2/8 tasks | client (all features), core error envelope |
| Permissions | `BUSINESS_RULES.md` §12, `ARCHITECTURE.md` §7, this file (OBR-016) | accounts, all admin endpoints |
| Non-functional targets | `ARCHITECTURE.md` §16, this file §6 (OQ-006) | infrastructure, indexing, tests |
| Retention and file policy | `BUSINESS_RULES.md` §§15/16, `ARCHITECTURE.md` §§10/18.4, this file (OQ-013/OQ-014) | core storage, employees, tickets, audit |
