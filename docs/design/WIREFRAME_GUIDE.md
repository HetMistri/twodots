# Twodots Wireframes — Guide

**Status:** Restored and expanded 2026-12-30 (FE-FOUNDATION-002). **Provenance:** based on the prior `WIREFRAME_GUIDE.md` at git `HEAD` (67 lines, deleted in the working tree before this task) and expanded here with the overhaul inventory, contracts and unresolved list required by the frozen contract. The prior file’s inventory, palette rationale, responsive contract and porting notes are preserved in substance below.
**Location:** `docs/design/pages/` — one standalone HTML file per page (52 pages below + `index.html` hub), sharing `pages/wireframe.css` (note: the stylesheet lives in `pages/`, not `docs/design/`; there is no `docs/design/wireframe.css`).
**Entry point:** `docs/design/pages/index.html` (also reached via the redirect in `docs/design/wireframe.html`).
**Style:** Material 3 structure/navigation + shadcn/ui-clean components, on the tokens in `DESIGN_SYSTEM.md`.

> **PROTOTYPE GATE — read first:** These works are **prototypes, not React code**. Nothing here is imported by the current `client/`, which is the stock Vite starter with zero feature code. All sample data (names, prices, orders, chart values) is illustrative; pages call no endpoints and fetch no data. **Phase 9 (frontend feature implementation) is gated on client design approval** — this guide is the specification for that later port, not evidence that any screen runs in production. The per-role duplicate files are intentional client-review artifacts (see Consolidation targets).

## How to navigate

Open `pages/index.html`, or any page file directly. Each file is a **complete full-page document** — edge-to-edge app shell (full-height sticky navy sidebar, sticky topbar, sticky footbar), no preview frame or wrapper chrome. Sidebar items and in-page buttons are real links to neighbouring page files (e.g. employer search → cart → checkout → purchased profile). Modals, toasts, add-to-cart, filter drawer and mobile drawer nav work per page (small vanilla JS inline in each file; the hub and states appendix now include modal focus-trap + focus-return, which per-page files mirror as they are revised by their owners). Public pages are full-bleed too: landing has an edge-to-edge solid navy hero, and login/register/forgot use a full-height split screen (solid navy brand panel + form column, stacking on mobile).

> The earlier single-file prototype is superseded by these pages and remains in git history (`git log -- docs/design/wireframe.html`).

## Global rules index (one authority each)

| Concern | Authority | Note |
|---|---|---|
| Tokens, typography, colour, spacing, radius, component specs | `docs/design/DESIGN_SYSTEM.md` | Pinned values preserved verbatim: brand `#03045E/#023E8A/#0077B6/#0096C7/#00B4D8` (logo only), Page Ice `#F6FAFD`, semantics `#1F9D63/#B45309/#DC2626`, Poppins + Open Sans, solid colour (no gradients), 8px spacing, radius 8/10/16/22, sidebar 262/72 |
| Page patterns, archetypes, 4-state mandate, error intent | `docs/design/SAAS_UI_POLICY.md` | Archetypes/table-view policy and four mandatory states govern every screen |
| External references behind the overhaul | `docs/design/REFERENCES.md` | Reference repository dated 2026-12-30; vendor figures are assertions, not evidence |
| Non-binding suggestions / decision log | `docs/design/design-suggestion.md` | Restored verbatim from git `f7286f5`; **non-binding** banner prepended; adopted items also land in `docs/OPEN_QUESTIONS.md` |
| States taxonomy specimens | `docs/design/pages/states-components.html` | The states appendix: label each specimen APPROVED pattern vs PROPOSED (below) |
| React port implementation | `docs/design/UI_IMPLEMENTATION.md` | Exists: Vite/React port architecture, API-client/session+CSRF contract, component consolidation, security+accessibility implementation checklists, testing, and Phase-9 sequence |
| Unresolved product/API decisions | `docs/OPEN_QUESTIONS.md` | OQ-013, OQ-028, OQ-029 and others listed below |

## File inventory — 52 pages

Status key: **keep** = prototype content/layout retained as the port target; **revise** = overhaul edits expected on that page (wording, states, density, or interaction) before/at port; **new** = added by the overhaul roster. “revise” is a foundation verdict, not a claim that the parallel per-page writer has made the edit.

| Path | Role panel | Primary job | Archetype | States shown | Status |
|---|---|---|---|---|---|
| `pages/landing.html` | Public | Explain pay-per-profile value and route to register/login | Public / landing | default | **keep** |
| `pages/login.html` | Public/Auth | Sign in; recover from wrong credentials or expired session | Auth & onboarding | default, 401 vague error, session-expired notice | **revise** |
| `pages/register.html` | Public/Auth | Choose employee vs employer path | Auth & onboarding | default | **keep** |
| `pages/employee-register.html` | Public/Auth | Create employee account then optional profile steps | Auth & onboarding | step errors (summary+inline), skipped summary | **revise** |
| `pages/employer-register.html` | Public/Auth | Create employer account (instant, no approval/payment proof) then company steps | Auth & onboarding | step errors, skipped summary | **revise** |
| `pages/otp-verify.html` | Public/Auth | Verify one-time code (e.g. deletion / sensitive action) | Auth & onboarding | otp entry, wrong/expired code | **new** |
| `pages/forgot-password.html` | Public/Auth | Start password recovery without account enumeration | Auth & onboarding | reset-sent (vague) | **keep** |
| `pages/reset-password.html` | Public/Auth | Set a new password from emailed link | Auth & onboarding | mismatch/short password errors | **keep** |
| `pages/terms.html` | Public/Auth | Terms of Service (draft skeleton, OQ-029) | Legal/public | draft skeleton | **keep** |
| `pages/privacy.html` | Public/Auth | Privacy Policy (draft skeleton, OQ-029) | Legal/public | draft skeleton | **keep** |
| `pages/404.html` | Public/Auth | Undiscoverable not-found landing | Public / error | not found | **keep** |
| `pages/employee-dashboard.html` | Employee | See next blocking step to a confirmable profile | Dashboard | next-step, empty progress | **revise** |
| `pages/employee-profile.html` | Employee | View/edit confirmed public profile content | Record detail | saved, validation errors | **revise** |
| `pages/employee-upload-cv.html` | Employee | Upload CV (PDF/DOCX) and see processing state | Auth/onboarding step | queued/processing/failed-manual (proposed appendix) | **revise** |
| `pages/employee-review-confirm.html` | Employee | Review/correct ML suggestion and confirm | Record detail | suggestion review, confirm | **revise** |
| `pages/employee-cv-versions.html` | Employee | See CV version history, current first | Record detail | version list, generated-CV states (proposed) | **revise** |
| `pages/employee-visibility-preferences.html` | Employee | Control discoverability/availability preferences | Settings | saved preference, invariant copy | **keep** |
| `pages/employee-support.html` | Employee | Open/track own support tickets | Record detail / Ticket | ticket list/thread, attachment-disabled (proposed) | **revise** |
| `pages/employee-settings.html` | Employee | Account security, export/deletion danger zone | Settings | danger-zone 31-day grace confirm | **revise** |
| `pages/employer-dashboard.html` | Employer | Next step: search, cart, recent purchases | Dashboard | next-step, empty cart state | **revise** |
| `pages/employer-candidate-search.html` | Employer | Discover candidates with URL-persisted filters | Catalog / Marketplace | grid/list, zero-results vs empty, locked line | **revise** |
| `pages/employer-candidate-preview.html` | Employer | Preview locked candidate (Candidate {id}) before purchase | Catalog / Marketplace | locked, undiscoverable-404 (proposed) | **revise** |
| `pages/employer-cart.html` | Employer | Review cart, backend-resolved prices, remove items | Cart / Checkout | price_changed / duplicate 409 (proposed) | **revise** |
| `pages/employer-checkout.html` | Employer | Pay via Razorpay in focus mode; confirm via backend | Cart / Checkout | verifying/webhook-pending/failed (proposed) | **revise** |
| `pages/employer-my-purchases.html` | Employer | Purchased profiles (unlocked, lifetime) | Record detail | purchased list | **keep** |
| `pages/employer-full-profile.html` | Employer | View purchased profile and download latest ready generated profile CV (logged) | Record detail | unlocked, generated CV download logged | **keep** |
| `pages/employer-orders-payments.html` | Employer | Order/payment receipts and statuses | Admin-style table (owner view) | paid/failed/pending badges | **keep** |
| `pages/employer-download-history.html` | Employer | CV download history (plain language) | Admin-style table (owner view) | history list | **keep** |
| `pages/employer-company-profile.html` | Employer | Company/hiring profile that is backend-live per endpoint availability | Settings / record | saved, endpoint-unresolved note | **revise** |
| `pages/employer-support.html` | Employer | Open/track own support tickets | Record detail / Ticket | ticket list/thread, attachment-disabled (proposed) | **revise** |
| `pages/employer-settings.html` | Employer | Account security, export/deletion danger zone | Settings | danger-zone 31-day grace confirm | **revise** |
| `pages/subadmin-dashboard.html` | Subadmin | Scoped admin overview within granted permissions | Dashboard (exception) | needs-attention (scoped) | **revise** |
| `pages/subadmin-users.html` | Subadmin | Manage users within permission scope | Admin RBAC / table | table, bulk actions, 403 hidden/disabled | **keep** |
| `pages/subadmin-categories-skills.html` | Subadmin | Catalogue categories/subcategories/skills within scope | Admin RBAC / table | CRUD table, confirmations | **keep** |
| `pages/subadmin-profile-prices.html` | Subadmin | View profile prices (read-only where permission withheld) | Admin RBAC / table | read-only gated state | **keep** |
| `pages/subadmin-orders-payments.html` | Subadmin | Scoped orders/payments oversight | Admin RBAC / table | table, statuses | **keep** |
| `pages/subadmin-support-tickets.html` | Subadmin | Scoped ticket queue/detail | Record detail / Ticket | queue list/detail (restricted staff view) | **revise** |
| `pages/subadmin-audit-log.html` | Subadmin | Scoped audit log review | Admin RBAC / table | table, filters | **keep** |
| `pages/subadmin-access-denied.html` | Subadmin | Vague 403 landing with next step | Error / Auth | 403 [E301 pattern] | **keep** |
| `pages/subadmin-settings.html` | Subadmin | Settings within granted permissions; danger zone where permitted | Settings | danger-zone confirm where permitted | **revise** |
| `pages/subadmin-invite-accept.html` | Subadmin | Accept a subadmin invite and set credentials | Auth & onboarding / Admin RBAC | invite accept, invalid/expired invite (proposed) | **new** |
| `pages/superadmin-dashboard.html` | Superadmin | Platform exception detection and charts with printed values | Dashboard (exception) | needs-attention strip, charts | **revise** |
| `pages/superadmin-users.html` | Superadmin | User administration | Admin RBAC / table | table, ban confirm, bulk | **keep** |
| `pages/superadmin-subadmins-groups.html` | Superadmin | Subadmin accounts and permission groups (matrix) | Admin RBAC | matrix, impact, risk tiers | **keep** |
| `pages/superadmin-categories-skills.html` | Superadmin | Catalogue administration | Admin RBAC / table | CRUD table | **keep** |
| `pages/superadmin-profile-prices.html` | Superadmin | Profile price versions, effective-dated | Admin RBAC / table | version create, snapshot warning | **keep** |
| `pages/superadmin-orders-payments.html` | Superadmin | Platform orders/payments oversight (endpoint scope unresolved) | Admin RBAC / table | table, statuses | **revise** |
| `pages/superadmin-purchases-downloads.html` | Superadmin | Purchases and downloads oversight | Admin RBAC / table | table | **keep** |
| `pages/superadmin-tickets-refunds.html` | Superadmin | Ticket board/inspector and manual refund decisions | Record detail / Ticket + Board | table/board toggle, inspector, refund confirm | **revise** |
| `pages/superadmin-audit-log.html` | Superadmin | Platform audit log (export endpoint unresolved) | Admin RBAC / table | table, filters | **revise** |
| `pages/superadmin-platform-settings.html` | Superadmin | Platform settings incl. Razorpay/model/upload config (secrets server-side) | Settings | grouped settings, gated sections | **revise** |
| `pages/states-components.html` | Shared | States & component-kit appendix (not a routed React page) | Shared kit | full taxonomy: approved vs proposed specimens | **revise** |

Hub + styles (not counted in the 52): `pages/index.html` (roster hub — now also lists `otp-verify.html` under Public/Auth and `subadmin-invite-accept.html` under Subadmin), `pages/wireframe.css` (shared tokens/components; overhaul additions are append-only `.ov-*` utilities at the end of the file), and `docs/design/wireframe.html` (redirect to the hub).

**Registration process:** `register.html` chooses the path. **Employee**: Step 1 Account (only required step — validated with error summary + inline errors) → 2 Professional basics → 3 Skills & experience → 4 CV upload (ML suggestion, confirm-later) → 5 Preferences → Done with an Added/Skipped summary per step. **Employer**: Step 1 Account (active instantly, explicitly no approval/payment proof) → 2 Company basics → 3 Hiring profile → 4 Contact & about → Done. Every step after the account has Back / **Skip this step** / Continue; skipped steps remain editable later, and the Done summary distinguishes Added vs Skipped based on whether the step was actually touched.

## Per-page overhaul verdict summary

- **New (2):** `otp-verify.html`, `subadmin-invite-accept.html` — rostered in the hub; content owned by their page writers.
- **Auth unhappy paths (revise):** `login.html` (401 vague error, session-expired), both registration wizards, `employee-upload-cv.html` / `employee-review-confirm.html` (extraction queued/processing/failed-manual specimens in the appendix).
- **Employer money path (revise):** `employer-candidate-search.html` (ranked density, URL filters, zero-results vs empty), `employer-candidate-preview.html` (locked Candidate {id} line, undiscoverable-404), `employer-cart.html` (409 price_changed/duplicate), `employer-checkout.html` (verifying/webhook-pending/failed — never grant on client success).
- **Tickets & threads (revise):** all four support/ticket pages share one thread/timeline pattern (`.ov-timeline`) at port; inspector/board remains the staff canonical copy.
- **Settings & danger zone (revise):** every settings page uses the same 31-day-grace deletion copy — OTP verify schedules deletion, cancel during the 31 days, hard delete after; export is a separate audited request that deletes nothing.
- **Admin (revise where noted):** dashboards move to next-step / needs-attention first blocks; `superadmin-orders-payments.html` and `superadmin-audit-log.html` carry endpoint-unresolved notes (below). Classification tables (users, categories, prices, purchases) are **keep**.
- **Legal/public (keep):** `terms.html`, `privacy.html` remain draft skeletons (OQ-029); `404.html` is the undiscoverable not-found specimen.
- **Shared kit (revise):** `states-components.html` now carries the full overhaul taxonomy and the E-code contract-status note.

## Design decisions (why it looks the way it does)

- **Palette use (pinned, solid — no gradients anywhere):** `#03045E` navy sidebar/hero/auth panels, `#023E8A` hover/KPI-hero/avatars, `#0077B6` primary CTAs + chart series 1, `#0096C7` focus/links + series 2, `#48CAE4/#90E0EF/#CAF0F8` chart series 3–5 (always with labels/values), `#CAF0F8` ice tints for selected/info surfaces. `#00B4D8` is logo-mark only. Neutrals/semantics per `DESIGN_SYSTEM.md` §2–§2.5.
- **“Slightly rounded”:** inputs 8–10px, buttons 10px, cards 16px, modals 22px, pills for badges/chips/segmented controls.
- **Typography:** Poppins 600/700 headings (H1 30/38), Open Sans body; tabular numerals for ₹/IDs.
- **Privacy by construction:** previews/cards/search/cart payloads show `Candidate {id}` and no email/phone/CV — locked blocks are empty dashed states with a lock icon + plain-language message. Protected data (name on purchased profile, contact, CV) appears only in Employer “Purchased” screens after a verified entitlement.
- **Money:** INR, integer paise server-side; totals shown with snapshots + versions; Razorpay fees/GST never added to buyer totals.

### Chart rationale

Every chart answers **one question**, uses **solid fill** (never a gradient) and prints its **values** so colour is never the only encoding; the table beneath must match the chart. Revenue *trend line* (growth + Sep dip) · employee *funnel* (biggest leak = Registered→Uploaded) · orders *donut* (where orders stall) · category *bars* (demand/supply) · employer *grouped spend bars* · downloads *weekly bars* (spike detection). No gauge/radial vanity charts. If a chart’s question cannot be stated in one sentence, drop the chart at port time.

## Responsive contract

Check every page at **360 / 390 / 768 / 1024 / 1280px**. The prototype’s implemented breakpoints are ≤1080 / ≤900 / ≤560 (plus the 640px hub/topbar rules in `wireframe.css`) — the widths above are the acceptance check widths, not new breakpoints.

| Width | Behaviour |
|---|---|
| ≥1280px | Max content 1280px, sidebar 262px, KPI 4-up, 2–3 col grids |
| 1024px | Full sidebar (desktop), multi-column layouts begin to collapse per ≤1080 rules |
| 768px | 2-column where appropriate; sidebar/collapsible behaviour per ≤900 rules |
| 390px / 360px | Single column, drawer nav/filter sheet, KPI 1-up, header actions full-width, truncated labels with `title`, chips wrap |

Overflow rules: global `box-sizing`, `min-width:0` on flex/grid children, tables scroll **inside** `.tblwrap` (never the page — **no page-level horizontal scroll at any width**), long emails/IDs truncate, sticky footbars for primary actions in cart-style flows, 44px touch targets, `prefers-reduced-motion` respected, visible `:focus-visible` rings. No accessibility pass has been run on the prototype; verification is a port-time gate (Phase 9), not a prototype claim.

## States-appendix convention

`states-components.html` is the shared states appendix (not a routed page). **Four mandatory states** on every view (SAAS_UI_POLICY §4): Loading (layout-shaped skeleton) · Empty (why + one primary CTA — and *first-use empty* is distinct from *zero-results*, which offers “Clear filters”) · Error (traceable, actionable, input preserved) · plus the domain states in the appendix (locked, session-expired, 401/403, undiscoverable-404, 409, payment verifying/pending/failed, extraction, generated-CV, attachment-disabled, toasts with real counts). Every specimen is labelled **APPROVED pattern** (already governed by `SAAS_UI_POLICY.md`/existing prototype) or **PROPOSED** (overhaul target needing approval). Error-code specimens: the E001–E501 taxonomy is the **target UX contract**; the backend’s live envelope is `{code, message, fields}` (DRF-normalised) and the mapping is **UNRESOLVED** — codes are never rendered to users.

## Consolidation targets (duplicate per-role pairs)

Review artifacts are **preserved** as separate prototype files so each role’s content can be judged in context; consolidation happens **at React port time only**, using `design-suggestion.md` §4/§8 (non-binding guidance) and the canonical-copy choices recorded there:

- Subadmin (10 incl. invite-accept) + Superadmin (10) → one permission-filtered `/admin/*` (nav/actions from `GET /auth/me`)
- Support ×4 (`employee/employer/subadmin/superadmin` tickets) → one tickets component (owner view vs staff queue/board/inspector)
- Settings ×4 → shared shell, role sections; danger zone identical everywhere
- Employer histories ×3 (`my-purchases`, `orders-payments`, `download-history`) → one tabbed Purchased profiles area
- Employee cluster (profile / visibility-preferences / settings / CV versions) → profile + preferences + settings, CV history inside Upload CV
- Registration wizards → account step, then dashboard checklist (skip never blocks activation)

## Porting to React

Each HTML page maps to a route/component (filenames above are a good route-name source: `/employee/*`, `/employer/*`, `/admin/*` with Subadmin filtered by backend permissions from `GET /auth/me`, `/tickets`). Reuse `wireframe.css` class patterns (`.btn.*`, `.badge.*`, `.card`, `.kpi`, `.tblwrap`, `.field/.inp`, `.seg`, `.switch`, plus the appended `.ov-*` appendix utilities) as component variants. Extract shared shell/modals/toasts into components — they are duplicated verbatim in nearly every file, so copy-pasting pages would import that duplication. Replace all sample data with API responses; wire charts to real aggregates (values must match the tables beneath them). Never hardcode prices, categories, skills, upload limits or Razorpay refs — all API/admin driven.

**Implementation status:** feature frontend code exists — 118 source files across 52+ pages with full routing (React Router DOM), TanStack React Query data fetching, React Hook Form + Zod forms, lucide-react icons, and plain CSS custom-properties tokens. All 52 HTML prototype pages have corresponding React route implementations. Development is no longer gated on client design approval for feature work; the Phase 9 gate G9 applies to production deployment only.

Sequencing remains specified in `UI_IMPLEMENTATION.md` (Vite/React port architecture, API-client/session+CSRF contract, component consolidation, security+accessibility implementation checklists, testing, and Phase-9 sequence).

## Known-unresolved list (do not invent)

- Razorpay `key_id` delivery to the checkout page (client config contract not frozen here)
- Employer dashboard aggregate endpoint
- Admin-wide (all-employer) orders endpoint/view scope
- Audit-log export endpoint/format
- Ticket-attachment download endpoint (attachments may be disabled in UI until resolved)
- OQ-028 — ML confidence thresholds and override/audit behaviour (no invented confidence %)
- OQ-013 — resume/CV data retention
- OQ-029 — Terms/Privacy legal wording and ownership
- Company-profile endpoint scope for employer onboarding steps

## Known prototype notes retained

- **Notification bell:** omitted from shared markup (hub + states appendix in this foundation pass; per-page files are owned by their page writers). No notifications page/API is approved; support tickets cover help.
- **`docs/design/resume_template/`** is an **empty, untracked directory** — left in place, treated as empty/ambiguous; it is not tracked content and no design authority is taken from it.
- **Sample-data story:** one recurring cast (e.g. ₹1,500 + ₹1,000 = ₹2,500) — receipts in the built UI show ₹ only; backend prices/snapshots stay server-side.
