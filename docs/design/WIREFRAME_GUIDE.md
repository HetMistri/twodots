# Twodots Wireframes — Guide

**Location:** `docs/design/pages/` — one standalone HTML file per page (50 pages + `index.html` hub), sharing `wireframe.css`
**Entry point:** `docs/design/pages/index.html` (also reached via the redirect in `docs/design/wireframe.html`)
**Style:** Material 3 structure/navigation + shadcn/ui-clean components, on the tokens in `DESIGN_SYSTEM.md`
**Status:** v2 hi-fi wireframe prototype — 2026-12-16. **Prototype only:** these pages are a UX specification, not production code; nothing here is imported by the current `client/`, and all sample data (names, prices, orders, chart values) is illustrative. **Static reference only:** pages call no endpoints, fetch no data, and have no dynamic behaviour beyond in-page demo interactions (modals, drawers, view toggles with sample content) — they exist so the frontend can review content, design style, and layouts, not to prove integrations. **2026-12-27 note:** the current `client/` is present as a fresh Vite project (with `client/vercel.json` and `client/Dockerfile` retained). It will not be worked on until the final phase; these wireframes will be ported then. **Intentional duplication:** the same screen legitimately appears under different `.html` names per panel/role (e.g. separate subadmin/superadmin dashboards, prices, ticket and settings pages) so each role's content can be reviewed in context; consolidation into shared screens/components happens during actual development/porting, not by editing the prototype. Redesign-class feedback (missing pages, redundant content, plain-language/SaaS simplifications) is recorded in `design-suggestion.md` and is **not** applied to these pages unless/until a decision is taken there.

## How to navigate

Open `pages/index.html`, or any page file directly. Each file is a **complete full-page document** — edge-to-edge app shell (full-height sticky navy sidebar, sticky topbar, sticky footbar), no preview frame or wrapper chrome. Sidebar items and in-page buttons are real links to the neighbouring page files (e.g. employer search → cart → checkout → purchased profile). Modals, toasts, add-to-cart, filter drawer and mobile drawer nav work per page (small vanilla JS inline in each file). Public pages are full-bleed too: landing has an edge-to-edge solid navy hero, and login/register/forgot use a full-height split screen (solid navy brand panel + form column, stacking on mobile).

> The earlier single-file prototype is superseded by these pages and remains in git history (`git show HEAD~:docs/design/wireframe.html` may be needed depending on commit state — check `git log -- docs/design/wireframe.html`).

## File inventory

| Panel | Files (`docs/design/pages/`) |
|---|---|
| Public & Auth (10) | `landing.html` · `login.html` (error summary + inline errors; `?expired=1` shows the session-expired notice) · `register.html` (role chooser) · `employee-register.html` (guided profile-building flow) · `employer-register.html` (company & hiring flow) · `forgot-password.html` (reset-sent state) · `reset-password.html` (set-new-password) · `terms.html` + `privacy.html` (draft skeletons, OQ-029) · `404.html` |

**Registration process:** `register.html` chooses the path. **Employee** (`employee-register.html`): Step 1 Account (only required step — validated with error summary + inline errors) → 2 Professional basics → 3 Skills & experience → 4 CV upload (ML suggestion, confirm-later) → 5 Preferences → Done with an Added/Skipped summary per step. **Employer** (`employer-register.html`): Step 1 Account (active instantly, explicitly no approval/payment proof) → 2 Company basics → 3 Hiring profile → 4 Contact & about → Done. Every step after the account has Back / **Skip this step** / Continue; skipped steps remain editable from the dashboard/profile/company pages, and the Done summary distinguishes Added vs Skipped based on whether the step was actually touched.
| Employee (8) | `employee-dashboard.html` · `employee-profile.html` · `employee-upload-cv.html` · `employee-review-confirm.html` (ML suggestion) · `employee-cv-versions.html` · `employee-visibility-preferences.html` · `employee-support.html` · `employee-settings.html` |
| Employer (12) | `employer-dashboard.html` · `employer-candidate-search.html` (filters → drawer) · `employer-candidate-preview.html` (locked) · `employer-cart.html` · `employer-checkout.html` (Razorpay) · `employer-my-purchases.html` · `employer-full-profile.html` (unlocked + logged CV download) · `employer-orders-payments.html` · `employer-download-history.html` · `employer-company-profile.html` · `employer-support.html` · `employer-settings.html` |
| Subadmin (9) | `subadmin-dashboard.html` (scoped) · `subadmin-users.html` · `subadmin-categories-skills.html` · `subadmin-profile-prices.html` (read-only) · `subadmin-orders-payments.html` · `subadmin-support-tickets.html` · `subadmin-audit-log.html` · `subadmin-access-denied.html` (403) · `subadmin-settings.html` |
| Superadmin (10) | `superadmin-dashboard.html` (charts) · `superadmin-users.html` · `superadmin-subadmins-groups.html` (permission matrix) · `superadmin-categories-skills.html` · `superadmin-profile-prices.html` · `superadmin-orders-payments.html` · `superadmin-purchases-downloads.html` · `superadmin-tickets-refunds.html` · `superadmin-audit-log.html` · `superadmin-platform-settings.html` |
| Shared (1) | `states-components.html` (skeleton, empty, error, locked, 403, toasts, component kit, modal/drawer + responsive contract) |
| Hub + styles | `index.html` · `wireframe.css` (shared tokens/components for all pages) |

Modals (payment success/failure, order detail, ticket, refund decision, price, category, permission-group matrix, ban, data-export) are included in every page file so `data-open-modal` buttons work anywhere.

## Design decisions (why it looks the way it does)

- **Palette use (from `pallet.png`), all solid — no gradients anywhere:** `#03045E` navy sidebar/hero/auth panels, `#023E8A` hover/KPI-hero/avatars, `#0077B6` primary CTAs + chart series 1, `#0096C7` focus/links + series 2, `#48CAE4/#90E0EF/#CAF0F8` chart series 3–5 (always with labels/values), `#CAF0F8` ice tints for selected/info surfaces. Neutrals/semantics per `DESIGN_SYSTEM.md` §2–§2.5, which assigns each solid colour a single job (contrast-validated per ui-ux-pro-max colour/a11y guidance). Donuts/rings are solid-stroke SVG; the revenue area fill is solid `#0077B6` at 8% opacity.
- **"Slightly rounded":** inputs 8–10px, buttons 10px, cards 16px, modals 22px, pills for badges/chips/segmented controls (Material 3 shape scale tempered to shadcn restraint).
- **Typography:** Poppins 600/700 headings (H1 30/38), Open Sans body; tabular numerals for ₹/IDs.
- **Charts have a job, labelled with values:** revenue *trend line* (growth + Sep dip), employee *funnel* (biggest leak = Registered→Uploaded), orders *donut* (where orders stall), category *bars* (demand/supply), employer *grouped spend bars*, downloads *weekly bars* (spike detection). No gauge/radial vanity charts; colour is never the only encoding.
- **Privacy by construction:** previews/cards/search/cart payloads show no email/phone/CV — locked blocks are empty dashed states with a lock icon + plain-language message. Protected data appears only in Employer "Purchased" screens.
- **Money:** INR, integer paise server-side; totals shown with snapshots + versions; Razorpay fees/GST never added to buyer totals.

## Responsive & overflow contract

| Breakpoint | Behaviour |
|---|---|
| ≥1280px | Max content 1280px, sidebar 262px, KPI 4-up, 2–3 col grids |
| ≤1080px | KPI 2-up, 3-col grids collapse to 1 |
| ≤900px | Sidebar → off-canvas drawer (+ scrim, Esc closes); filters → left sheet with "Show N results"; topbar search shrinks; page padding 16px |
| ≤560px | KPI 1-up, header actions full-width, truncated labels with `title`, chips wrap, bell hidden in topbar |

Overflow rules demonstrated: global `box-sizing`, `min-width:0` on flex/grid children, tables scroll **inside** `.tblwrap` (never the page), long emails/IDs truncate, sticky footbars for primary actions in cart-style flows, 44px touch targets, `prefers-reduced-motion` respected, visible `:focus-visible` rings.

## Open decisions honoured (not invented)

- ML confidence/override UX (OQ-028): shows "Suggested by ML · model v1.2" with a "check this" prompt — **no invented confidence %**.
- Preview field set (OQ-004/OQ-016): anonymous candidate label (`Candidate IT-104`) — replace dev-side if product decides otherwise.
- Refund rules (OBR-024): manual, ticket-linked, audited decision pattern only; no auto money movement.
- Upload limits: labelled "admin-configured" (value shown is illustrative).
- Account deletion/export (OQ-020): resolved — 31-day grace flow (request + OTP verify schedules deletion; cancel during grace; daily Celery hard delete).

## Known gaps in this prototype (not redesigned here)

- **Missing screens:** password-reset **confirm** (set-new-password) flow, reset-email-sent confirmation, Terms, Privacy, 404/not-found, and session-expired. The topbar notification bell has no notifications page. These are listed as suggestions in `design-suggestion.md` §2 with proposed routes; they do not exist as pages yet.
- **Duplicated admin panels:** Subadmin (9) and Superadmin (10) pages overlap heavily (dashboard, users, categories/skills, prices, orders, audit, settings). They exist as separate files to review both permission scopes. In the React app these collapse into **one** permission-filtered `/admin/*` area (navigation/actions from `GET /auth/me`); the page split is a prototype review device, not the final information architecture.
- **Registration wizards vs. phased backend:** the employee/employer wizards are the target UX. Backend delivery is phased: Phase 1 creates the account (and, for employers, the `EmployerProfile` shell) with an active login; profile basics/skills/CV/preferences steps map to Phase 3 employee endpoints, and company/hiring steps map to employer profile update endpoints. "Skip this step" in the wizard therefore never blocks account activation.
- **Error codes:** prototype labels use the `E001`–`E501` taxonomy in `SAAS_UI_POLICY.md` §8. The backend does not emit E-codes yet (see alignment status there); porting must not hardcode prototype error strings as if they were API responses.

## Porting to React

Each HTML page maps to a route/component (filenames above are a good route-name source: `/employee/*`, `/employer/*`, `/admin/*` with Subadmin filtered by backend permissions from `GET /auth/me`, `/tickets`). Reuse `wireframe.css` class patterns (`.btn.*`, `.badge.*`, `.card`, `.kpi`, `.tblwrap`, `.field/.inp`, `.seg`, `.switch`) as component variants. Extract shared shell/modals/toasts into components — they are duplicated verbatim in nearly every file (45 of 47 files carry the same payment/order modal), so copy-pasting pages would import that duplication and its internal jargon (see `design-suggestion.md` §4). Replace all sample data with API responses; wire charts to real aggregates (values must match the tables beneath them). Never hardcode prices, categories, skills, upload limits or Razorpay refs — all API/admin driven.
