# Twodots — Open Questions and Pending Decisions

**Document:** `docs/OPEN_QUESTIONS.md`
**Project:** Twodots Recruitment & Talent Discovery Platform
**Status:** Active decision register — baseline approved 2026-12-14
**Companion documents:** `docs/PROJECT.md`, `docs/BUSINESS_RULES.md`, `docs/ARCHITECTURE.md`, `docs/IMPLEMENTATION_PLAN.md`

---

## 1. Purpose and protocol

This document is the single operational tracker for unresolved product, business, and technical decisions.

- `OBR-###` items originate from `docs/BUSINESS_RULES.md` §17 and retain those IDs.
- `OQ-###` items are project, SRS-clarification, and technical decisions introduced during documentation and architecture work.
- Each item states a recommendation, the implementation gate it blocks, and its status.

**Status values:** `Open` · `In discussion` · `Resolved` · `Deferred (interim behavior documented)`

**To resolve an item:**

1. Record the decision and date in §6 (Decision log).
2. Change its status here and, where applicable, the status of the matching architecture decision in `docs/ARCHITECTURE.md`.
3. Update `docs/BUSINESS_RULES.md` and/or `docs/PROJECT.md` if the decision changes approved behavior.
4. Remove the item from its decision gate in `docs/IMPLEMENTATION_PLAN.md`.

**Rule:** implementation must not invent an answer. Where a decision is pending, the affected behavior stays unimplemented or explicitly disabled, and the gap is reported.

---

## 2. Resolved on 2026-12-14 (baseline)

The project owner approved the architecture baseline, including containerisation and the Vercel + AWS deployment topology. These items are closed; implementation must follow them.

| ID | Decision | Resolution | Architecture |
|---|---|---|---|
| OQ-007 | Configuration and secrets | Environment-driven settings via `django-environ`, split `base/dev/prod/test`, `.env.example`, fail-fast validation; AWS Secrets Manager → ECS task environment in production; committed scaffold `SECRET_KEY` rotated | D18 |
| OQ-008 | Application shape | Django REST API + React SPA | D1 |
| OQ-009 | Authentication | Django sessions + CSRF, first-party cookies behind the Vercel rewrite | D2 |
| OQ-010 | Database | PostgreSQL 16+; AWS RDS in production | D8 |
| OQ-012 | Money and tokens | Integer paise and integer tokens; no floats | D7 |
| OQ-021 | Documentation in git | `docs/` is un-ignored and committed as the project baseline | — |
| — | Containerisation | Dockerfiles for `client/` and `server/`; Docker Compose for local development (PostgreSQL, Redis, MinIO) | D15 |
| — | Deployment topology | Vercel SPA + `/api` rewrite → AWS ALB → ECS Fargate (web/worker/beat) → RDS, S3, ElastiCache, CloudWatch | D14, D16–D20 |

## 2.1 Decisions recommended before Phase 1

| ID | Decision | Recommendation |
|---|---|---|
| OQ-022 | How do Vercel preview deployments get an API? | Staging API for the team, or a mocked API for untrusted branches; previews must never read or write production data or share production cookies. |
| OQ-023 | Verify the Vercel rewrite preserves sessions/CSRF; restrict ALB origin | Prove cookie + CSRF behaviour end-to-end on a real preview in Phase 1. Restrict the ALB to Vercel egress where the plan provides static IPs, plus a shared header; the documented fallback is an API subdomain with `SameSite=None` cookies and explicit CORS. |
| OQ-024 | Environment tiers and AWS account structure | One AWS account per company with `staging` and `production` stacks; if staging is unfunded, document the single-environment risk. |
| OQ-001 | Can a pending employer log in? | Yes, to a restricted status/payment-only surface; employer features remain blocked until approval. The approved architecture assumes this; confirm explicitly before Phase 1 finalises employer registration. |
| OQ-006 | Non-functional targets | Defaults proposed in §5; confirm or amend. |

---

## 3. Business decisions inherited from BUSINESS_RULES §17

| ID | Decision required | Recommendation | Gate | Status |
|---|---|---|---|---|
| OBR-001 | Can rejected employer requests be resubmitted? | Allow a new request after rejection; preserve the rejected request and its proof for history; one pending request per email. | G3 | Open |
| OBR-002 | Can employers edit registration details while Pending? | Allow company/contact corrections before review (audited); package snapshot and proof replaceable only before review starts; after decision, no edits. | G3 | Open |
| OBR-003 | Is the package selected before or during registration? | During registration: request carries the package and its snapshot. Additional purchases after approval create a new request. | G2 | Open |
| OBR-004 | Does a pending request retain its original QR/payment configuration? | Yes: snapshot the QR file hash and instructions shown at submission; global changes apply to future requests. | G2 | Open |
| OBR-005 | Does a pending request retain a snapshot of package price and tokens? | Yes: immutable snapshot at submission; approval uses the snapshot, never live package values. | G2 | Open |
| OBR-006 | Can a previously unlocked candidate be re-accessed without paying again? | Charge once per employer–candidate pair; subsequent access free while the employer account is active. | G6 | Open |
| OBR-007 | Does candidate access expire? | No time-limited access in the MVP; access lasts while the employer account is active. | G6 | Open |
| OBR-008 | Are CV downloads unlimited after unlocking? | Yes, unlimited but each download is logged; no additional token charge. | G6 | Open |
| OBR-009 | What happens when an employee replaces their CV? | Employers see the current CV; the download log preserves the exact version downloaded. No retroactive notification in MVP. | G4/G6 | Open |
| OBR-010 | Do tokens expire? | No token expiry in the MVP; tokens remain until consumed. Revisit alongside plan validity. | G3/G8 | Open |
| OBR-011 | Do unused tokens carry forward on renewal? | Yes — a consequence of no expiry; all credits pool in one wallet. | G8 | Open |
| OBR-012 | Can an employer purchase another package while one is active? | Allow it; each purchase creates a subscription snapshot and its tokens pool. | G3/G8 | Open |
| OBR-013 | Can an employer renew before expiry? | Yes, treated as a new purchase with its own validity window. | G8 | Open |
| OBR-014 | Refund and cancellation rules? | No automated refunds in the MVP; corrections via audited Superadmin token adjustment; document the policy for customers. | G8 | Open |
| OBR-015 | Does a rejected payment require a new request? | Yes: new request with a new proof; the rejected record remains immutable for history. | G3 | Open |
| OBR-016 | Are manual token adjustments permitted for Subadmins? | Superadmin only in the MVP; the permission exists in the catalogue but is not granted by default. | G7 | Open |
| OBR-017 | Must an administrator provide a verification note when approving? | Optional note on approval; mandatory reason on rejection. Both stored in `PaymentVerification` and the audit log. | G3 | Open |
| OBR-018 | Exact candidate visibility options? | Two employee choices: visible to approved employers, or hidden. Job status remains a separate profile field. | G4 | Open |
| OBR-019 | What happens to employer access when a subscription expires? | MVP enforces no expiry (consistent with OBR-010/OBR-012); the data model stores validity windows ready for a later policy. | G8 | Open |
| OBR-020 | Can unlock pricing change while employers have active packages? | New cost applies to future unlocks only; past charges are stored on each unlock record. | G6 | Open |

---

## 4. SRS and project clarifications

These resolve gaps or conflicts between the SRS, `docs/PROJECT.md`, and `docs/BUSINESS_RULES.md`.

| ID | Question | Context | Recommendation | Gate | Status |
|---|---|---|---|---|---|
| OQ-001 | Can a pending employer authenticate and see request status? | SRS §3.3 and wireframes show status visibility; PROJECT.md says no active account before approval. | Create the `User` at registration with employer access gated by request status, not `is_active`. Pending access is limited to status, payment config, proof upload, logout, password reset. | G1 | **Resolved 2026-12-14** — pending employer can authenticate and see request status only (no dashboard/discovery). |
| OQ-002 | Is a company document required at employer registration? | SRS wireframe includes "Company document"; no format, size, storage, or retention rule exists. | Defer out of MVP, or accept PDF/JPG/PNG ≤ 5 MB in private storage. Recommend defer; collect only the documented company fields. | G3 | Open |
| OQ-003 | Are "show contact only after unlock" and "allow CV download only after unlock" employee toggles? | SRS visibility wireframe presents them as checkboxes; BR-CAN-004/BR-EMP-007 make protection a platform invariant. | Treat them as fixed platform rules, not user toggles. Only profile visibility is employee-controlled. | G4 | Open |
| OQ-004 | Exact candidate preview field set? | SRS preview shows candidate, skills, experience, location; docs say "limited preview". | Display name, headline, top skills, total experience, city, category. Exclude contact, CV, salary, full history. | G5 | Open |
| OQ-005 | Documentation filename mismatch and missing docs | `AGENTS.md` referenced `docs/BUSINESS_RULES.md`; the file was `BUSINESS_RULE.md`. `ARCHITECTURE.md` was empty; `IMPLEMENTATION_PLAN.md` and `OPEN_QUESTIONS.md` were missing. | Rename to `BUSINESS_RULES.md`; create the missing documents. | — | **Resolved 2026-12-14** |
| OQ-006 | Non-functional targets | SRS gives only "fast" and "regular backups". | Search p95 < 300 ms; other endpoints < 200 ms; 50,000 candidate profiles; nightly backups with RPO 24 h / RTO 4 h; 3-year retention for financial/audit records. | G2 | Open (defaults proposed; confirm) |
| OQ-007 | Environment and secrets configuration | Scaffold commits `SECRET_KEY`, uses `DEBUG=True`, empty `ALLOWED_HOSTS`. | Env-driven settings with split modules, `.env.example`, fail-fast validation, rotated secret. | G0 | **Resolved 2026-12-14** (see §2) |
| OQ-008 | Application shape | Repo is a React/Vite + Django scaffold; stack not finalized. | Django REST API + React SPA, served same-origin. | G0 | **Resolved 2026-12-14** (see §2) |
| OQ-009 | Authentication mechanism | Not specified. | Session cookies + CSRF, same-origin; no JWT storage in the browser. | G0 | **Resolved 2026-12-14** (see §2) |
| OQ-010 | Database engine | Scaffold uses SQLite. | PostgreSQL 16+ everywhere; row locking is required for token integrity. | G0 | **Resolved 2026-12-14** (see §2) |
| OQ-011 | CV extraction approach | "Basic auto-fill" only; no AI. | `pdfplumber` + `python-docx`, synchronous with page/time caps, draft-only output reviewed by the employee; manual fallback on failure. | G4 | Open (implementation moved to Celery per D13) |
| OQ-012 | Currency and token representation | Not specified. | Integer paise and integer tokens; format in the UI. | G0 | **Resolved 2026-12-14** (see §2) |
| OQ-013 | Retention of payment proofs, CV versions, and history | BUSINESS_RULES BR-PAY-010/BR-TOK-012 require preservation but set no duration. | Retain proofs, CV versions, ledger, unlock/download history, and audit logs ≥ 3 years; deletion only via an approved retention job. | G7 | Open |
| OQ-014 | Default upload size limits | "Set in admin settings" but no values. | CV 5 MB, payment proof 5 MB, QR image 2 MB; configurable within 1–20 MB bounds. | G2 | Open |
| OQ-015 | Email delivery for password reset and notifications | Scaffold uses the console backend. | SMTP configured by environment (transactional provider acceptable); console in development. | G3 | Open |
| OQ-016 | Is the candidate's name visible in previews? | SRS preview column implies a candidate identifier but does not define masking. | Show full name in previews; keep contact details and CV protected. | G5 | Open |
| OQ-017 | Deployment topology | Not specified. | Vercel SPA, `/api` rewrite to AWS ALB, ECS Fargate (web/worker/beat), RDS PostgreSQL, S3 private storage, ElastiCache Redis, CloudWatch. | G8 | **Resolved 2026-12-14** (see §2) |
| OQ-018 | Are registration/approval/rejection notification emails required? | SRS is silent; status is visible in-app. | In-app status is the source of truth for the MVP; approval/rejection emails optional and deferred. | G8 | Open |
| OQ-019 | Does a Subadmin see all pending requests or only "their own"? | SRS says verification queue; BUSINESS_RULES says verify against "their own payment records", which refers to external bank/UPI statements. | Queue shows all pending requests to Subadmins holding `view_employer_requests`; no per-request ownership. | G1 | **Resolved 2026-12-14** — queue shows all pending requests to Subadmins with `view_employer_requests`. |
| OQ-020 | Is account deletion or data export required? | Listed as an open decision in PROJECT.md §10. | Out of MVP scope; document a manual, audited deletion process for later. | G8 | Open |
| OQ-021 | Should `docs/` remain gitignored? | Root `.gitignore` contains `docs/`, so the SRS and all decision records are untracked. | Remove `docs/` from `.gitignore` and commit the documentation baseline. | G0 | **Resolved 2026-12-14** (see §2) |
| OQ-022 | Vercel preview API target | Preview deployments need an API but must not use production data/cookies. | Use a staging API or mocked API; never production. | G1 | Open |
| OQ-023 | Rewrite preserves session/CSRF; ALB origin restriction | Cross-origin-like proxy behaviour and publicly reachable ALB need verification. | Verify in Phase 1; restrict ALB and/or use shared rewrite header; API subdomain is the fallback. | G1 | Open |
| OQ-024 | Environment tiers and AWS account structure | Need clarity for cost and safety. | One AWS account with staging/production stacks (or single env with documented risk). | G0 | Open |

---

## 5. Proposed non-functional defaults (for OQ-006)

| Parameter | Proposed value | Notes |
|---|---|---|
| Search API p95 | < 300 ms | 20-row page under seed load |
| Other JSON endpoints p95 | < 200 ms | |
| Candidate profile scale | 50,000 discoverable profiles | No redesign required |
| CV upload limit | 5 MB (configurable 1–20 MB) | PDF/DOCX |
| Payment proof limit | 5 MB (configurable 1–20 MB) | JPG/PNG |
| QR image limit | 2 MB (configurable 1–5 MB) | JPG/PNG |
| Default list page size | 20 (max 50) | |
| Backup | Nightly database + files | RPO 24 h, RTO 4 h |
| Financial/audit retention | 3 years | Payment proofs, ledger, unlocks, downloads, audit |
| Session lifetime | 7 days sliding, idle timeout 24 h | Adjust per client preference |
| Login throttling | 5 failures/minute per IP+email | Progressive lockout optional |

---

## 6. Decision log

| Date | ID | Decision | Approved by | Documents updated |
|---|---|---|---|---|
| 2026-12-14 | OQ-005 | Renamed `docs/BUSINESS_RULE.md` to `docs/BUSINESS_RULES.md`; created `ARCHITECTURE.md`, `IMPLEMENTATION_PLAN.md`, `OPEN_QUESTIONS.md` | Project owner (documentation task) | `AGENTS.md` references now resolve |
| 2026-12-14 | OQ-007/OQ-008/OQ-009/OQ-010/OQ-012/OQ-017/OQ-021 | Approved baseline: SPA+DRF same-origin, session+CSRF, PostgreSQL, integer paise, env-driven config/secrets, docs tracked in git, Vercel+AWS ECS deployment | Project owner | `docs/ARCHITECTURE.md`, `docs/OPEN_QUESTIONS.md`, `docs/IMPLEMENTATION_PLAN.md`, `.gitignore` |
| 2026-12-14 | D15–D20 | Approved containerisation and deployment details: Docker/Compose, Vercel rewrites, presigned S3 file flow, Secrets Manager, GitHub Actions+ECR+ECS, CloudWatch/RDS/S3 baselines | Project owner | `docs/ARCHITECTURE.md`, `docs/IMPLEMENTATION_PLAN.md` |
| 2026-12-14 | OQ-001 | Pending employer can authenticate but only see request status (no dashboard/discovery) | Project owner | `docs/OPEN_QUESTIONS.md`, `docs/ARCHITECTURE.md` |
| 2026-12-14 | OQ-019 | Subadmin verification queue shows all pending requests for Subadmins holding `view_employer_requests` | Project owner ("implement what you see fit") | `docs/OPEN_QUESTIONS.md`, `docs/ARCHITECTURE.md` |

---

## 7. Decision impact index

Use this when a decision is resolved to find everything that must change.

| Area | Affected documents | Affected modules |
|---|---|---|
| Employer registration lifecycle | PROJECT.md §3.2/§4.2, BUSINESS_RULES BR-ER/BR-PAY, ARCHITECTURE §6.3/§8.1, this file | accounts, employers, billing, client registration/status screens |
| Package selection and snapshots | BUSINESS_RULES BR-SUB, ARCHITECTURE §6.4/§8.2 | billing, employers |
| Token policy (expiry, carry-forward, multiple packages) | BUSINESS_RULES BR-TOK, ARCHITECTURE §6.5/§8.3 | tokens, billing, client token history |
| Unlock/access policy | BUSINESS_RULES BR-UNL/BR-CV, ARCHITECTURE §6.6/§8.3/§8.4 | discovery, client candidate screens |
| Visibility rules | BUSINESS_RULES BR-EMP-006/BR-CAN, ARCHITECTURE §6.2 | employees, discovery |
| Permissions | BUSINESS_RULES §12, ARCHITECTURE §7 | accounts, all admin endpoints |
| Non-functional targets | ARCHITECTURE §16, this file §5 | infrastructure, indexing, tests |
| File policy (formats, limits, retention) | BUSINESS_RULES §15, ARCHITECTURE §10 | core storage, employees, billing |
