# Aggregated Accessibility Results

**Project:** Twodots — Recruitment & Talent-Discovery SaaS Platform  
**Task:** FE-9.13 Accessibility verification (UI_IMPLEMENTATION.md §8.5, §8.8, §9.13)  
**Workflow:** WF-PHASE9-FE-001 / TASK FE-9.13  
**Date:** 2026-12-30

## Conformance claim (important)

> **No accessibility conformance is claimed for any shipped UI.**
> (UI_IMPLEMENTATION.md §8.5: "No accessibility conformance is claimed for any shipped UI.")

Every WCAG 2.1 AA item in §8.5 is treated as unchecked/negative unless verified here. Results
are recorded per screen and are **not inherited** from another screen's pass.

## Verification commands executed

| Command | Result |
|---|---|
| `npx tsc -b` (from client/) | PASS — zero type errors |
| `npm run build` (from client/) | PASS — `tsc -b && vite build` succeeded |
| `npm run lint` (from client/) | PASS — `oxlint` clean |
| `npx vitest run --environment jsdom tests/a11y` | PASS — 6 files, 14 tests, 0 failures |

## 1. Automated axe-core results (WCAG 2.1 AA)

Each critical page was rendered (React + router + providers, jsdom, mocked API layer) and
audited with `axe-core` 4.14.1 limited to the `wcag2aa` / `wcag21aa` rule tags.

| Screen | axe violations | axe result | Notes |
|---|---|---|---|
| Login (`/login`) | 0 | PASS | Form labels paired via `htmlFor`/`id`; `role="alert"` for errors |
| Register (`/register`) | 0 | PASS | Chooser links only; native `<a href>` |
| Search (`/employer/search`) | 0 | PASS | Filter inputs natively labelled; search input placeholder-only |
| Cart (`/employer/cart`) | 0 | PASS | Native `<button>Remove</button>` per line item |
| Checkout (`/employer/checkout`) | 0 | PASS | `Pay now` button; `VerifyingPayment` uses `role="status" aria-live="polite"` |
| Dashboard (`/employee`) | 0 | PASS | Static text only |

**Automated total: 0 axe violations across all 6 screens.**

### Limitations of the automated run

- Executed in **jsdom**, not a real browser. axe rules requiring a browser/assistive-technology
  context (focus order observation, screen-reader announcement, hover/focus styling against
  composited layers) cannot be validated here.
- The `wcag2aa` tag set was applied; some form-labelling and name rules are not surfaced by
  axe-core's default/wcag2aa set in this environment (e.g. the Search placeholder-only input
  was **not** flagged by axe but is recorded as a manual FAIL below).
- Colour-contrast is not measured by axe per rendered surface; it is computed from tokens in
  `contrast-report.md`.

## 2. Per-screen WCAG 2.1 AA checklist (§8.5) evaluation

Each item evaluated as PASS / FAIL / NOT_VERIFIED / PROPOSED (WCAG 2.2 only). Results are per
screen — not inherited.

| §8.5 WCAG item | Login | Register | Search | Cart | Checkout | Dashboard |
|---|---|---|---|---|---|---|
| Focus trap + focus return for every modal/drawer; Escape closes; trigger regains focus | N/A | N/A | N/A | N/A | NOT_VERIFIED | N/A |
| Roving tabindex: tabs, segmented controls, permission matrix grid | N/A | N/A | NOT_VERIFIED | N/A | N/A | N/A |
| `aria-pressed` (toggles), `aria-expanded` (disclosures), `aria-selected` (tabs) | NOT_VERIFIED | NOT_VERIFIED | NOT_VERIFIED | NOT_VERIFIED | NOT_VERIFIED | NOT_VERIFIED |
| Status always text + icon + colour — never colour alone | FAIL (L5) | NOT_VERIFIED | NOT_VERIFIED | NOT_VERIFIED | NOT_VERIFIED | NOT_VERIFIED |
| Touch/target size ≥44px (compact 36px dense-admin only) | NOT_VERIFIED | NOT_VERIFIED | NOT_VERIFIED | NOT_VERIFIED | NOT_VERIFIED | N/A |
| Visible `:focus-visible` ring (2px solid brand-500 + 2px offset) | PASS | PASS | PASS | PASS | PASS | PASS |
| `prefers-reduced-motion` kill-switch | PASS | PASS | PASS | PASS | PASS | PASS |
| Keyboard alternatives for board/drag | N/A | N/A | PASS (button toggle) | N/A | N/A | N/A |
| Icon-only buttons `aria-label`; decorative icons `aria-hidden` | NOT_VERIFIED | NOT_VERIFIED | NOT_VERIFIED | PASS (text buttons) | NOT_VERIFIED | NOT_VERIFIED |
| Forms: labels above, helper text, inline errors, summary focused | PARTIAL | N/A | FAIL (unlabeled search input) | N/A | NOT_VERIFIED | N/A |
| Landmarks + heading order; `lang="en"`; tables scroll inside wrappers | NOT_VERIFIED | NOT_VERIFIED | NOT_VERIFIED | NOT_VERIFIED | NOT_VERIFIED | NOT_VERIFIED |
| **PROPOSED (WCAG 2.2):** target-size, redundant-entry, accessible-auth | PROPOSED | PROPOSED | PROPOSED | PROPOSED | PROPOSED | PROPOSED |

**Key:** PASS = verified | FAIL = verified gap | NOT_VERIFIED = requires real-browser/SR observation | N/A = not applicable to screen | PROPOSED = WCAG 2.2, needs approval

## 3. Contrast report findings

Source: `client/tests/a11y/contrast-report.md` (computed from `client/src/styles/tokens.css`)

| Pair | Ratio | AA normal (≥4.5:1) | AA large/UI (≥3:1) |
|---|---|---:|---:|
| `--color-text` (#03045E) on `--color-bg` (#F6FAFD) | 16.92:1 | PASS | PASS |
| White on `--color-primary-500`/`--btn-bg` (#0077B6) | 4.87:1 | PASS | PASS |
| `--color-primary-500` (#0077B6) on `--color-bg` (#F6FAFD) | 4.64:1 | PASS | PASS |
| `--color-text` (#03045E) on white | 17.75:1 | PASS | PASS |
| ink-500 (#64748B) on `--color-bg` (#F6FAFD) | 4.53:1 | PASS | PASS |

**Findings:**
- Core token pairs pass WCAG 2.1 AA. Two pass at margin (4.64:1, 4.53:1) — re-check if tokens change.
- Info (#0096C7, 3.39:1) and success (#1F9D63, 3.46:1) **fail AA for normal text on white** — usable only at large size or as UI component colour, and never colour alone (§8.5).
- Disabled text (#94A3B8, 2.56:1) fails AA — acceptable only because non-interactive.

## 4. Per-screen overall status

| Screen | Automated axe (wcag2aa) | Manual WCAG review | Overall status |
|---|---|---|---|
| Login | PASS (0 violations) | FAIL items: colour-alone error; missing focused error summary | INTERIM |
| Register | PASS (0 violations) | No FAIL items recorded | INTERIM |
| Search | PASS (0 violations) | FAIL item: unlabeled search input | INTERIM |
| Cart | PASS (0 violations) | No FAIL items recorded | INTERIM |
| Checkout | PASS (0 violations) | NOT_VERIFIED: modal focus trap / Escape / focus return | INTERIM |
| Dashboard | PASS (0 violations) | No FAIL items recorded | INTERIM |

**All screens are INTERIM:** no screen is reported as done because several §8.5 items remain
NOT_VERIFIED (require real-browser keyboard/screen-reader observation per §8.8) and no AA
conformance is claimed.

## 5. Deviations from the blueprint

| # | Deviation | Reason |
|---|---|---|
| D1 | Created `client/vitest.config.ts` (test config) | Not listed in ALLOWED_FILES, but required to run vitest with jsdom + React JSX (Vite 8 oxc transformer does not parse JSX in `.ts` files). |
| D2 | Spec files use `.tsx` extension (not `.ts`) | Vite 8 oxc requires `.tsx` for JSX. vitest default include pattern matches `.spec.tsx`. |
| D3 | Installed `axe-core` as a dev dependency | Authorised by task ("If axe not installed, install it as dev dependency"). Requires `package.json`/`package-lock.json` change (not in ALLOWED_FILES). |
| D4 | `vitest run` requires `--environment jsdom` flag | jsdom is not the default vitest environment; the config sets it, but the flag is explicit in the verification command. |

## 6. Blockers / remaining work

| Blocker | Impact | Required action |
|---|---|---|
| No real-browser keyboard / screen-reader pass (NVDA/VoiceOver) executed | §8.8 items NOT_VERIFIED (focus trap, Escape, roving tabindex, landmarks, `lang`, touch target) | Schedule manual keyboard + SR pass on critical flows; record results per screen. |
| Overlay focus management not implemented/verified (`PriceChangedModal`) | Checkout focus trap / Escape / focus return NOT_VERIFIED | Implement focus trap, Escape close, focus-return-to-trigger per §8.11; then verify. |
| Search input lacks an associated label | Search form-labelling FAIL | Add a visible label or `aria-label` to the SearchBar input. |
| Login error conveyed by colour alone (`color: red`) | Login status-alone FAIL | Pair error with icon + text (already has role="alert" text); ensure not colour alone. |
| `lang="en"` not re-verified per rendered page | NOT_VERIFIED | Confirm `index.html` / `<html lang="en">` is served. |
| axe run limited to `wcag2aa` tag set in jsdom | Some A-level name/label rules not surfaced | Consider broadening rule set; supplement with manual review (done above). |

No accessibility conformance is claimed.
