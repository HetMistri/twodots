# Twodots Wireframes — Guide

**Location:** `docs/design/pages/` — one standalone HTML file per page (46 pages + `index.html` hub), sharing `wireframe.css`
**Entry point:** `docs/design/pages/index.html` (also reached via the redirect in `docs/design/wireframe.html`)
**Style:** Material 3 structure/navigation + shadcn/ui-clean components, on the tokens in `DESIGN_SYSTEM.md`
**Status:** v2 hi-fi wireframe prototype — 2026-12-16

## How to navigate

Open `pages/index.html`, or any page file directly. Each file is a **complete full-page document** — edge-to-edge app shell (full-height sticky navy sidebar, sticky topbar, sticky footbar), no preview frame or wrapper chrome. Sidebar items and in-page buttons are real links to the neighbouring page files (e.g. employer search → cart → checkout → purchased profile). Modals, toasts, add-to-cart, filter drawer and mobile drawer nav work per page (small vanilla JS inline in each file). Public pages are full-bleed too: landing has an edge-to-edge solid navy hero, and login/register/forgot use a full-height split screen (solid navy brand panel + form column, stacking on mobile).

> The earlier single-file prototype is superseded by these pages and remains in git history (`git show HEAD~:docs/design/wireframe.html` may be needed depending on commit state — check `git log -- docs/design/wireframe.html`).

## File inventory

| Panel | Files (`docs/design/pages/`) |
|---|---|
| Public & Auth (6) | `landing.html` · `login.html` (error summary + inline errors) · `register.html` (role chooser) · `employee-register.html` (guided profile-building flow) · `employer-register.html` (company & hiring flow) · `forgot-password.html` |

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
- Account deletion/export (OQ-020): confirmation pattern only, flagged as policy-pending.

## Porting to React

Each HTML page maps to a route/component (filenames above are a good route-name source: `/employee/*`, `/employer/*`, `/admin/*` with Subadmin filtered by backend permissions from `GET /auth/me`, `/tickets`). Reuse `wireframe.css` class patterns (`.btn.*`, `.badge.*`, `.card`, `.kpi`, `.tblwrap`, `.field/.inp`, `.seg`, `.switch`) as component variants. Replace all sample data with API responses; wire charts to real aggregates (values must match the tables beneath them). Never hardcode prices, categories, skills, upload limits or Razorpay refs — all API/admin driven.
