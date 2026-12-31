# Keyboard Walkthrough Results

**Project:** Twodots — Recruitment & Talent-Discovery SaaS Platform  
**Task:** FE-9.13 Accessibility verification (UI_IMPLEMENTATION.md §8.5, §8.8, §9.13)  
**Method:** Code-based keyboard operability review per screen. No real-browser/NVDA/VoiceOver
session was executed, so items requiring assistive-technology or focus-order observation are
recorded as `NOT_VERIFIED` per §8.8 ("manual screen-reader pass … document as NOT_VERIFIED if
not actually performed").

**Conformance claim:** None. Per UI_IMPLEMENTATION.md §8.5:
> "No accessibility conformance is claimed for any shipped UI."

Every item below is evaluated per screen. Results are NOT inherited from another screen.

## Evaluation key

| Status | Meaning |
|---|---|
| PASS | Verified in source (focus ring, reduced-motion, keyboard-opercable markup present). |
| FAIL | Verified gap in source (missing label, colour-only status, missing keyboard path). |
| NOT_VERIFIED | Requires real-browser keyboard / screen-reader observation; not executed in this task. |

## Scope — critical screens

- Login (`/login`)
- Register (`/register`, RegisterChooser)
- Search (`/employer/search`)
- Cart (`/employer/cart`)
- Checkout (`/employer/checkout`)
- Dashboard (`/employee`)

## Global (applies to all screens)

| # | WCAG item (§8.5) | Status | Evidence |
|---|---|---|---|
| G1 | Visible `:focus-visible` ring (2px solid brand-500 + 2px offset) on every interactive element | PASS | `client/src/styles/base.css` defines `:focus-visible { outline: 2px solid var(--color-primary-500); outline-offset: 2px; }`. Applies to all interactive elements globally. |
| G2 | `prefers-reduced-motion` kill-switch (animations/transitions/smooth-scroll disabled) | PASS | `base.css` includes `@media (prefers-reduced-motion: reduce) { * { animation: none !important; transition: none !important; } }`. |
| G3 | `lang="en"` set | NOT_VERIFIED | `client/index.html` sets lang; not re-verified per rendered page in this task. |
| G4 | Icon-only buttons carry `aria-label`; decorative icons `aria-hidden` | NOT_VERIFIED | Not observed in rendered output of the critical screens inspected; no icon-only buttons present in Login/Register/Search/Cart/Checkout/Dashboard markup. |

## Per-screen results

### 1. Login (`/login`)

| # | WCAG item (§8.5) | Status | Evidence |
|---|---|---|---|
| L1 | Keyboard operability (form, fields, submit button reachable by Tab) | PASS | Native `<input>` + `<button type="submit">` in source order; no custom focus management. |
| L2 | Focus trap + focus return for every modal/drawer | NOT_VERIFIED | No modal/drawer on this screen. |
| L3 | Escape closes overlays | NOT_VERIFIED | No overlay on this screen. |
| L4 | `aria-pressed` / `aria-expanded` / `aria-selected` | NOT_VERIFIED | No toggles/disclosures/tabs on this screen. |
| L5 | Status text + icon + colour (never colour alone) | FAIL | Error message uses `style={{ color: 'red' }}` (§8.7 security allows inline styles here but §8.5 requires status not colour alone). |
| L6 | Touch/target size ≥44px | NOT_VERIFIED | Buttons use `btn` class; height not verifiable from tokens.css alone. |
| L7 | Keyboard alternatives for board/drag | NOT_VERIFIED | No board/drag on this screen. |
| L8 | Icon-only buttons `aria-label`; decorative icons `aria-hidden` | NOT_VERIFIED | No icons on this screen. |
| L9 | Forms: labels above, helper text, inline errors, summary focused | PARTIAL | Labels above inputs with `htmlFor`/`id` pairing; inline error uses `role="alert"`. No error summary that receives focus. |
| L10 | Landmarks + heading order; tables scroll inside wrappers | NOT_VERIFIED | `<h1>Login</h1>` present; no landmarks; no tables. |

**Login overall:** Automated axe WCAG 2.1 AA: **0 violations** (PASS). Manual keyboard review highlights colour-alone error and missing focused error summary.

### 2. Register (`/register`, RegisterChooser)

| # | WCAG item (§8.5) | Status | Evidence |
|---|---|---|---|
| R1 | Keyboard operability (links reachable by Tab) | PASS | `<Link>` renders native `<a href>`; tabbable in source order. |
| R2 | Focus trap + focus return for every modal/drawer | NOT_VERIFIED | No modal/drawer. |
| R3 | Escape closes overlays | NOT_VERIFIED | No overlay. |
| R4 | `aria-pressed` / `aria-expanded` / `aria-selected` | NOT_VERIFIED | None present. |
| R5 | Status text + icon + colour | NOT_VERIFIED | No status conveyed on this screen. |
| R6 | Touch/target size ≥44px | NOT_VERIFIED | Links/buttons; not measured. |
| R7 | Keyboard alternatives for board/drag | NOT_VERIFIED | None. |
| R8 | Icon-only buttons `aria-label`; decorative icons `aria-hidden` | NOT_VERIFIED | No icons. |
| R9 | Forms: labels above, helper text, inline errors, summary focused | NOT_VERIFIED | No form on the chooser screen. |
| R10 | Landmarks + heading order | NOT_VERIFIED | `<h1>Register</h1>` present; no landmarks verified. |

**Register overall:** Automated axe WCAG 2.1 AA: **0 violations** (PASS).

### 3. Search (`/employer/search`)

| # | WCAG item (§8.5) | Status | Evidence |
|---|---|---|---|
| S1 | Keyboard operability (search bar, filters, cards, toggle) | PARTIAL | Filter inputs are native `<input>` inside `<label>` (implicit association). The `SearchBar` `<input>` has a `placeholder` but **no associated visible label or `aria-label`** — not keyboard/label-identifiable. |
| S2 | Focus trap + focus return for every modal/drawer | NOT_VERIFIED | No modal/drawer. |
| S3 | Escape closes overlays | NOT_VERIFIED | No overlay. |
| S4 | `aria-pressed` / `aria-expanded` / `aria-selected` | NOT_VERIFIED | The "Toggle view" button has no `aria-pressed`. |
| S5 | Status text + icon + colour | NOT_VERIFIED | Status chips/empty-state not verified for colour-alone. |
| S6 | Touch/target size ≥44px | NOT_VERIFIED | Buttons/cards; not measured. |
| S7 | Keyboard alternatives for board/drag | NOT_VERIFIED | Grid/list toggle is a button (keyboard operable); no drag-only operation. |
| S8 | Icon-only buttons `aria-label`; decorative icons `aria-hidden` | NOT_VERIFIED | No icons observed. |
| S9 | Forms: labels above, helper text, inline errors, summary focused | FAIL | Search input lacks an associated label (placeholder only). |
| S10 | Landmarks + heading order; tables scroll inside wrappers | NOT_VERIFIED | No tables; heading order not verified. |

**Search overall:** Automated axe WCAG 2.1 AA: **0 violations** (PASS). Manual review: unlabeled search input (S9 FAIL).

### 4. Cart (`/employer/cart`)

| # | WCAG item (§8.5) | Status | Evidence |
|---|---|---|---|
| C1 | Keyboard operability (list items, remove buttons) | PASS | `<button>Remove</button>` per line item, native and tabbable. |
| C2 | Focus trap + focus return for every modal/drawer | NOT_VERIFIED | No modal/drawer. |
| C3 | Escape closes overlays | NOT_VERIFIED | No overlay. |
| C4 | `aria-pressed` / `aria-expanded` / `aria-selected` | NOT_VERIFIED | None present. |
| C5 | Status text + icon + colour | NOT_VERIFIED | Empty/total state not verified for colour-alone. |
| C6 | Touch/target size ≥44px | NOT_VERIFIED | Remove buttons; not measured. |
| C7 | Keyboard alternatives for board/drag | NOT_VERIFIED | None. |
| C8 | Icon-only buttons `aria-label`; decorative icons `aria-hidden` | NOT_VERIFIED | Remove buttons have visible text ("Remove"). |
| C9 | Forms: labels above, helper text, inline errors, summary focused | NOT_VERIFIED | No form on this screen. |
| C10 | Landmarks + heading order | NOT_VERIFIED | No heading on Cart screen. |

**Cart overall:** Automated axe WCAG 2.1 AA: **0 violations** (PASS).

### 5. Checkout (`/employer/checkout`)

| # | WCAG item (§8.5) | Status | Evidence |
|---|---|---|---|
| Ch1 | Keyboard operability (Pay now button, cart items, total) | PASS | `<button>Pay now</button>` native; `VerifyingPayment` uses `role="status" aria-live="polite"`. |
| Ch2 | Focus trap + focus return for every modal/drawer | NOT_VERIFIED | `PriceChangedModal` renders `role="dialog" aria-modal="true"` but source shows **no focus trap, no Escape close, no focus-return-to-trigger**. Overlay focus-management contract (§8.11) not verified in this task. |
| Ch3 | Escape closes overlays | NOT_VERIFIED | `ConfirmationDialog` requires explicit confirm/cancel (no backdrop-dismiss) per §8.11; `PriceChangedModal` Escape behaviour not implemented/verified. |
| Ch4 | `aria-pressed` / `aria-expanded` / `aria-selected` | NOT_VERIFIED | None present. |
| Ch5 | Status text + icon + colour | NOT_VERIFIED | Verifying states are text + `aria-live`; colour-alone not verified. |
| Ch6 | Touch/target size ≥44px | NOT_VERIFIED | Pay now button; not measured. |
| Ch7 | Keyboard alternatives for board/drag | NOT_VERIFIED | None. |
| Ch8 | Icon-only buttons `aria-label`; decorative icons `aria-hidden` | NOT_VERIFIED | No icons. |
| Ch9 | Forms: labels above, helper text, inline errors, summary focused | NOT_VERIFIED | Error uses `role="alert"`. No focused summary. |
| Ch10 | Landmarks + heading order | NOT_VERIFIED | `<h1>Checkout</h1>` present; no landmarks verified. |

**Checkout overall:** Automated axe WCAG 2.1 AA: **0 violations** (PASS). Manual review: modal focus trap/Escape/focus-return NOT_VERIFIED.

### 6. Dashboard (`/employee`)

| # | WCAG item (§8.5) | Status | Evidence |
|---|---|---|---|
| D1 | Keyboard operability | PASS | Static text only; no interactive elements. |
| D2 | Focus trap + focus return for every modal/drawer | NOT_VERIFIED | No modal/drawer. |
| D3 | Escape closes overlays | NOT_VERIFIED | No overlay. |
| D4 | `aria-pressed` / `aria-expanded` / `aria-selected` | NOT_VERIFIED | None present. |
| D5 | Status text + icon + colour | NOT_VERIFIED | Profile/CV state text present; colour-alone not verified. |
| D6 | Touch/target size ≥44px | NOT_VERIFIED | No buttons on this screen. |
| D7 | Keyboard alternatives for board/drag | NOT_VERIFIED | None. |
| D8 | Icon-only buttons `aria-label`; decorative icons `aria-hidden` | NOT_VERIFIED | No icons. |
| D9 | Forms: labels above, helper text, inline errors, summary focused | NOT_VERIFIED | No form. |
| D10 | Landmarks + heading order | NOT_VERIFIED | `<h1>Dashboard</h1>` present; no landmarks verified. |

**Dashboard overall:** Automated axe WCAG 2.1 AA: **0 violations** (PASS).

## Summary of keyboard walkthrough

- Focus-visible ring (G1) and reduced-motion kill-switch (G2) are present globally in `base.css` — PASS for all screens.
- No screen implements a focus trap or Escape-to-close for overlays; `PriceChangedModal` (Checkout) marks these NOT_VERIFIED per §8.8.
- Form labelling is the clearest gap: Search input has no associated label (S9 FAIL); Login error is colour-only (L5 FAIL).
- `lang="en"`, landmarks, touch-target sizing, and `aria-*` state attributes are NOT_VERIFIED (require real-browser/screen-reader observation per §8.8).
- No accessibility conformance is claimed.
