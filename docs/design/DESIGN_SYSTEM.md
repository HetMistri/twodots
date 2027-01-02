# Twodots Design System

**Document:** `docs/design/DESIGN_SYSTEM.md`  
**Project:** Twodots Recruitment & Talent Discovery Platform  
**Status:** v1.0 (baseline) — 2026-12-15  
**Color source:** `docs/design/pallet.png`, `docs/design/color_description.png`  
**Companion docs:** `docs/PROJECT.md`, `docs/BUSINESS_RULES.md`, `docs/ARCHITECTURE.md`, `docs/design/WIREFRAME_GUIDE.md` (prototype inventory, restored), `docs/design/REFERENCES.md` (reference repository), `docs/design/UI_IMPLEMENTATION.md` (implementation guide: Vite/React port architecture, API-client/session+CSRF contract, component consolidation, security+accessibility implementation checklists, testing, and Phase-9 sequence)

This document defines the visual and interaction foundation for the Twodots web application. It is a product-aware design system: UI decisions must reinforce the platform's core rules around privacy, verified payments, and role-based access.

---

## 1. Design Principles

1. **Trustworthy & professional.** Twodots handles careers, personal data, and payments. The UI should feel calm, clear, and credible — not playful or flashy.
2. **Clarity over decoration.** Every screen should make the next action obvious. Use whitespace, hierarchy, and plain language.
3. **Privacy by default.** Protected candidate data (contact details, CV) is never shown in previews. Locked states must be explicit and respectful, not teasing or deceptive.
4. **Status is visible.** Payment, CV processing, confirmation, entitlement, and account states must always be communicated with text + color + icon (never color alone).
5. **Accessible by default.** Meet WCAG 2.1 AA: 4.5:1 text contrast, visible focus, keyboard operability, 44px touch targets, reduced-motion support.
6. **Consistent, not rigid.** Use tokens and components for consistency; adapt layouts per role/task.

---

## 2. Brand Color Palette

The brand palette is a blue depth scale (deep navy → bright cyan). It conveys trust, clarity, and professionalism.

### 2.1 Core Brand Swatches (from `pallet.png`)

| Swatch | Hex | RGB | Token | Primary use |
|---|---|---|---|---|
| Navy | `#03045E` | `3, 4, 94` | `--brand-900` | App shell / top bar, deepest backgrounds, high-emphasis text on light |
| Deep Blue | `#023E8A` | `2, 62, 138` | `--brand-800` | Primary hover/active, headings, dark surfaces |
| Primary Blue | `#0077B6` | `0, 119, 182` | `--brand-600` | **Primary action color** (buttons, links, active states) |
| Ocean | `#0096C7` | `0, 150, 199` | `--brand-500` | Secondary actions, highlights, icons, focus ring accent |
| Bright Cyan | `#00B4D8` | `0, 180, 216` | `--brand-400` | Light accents, charts, decorative highlights (use sparingly for text) |

### 2.2 Extended Neutrals & UI Tones

| Token | Hex | Use |
|---|---|---|
| `--ink-900` | `#0F172A` | Primary body text |
| `--ink-700` | `#334155` | Secondary text |
| `--ink-500` | `#64748B` | Muted/helper text, placeholders |
| `--ink-300` | `#94A3B8` | Disabled text, subtle icons |
| `--line-200` | `#D7E3EE` | Default borders/dividers |
| `--line-100` | `#E8EFF5` | Soft dividers, table rows |
| `--surface-0` | `#FFFFFF` | Cards, inputs, modals |
| `--surface-50` | `#F6FAFD` | Page background |
| `--surface-100` | `#EDF5FA` | Subtle section background, hover fill |
| `--brand-50` | `#EAF7FB` | Selected/tinted background |
| `--brand-100` | `#D6EFF6` | Soft brand tint |

### 2.3 Semantic Colors

Semantic colors communicate meaning. Always pair with a label/icon.

| Role | Token | Hex | On-color | Use |
|---|---|---|---|---|
| Primary | `--color-primary` | `#0077B6` | `#FFFFFF` | Main CTAs, links, active nav |
| Primary Hover | `--color-primary-hover` | `#023E8A` | `#FFFFFF` | Hover/pressed primary |
| Primary Soft | `--color-primary-soft` | `#EAF7FB` | `#023E8A` | Tinted chips/badges/backgrounds |
| Success | `--color-success` | `#1F9D63` | `#FFFFFF` | Paid, confirmed, active, access granted |
| Success Soft | `--color-success-soft` | `#EAF7F1` | `#166B45` | Success badges/backgrounds |
| Warning | `--color-warning` | `#B45309` | `#FFFFFF` | Pending, needs review, expiring (value as implemented in `wireframe.css`; replaces the earlier `#D97706`) |
| Warning Soft | `--color-warning-soft` | `#FFF7E6` | `#92400E` | Warning badges/backgrounds |
| Danger | `--color-danger` | `#DC2626` | `#FFFFFF` | Failed, banned, destructive, errors |
| Danger Soft | `--color-danger-soft` | `#FDECEC` | `#991B1B` | Error badges/backgrounds |
| Info | `--color-info` | `#0096C7` | `#FFFFFF` | Informational notices, processing |
| Info Soft | `--color-info-soft` | `#EBF8FC` | `#0B6E8F` | Info badges/backgrounds |

### 2.4 Contrast & Usage Rules

- **Primary button:** `#0077B6` background + `#FFFFFF` text (contrast ~4.5:1, passes AA for normal text). For small text, prefer `#023E8A` or verify in context.
- **Body text:** use `--ink-900` / `--ink-700` on white/light surfaces. Never use `--brand-400` (`#00B4D8`) for body text on white.
- **Links:** `#0077B6` default, `#023E8A` hover; underline on hover/focus for non-button links.
- **Focus ring:** `2px solid #0096C7` with `2px` offset (or `outline` equivalent). Must be visible on all interactive elements.
- **Do not** use color as the only indicator of status. Pair with labels (e.g., "Paid", "Pending", "Locked").

### 2.5 Solid Colour Policy (no gradients)

All surfaces are flat solid colour — no gradients anywhere (CSS, SVG fills, avatars, charts). This follows the ui-ux-pro-max guidance for minimalist/flat dashboards ("avoid shadows and gradients; focus on clarity") and the recruitment colour profile (professional blue primary on a light background). Each colour has exactly one job:

| Solid colour | Assigned use | Why (skill basis) |
|---|---|---|
| `#03045E` Navy | App shell/sidebar, landing hero, auth side panel — the deepest surface | Maximum hierarchy contrast; white text on navy passes AA easily |
| `#023E8A` Deep Blue | Primary hover/pressed, KPI hero card, avatars, headings emphasis | Darker step of the primary for state change without new hues |
| `#0077B6` Primary Blue | Primary CTAs, chart series 1 (largest/dominant), progress fills, active nav text | Recruitment-profile primary (≈ `#0369A1` in ui-ux-pro-max data); white on it ≈ 4.6:1 |
| `#0096C7` Ocean | Focus ring, links, chart series 2, icon chips | Secondary accent reserved for interaction signals |
| `#00B4D8` Cyan | Logo mark fill only | Bright accent at large sizes only — never body text (fails 4.5:1 on white) |
| `#48CAE4` Sky / `#90E0EF` Frost / `#CAF0F8` Ice | Chart series 3 / 4 / 5 (smallest slices), tinted surfaces | Lightest series only for smallest values, always with printed labels — never colour-alone encoding |
| `#1F9D63` / `#B45309` / `#DC2626` (+ soft tints) | Semantic status only (with icon + label) | Status must never rely on colour alone |
| `#F6FAFD` page / `#FFFFFF` cards / `#EDF5FA` hover | Backgrounds in that layering order | Flat layers separated by border, not shadow/gradient |

Implementation rules: charts use solid SVG strokes/fills (donut segments, ring progress, area fill at 8% opacity of `#0077B6`); skeletons are solid `#EDF5FA` with an opacity pulse. Avatars/category tiles pick one solid step from the brand scale — never a blend.

---

## 3. Typography

### 3.1 Font Families

| Role | Font | Fallback | Use |
|---|---|---|---|
| Headings / UI emphasis | **Poppins** | `system-ui, -apple-system, Segoe UI, sans-serif` | Page titles, section headings, buttons, nav, stat values |
| Body / data | **Open Sans** | `system-ui, -apple-system, Segoe UI, sans-serif` | Body text, form labels, table content, descriptions |
| Mono (optional) | `ui-monospace, SFMono-Regular, Menlo, monospace` | system mono | IDs, references, code-like values |

**Import (Google Fonts):**
```css
@import url('https://fonts.googleapis.com/css2?family=Open+Sans:wght@400;500;600;700&family=Poppins:wght@500;600;700&display=swap');
```

### 3.2 Type Scale

| Token | Size / Line height | Weight | Use |
|---|---|---|---|
| `--text-display` | 36px / 44px | 700 (Poppins) | Landing hero only |
| `--text-h1` | 30px / 38px | 700 (Poppins) | Page title |
| `--text-h2` | 23px / 29px | 600 (Poppins) | Section title |
| `--text-h3` | 17px / 21px | 600 (Poppins) | Card/panel title |
| `--text-h4` | 15px / 19px | 600 (Poppins) | Subsection, field group |
| `--text-body` | 15px / 23px | 400 (Open Sans) | Default body (dense SaaS size, as implemented in `wireframe.css`) |
| `--text-body-sm` | 14px / 22px | 400 (Open Sans) | Secondary text, table cells |
| `--text-label` | 14px / 20px | 600 (Open Sans) | Form labels, button text |
| `--text-caption` | 12px / 16px | 500 (Open Sans) | Helper text, metadata, timestamps |
| `--text-overline` | 11px / 16px | 600 (Poppins) | Uppercase labels/badges (use sparingly) |

### 3.3 Typography Rules

- Max line length for body text: ~72ch.
- Use `font-weight` and size for hierarchy; avoid using color alone.
- Headings use sentence case (not ALL CAPS) except small overline labels.
- Minimum body size: 14px on desktop, 14px on mobile (never below 12px for any readable text).
- Numeric data in tables: use tabular numerals where available (`font-variant-numeric: tabular-nums`).

---

## 4. Spacing, Layout & Grid

### 4.1 Spacing Scale (8px base)

| Token | Value | Common use |
|---|---:|---|
| `--space-1` | 4px | Tight icon gaps |
| `--space-2` | 8px | Inline gaps, compact padding |
| `--space-3` | 12px | Small component padding |
| `--space-4` | 16px | Default padding/gap |
| `--space-5` | 20px | Medium padding |
| `--space-6` | 24px | Card padding, section gaps |
| `--space-8` | 32px | Large section spacing |
| `--space-10` | 40px | Page section spacing |
| `--space-12` | 48px | Major section breaks |
| `--space-16` | 64px | Hero/landing spacing |

### 4.2 Layout

- **Max content width:** 1280px (dashboard/content), 1120px (forms/reading).
- **Page gutter:** 24px desktop, 16px mobile.
- **Grid:** 12-column on desktop; 4-column on mobile. Gap 24px (desktop) / 16px (mobile).
- **Sidebar (app shell):** 262px expanded, 72px collapsed. Collapses to drawer on mobile.
- **Top bar height:** 64px.
- **Border radius** ("slightly rounded", as implemented in `wireframe.css`):
  - `--radius-sm`: 8px (inputs, small chips)
  - `--radius-md`: 10px (buttons, badges)
  - `--radius-lg`: 16px (cards, panels)
  - `--radius-xl`: 22px (modals, large containers)
  - `--radius-pill`: 999px (pills/tags)

### 4.3 Breakpoints

| Name | Min width | Behavior |
|---|---:|---|
| Mobile | 0 | Single column, stacked cards, drawer nav, horizontal-scroll tables |
| Tablet | 768px | 2-column where appropriate, collapsible sidebar |
| Desktop | 1024px | Full sidebar, multi-column layouts |
| Wide | 1280px | Max content width, comfortable whitespace |

Responsive rules:
- Tables: wrap in `overflow-x: auto` on small screens; consider card layout for candidate lists on mobile.
- Filters: side panel on desktop, collapsible drawer/sheet on mobile.
- Primary actions remain visible without horizontal scrolling.

---

## 5. Elevation, Borders & Iconography

### 5.1 Elevation

Flat, clean base (aligned with the brand's minimal/professional feel). Use borders first; add shadow only to lift interactive/overlaid surfaces.

| Token | Value | Use |
|---|---|---|
| `--shadow-none` | `none` | Default flat cards/sections |
| `--shadow-sm` | `0 1px 2px rgba(15,23,42,0.06)` | Cards at rest (optional) |
| `--shadow-md` | `0 6px 16px rgba(15,23,42,0.08)` | Hovered cards, dropdowns |
| `--shadow-lg` | `0 12px 28px rgba(15,23,42,0.12)` | Modals, popovers |

### 5.2 Borders

- Default: `1px solid var(--line-200)`.
- Focus: `2px solid var(--brand-500)` with offset.
- Dividers: `1px solid var(--line-100)`.

### 5.3 Iconography

- **Library:** Lucide (web/React) — clean line icons, consistent stroke.
- **Stroke:** 1.75px default; keep consistent within a view.
- **Sizes:** 16px (inline), 20px (default UI), 24px (feature/empty state).
- **Color:** inherit text color; use semantic colors only for status icons.
- **Rules:** no emoji as icons; decorative icons `aria-hidden="true"`; icon-only buttons must have an accessible name (`aria-label`).

---

## 6. Core Components

### 6.1 Buttons

| Variant | Use | Default | Hover/Active | Disabled |
|---|---|---|---|---|
| Primary | Main action (Search, Add to cart, Confirm, Pay) | `--brand-600` bg, white text | `--brand-800` | 45% opacity, no pointer |
| Secondary | Secondary action (Save draft, Cancel) | white bg, `--brand-600` border/text | `--brand-50` bg | muted border/text |
| Ghost | Tertiary action (View, Edit) | transparent, `--brand-600` text | `--brand-50` bg | muted text |
| Danger | Destructive (Remove, Ban) | `--danger` bg or outlined | darker red | muted |

Specs: height 44px (default), 36px (compact), padding 16-20px, radius 10px, font Poppins 14px/600. Icon + label preferred; icon-only needs `aria-label`.

### 6.2 Inputs & Forms

- Height 44px, radius 8px, border `1px solid --line-200`, bg `--surface-0`.
- Label above input (`--text-label`), helper text below (`--text-caption`).
- Focus: brand focus ring; Error: danger border + error message + icon.
- Required fields marked with text "(required)" or `*` with legend; don't rely on color.
- Dropdowns, multi-select chips (skills), and date/number inputs use same shell.
- File upload (CV): drag-drop zone + button; show accepted types (PDF, DOCX) and max size; show upload/scan status.

### 6.3 Cards

- Background `--surface-0`, border `1px solid --line-200`, radius 16px, padding 20-24px.
- Use for candidate previews, dashboard stats, order summaries, settings panels.
- Clickable cards: pointer cursor, `--shadow-md` on hover, subtle border color shift to `--brand-100`.

### 6.4 Candidate Profile Card (key component)

This is the core marketplace card. It must enforce privacy by design.

**Preview (before purchase) — allowed:**
- Anonymous backend-live label `Candidate {id}` (e.g. the candidate’s numeric id) — **backend-live behaviour, superseding the interim “Candidate IT-104” prototype wording**; do not show a real name in previews
- Confirmed category & subcategory
- Key skills (chips)
- Experience summary (years/role level), location (as allowed), availability
- Price (INR, resolved by backend)
- "Add to cart" / "In cart" / "Purchased" action

**Locked (never shown pre-purchase):**
- Full contact details (email, phone)
- CV file / download link
- Any protected fields

**Locked treatment:** show a small lock indicator + "Contact & CV available after purchase". No blurred real data (do not render real protected values in DOM).

### 6.5 Navigation

- **Top bar:** brand logo/name, global search (contextual), notifications, profile menu.
- **Side nav:** role-specific items, active item uses `--brand-50` bg + left indicator `3px solid --brand-600` + `--brand-800` text.
- **Breadcrumbs:** for deep admin/detail pages.
- Mobile: top bar + hamburger opening side drawer.

### 6.6 Tables

- Used for orders, payments, purchases, users, audit logs, price config.
- Header: `--surface-100` bg, `--text-label`, sticky when long.
- Rows: 48px min height, `--line-100` separators, hover `--surface-50`.
- Right-align numeric amounts; use tabular numerals.
- Provide empty, loading, and error states.
- Bulk actions: checkbox column + contextual action bar when rows selected.

### 6.7 Badges / Status Pills

Small pill (radius 999px, 12px text, 600 weight, soft bg + strong text).

| Status | Style | Examples |
|---|---|---|
| Success | green soft | Active, Paid, Confirmed, Access Granted, Completed |
| Warning | amber soft | Pending, Needs Review, Processing, Draft |
| Danger | red soft | Failed, Banned, Cancelled, Expired |
| Info | blue soft | New, In Cart, Suggested by ML |
| Neutral | gray soft | Inactive, Closed, Archived |

### 6.8 Modals / Drawers

- Modal: max 560px (confirm) / 720px (form), radius 22px, shadow-lg, overlay `rgba(15,23,42,0.45)`.
- Trap focus, close on Escape, return focus to trigger. Primary action right-aligned.
- Drawer: used for mobile filters/cart details; slides from right.

### 6.9 Notifications / Toasts

- Used for transient feedback (added to cart, saved, error).
- Top-right on desktop; bottom on mobile. Auto-dismiss 5s for success/info; persist for errors until dismissed.
- Include icon + plain message; actionable errors include next step.

---

## 7. Product-Specific Patterns

### 7.1 Candidate Discovery (Employer)

- **Filter panel:** category, subcategory, skills, location, experience, availability. Visible on desktop; drawer on mobile.
- **Results:** card grid/list with count, sort, and active filter chips.
- **Price:** shown clearly as INR on each eligible card ("₹X" / "Price: INR X"). Source is backend-resolved.
- **States:** "Add to cart", "In cart" (secondary/disabled add), "Purchased" (success badge + "View profile").
- **Empty state:** helpful message + reset filters action.

### 7.2 Cart & Checkout

- Cart shows items with candidate summary, category, price snapshot, remove action, and total.
- Show "Prices are confirmed at checkout" / backend-authoritative pricing note.
- Checkout CTA: "Pay securely with Razorpay" with lock icon.
- Payment states: Created, Pending, Paid, Failed, Refunded (manual record) — shown in order history.
- Never grant access on client-only success; UI should confirm via backend order/payment status.

### 7.3 Employee CV & ML Confirmation

- Upload area with accepted formats and size.
- Processing state: "Scanning your CV..." (info/progress). No fake percentages unless real.
- **Suggestion review panel:** shows extracted fields and suggested category/subcategory with a "Suggested by ML" badge. No confidence score/indicator until OQ-028 is resolved — show "Suggestion" without inventing a score (prototype behaviour, see `WIREFRAME_GUIDE.md`).
- Each field editable; category selectable from active admin-configured list only.
- Primary action: **"Confirm profile details"**. Secondary: "Edit".
- Clear note: "Review and confirm — suggestions are not applied until you confirm."
- After confirmation: show confirmed status + effective category.

### 7.4 Admin Price & Category Management

- CRUD tables for categories/subcategories/skills with active/inactive state.
- Price config: category/subcategory, amount (INR), effective date, active flag.
- Changes require confirmation and are audit-logged (UI shows "Last updated by / at").
- Display warning: "Changes do not affect completed orders/purchases."

### 7.5 Access Control & Locked Content

- Locked profile sections show lock icon, neutral message, and CTA ("Purchase to unlock").
- 403/unauthorized access: friendly "You don't have access to this profile" with next step.
- Permission-gated admin actions hidden when not permitted *and* enforced by backend.

---

## 8. Motion & Interaction

- Transitions: 150–200ms ease for color/opacity/shadow; 200–250ms for drawers/modals.
- No layout-shifting hover effects.
- Skeleton loaders for lists/cards; spinners only for short actions.
- Respect `prefers-reduced-motion: reduce` — disable non-essential animations.
- Provide visible `:focus-visible` styles for keyboard users.

```css
@media (prefers-reduced-motion: reduce) {
  *, *::before, *::after {
    animation-duration: 0.01ms !important;
    animation-iteration-count: 1 !important;
    transition-duration: 0.01ms !important;
    scroll-behavior: auto !important;
  }
}
```

---

## 9. Accessibility Checklist (WCAG 2.1 AA)

**Status: NOT VERIFIED — every box below remains unchecked.** The prototype implements several items in source (visible `:focus-visible` rings, `aria-label`s, `prefers-reduced-motion` in `wireframe.css`, no colour-alone status), but no keyboard/screen-reader/contrast audit of the React port has been run and no accessibility claim is made for the prototype. Treat every box below as a **port-time exit gate** (Phase 8.5 / Phase 9), not as achieved, and never report it as verified until that audit has actually run.

- [ ] Text contrast >= 4.5:1 (normal), >= 3:1 (large text/UI components).
- [ ] Focus visible on all interactive elements.
- [ ] Keyboard operable (tabs, modals, drawers, menus, filters).
- [ ] Forms have labels, errors, and helper text; errors announced clearly.
- [ ] Status not conveyed by color alone.
- [ ] Images/icons: decorative hidden, meaningful labeled.
- [ ] Touch targets >= 44x44px.
- [ ] Responsive at 375px / 768px / 1024px / 1280px.
- [ ] `lang="en"` set; semantic headings/landmarks used.
- [ ] Reduced-motion supported.
- [ ] No real protected candidate data rendered in locked/preview states.

---

## 10. CSS Token Reference (starter)

```css
:root {
  /* Brand */
  --brand-900: #03045E;
  --brand-800: #023E8A;
  --brand-600: #0077B6;
  --brand-500: #0096C7;
  --brand-400: #00B4D8;
  --brand-100: #D6EFF6;
  --brand-50:  #EAF7FB;

  /* Ink / neutral */
  --ink-900: #0F172A;
  --ink-700: #334155;
  --ink-500: #64748B;
  --ink-300: #94A3B8;
  --line-200: #D7E3EE;
  --line-100: #E8EFF5;
  --surface-0: #FFFFFF;
  --surface-50: #F6FAFD;
  --surface-100: #EDF5FA;

  /* Semantic */
  --color-primary: #0077B6;
  --color-primary-hover: #023E8A;
  --color-primary-soft: #EAF7FB;
  --color-success: #1F9D63;
  --color-success-soft: #EAF7F1;
  --color-warning: #B45309;
  --color-warning-soft: #FFF7E6;
  --color-danger: #DC2626;
  --color-danger-soft: #FDECEC;
  --color-info: #0096C7;
  --color-info-soft: #EBF8FC;

  /* Typography */
  --font-heading: 'Poppins', system-ui, -apple-system, sans-serif;
  --font-body: 'Open Sans', system-ui, -apple-system, sans-serif;

  /* Radius (as implemented in wireframe.css) */
  --radius-sm: 8px;
  --radius-md: 10px;
  --radius-lg: 16px;
  --radius-xl: 22px;
  --radius-pill: 999px;

  /* Shadows */
  --shadow-sm: 0 1px 2px rgba(15,23,42,0.06);
  --shadow-md: 0 6px 16px rgba(15,23,42,0.08);
  --shadow-lg: 0 16px 40px rgba(3,4,94,0.18);

  /* Layout */
  --container: 1280px;
  --sidebar: 262px;
  --topbar: 64px;
}
```

---

## 11. Implementation Notes

- **Prototype status:** `docs/design/pages/` is a hi-fi HTML/CSS/JS prototype only — it is not production code and is not imported by the React client. It is **static reference material** for client review of content, style, and layouts: it calls no endpoints and loads no dynamic data. The same screen under different `.html` names (per panel/role) is intentional for review; consolidation into shared components happens during development/porting (see `design-suggestion.md` §3/§7, restored non-binding), not by editing prototype pages. **Frontend reality:** `client/src/` contains **118 source files** spanning **52+ pages** across Public, Employee, Employer, Admin, and Tickets role areas. The feature frontend is implemented: full React Router DOM routing with lazy-loaded role chunks, TanStack React Query data fetching (retry=1, staleTime=30s), React Hook Form + Zod forms, lucide-react icons, plain CSS custom-properties tokens (primitive → semantic → component layers), and Django session + CSRF authentication with no JWT/token storage. Where documentation predates the code, **frontend code substantially exceeds documented state** — this drift is corrected in `UI_IMPLEMENTATION.md`, `WIREFRAME_GUIDE.md`, `SAAS_UI_POLICY.md`, and `design-suggestion.md`. The React port is code-implemented; **Phase 9 gate G9 applies for production deployment** (not for development). Porting must consume the wireframes as a UX spec (see `WIREFRAME_GUIDE.md` "Porting to React"), not copy the per-page HTML/JS verbatim (shell and modals are duplicated in every file). Implementation sequencing lives in `docs/design/UI_IMPLEMENTATION.md` (Vite/React port architecture, API-client/session+CSRF contract, component consolidation, security+accessibility implementation checklists, testing, and Phase-9 sequence).
- **Token source of truth:** for values where this document and the prototype previously differed, `docs/design/pages/wireframe.css` `:root` is authoritative for the prototype; the tables above have been aligned to it (radius, warning colour, sidebar width, type sizes, modal shadow). Chart-only steps (`--sky`, `--frost`, `--mist`, `--ice`) exist in `wireframe.css` and are covered by §2.5.
- **Pattern governance:** page structure/behaviour follows `docs/design/SAAS_UI_POLICY.md` (archetypes, data-view policy, error taxonomy `E001`–`E501`). The backend error envelope currently returns DRF-style codes, not E-codes — aligning the API contract to the E-code taxonomy is a Phase 1 task (see `docs/IMPLEMENTATION_PLAN.md` §5), not a prototype change.
- **Known prototype gaps** (missing screens, redundant pages, user-facing jargon) are recorded as suggestions only in `docs/design/design-suggestion.md` (restored from git, non-binding banner prepended — §10 decisions still need `docs/OPEN_QUESTIONS.md` entries); the prototype pages are not redesigned by that document. See also `docs/design/REFERENCES.md` for the external reference repository behind the overhaul patterns.
- **Consolidation targets (review artifacts preserved):** duplicate per-role page pairs — subadmin/superadmin dashboard, users, categories-skills, profile-prices, orders-payments, audit-log, settings; employee/employer support; employer my-purchases/orders-payments/download-history — remain separate prototype files for per-role review. They consolidate **at port time only** into one permission-filtered admin area / one tickets component / one tabbed Purchases area (see `WIREFRAME_GUIDE.md` consolidation targets); the prototype copies are preserved, not merged.
- The token system above should be mapped into a global CSS file (or Tailwind theme extension) when UI implementation begins.
- Prefer semantic tokens (`--color-primary`) over raw brand hex values in components.
- Do not hardcode business/commercial values in UI; prices, categories, and settings come from the backend.
- The wireframes under `docs/design/pages/` (one HTML file per page, indexed by `docs/design/pages/index.html`; `docs/design/wireframe.html` redirects there) demonstrate these tokens across all panels (Public/Auth, Employee, Employer, Subadmin, Superadmin, plus shared states). See `docs/design/WIREFRAME_GUIDE.md` for the file inventory, chart rationale, and responsive/overflow contract.
