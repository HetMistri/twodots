# Contrast Report (computed from design tokens)

**Project:** Twodots — Recruitment & Talent-Discovery SaaS Platform  
**Task:** FE-9.13 Accessibility verification  
**Source of truth:** `client/src/styles/tokens.css` (token source of truth per UI_IMPLEMENTATION.md §1/§9)  
**Supplementary:** `docs/design/DESIGN_SYSTEM.md` semantic palette (tokens.css does not define status colours)

**Conformance claim:** None. Token arithmetic alone does not establish WCAG conformance
(UI_IMPLEMENTATION.md §8.5: "never claim AA from token arithmetic alone"; "No accessibility
conformance is claimed for any shipped UI").

## Method

WCAG contrast ratio = (L1 + 0.05) / (L2 + 0.05), where L is relative luminance
(sRGB linearised). WCAG 2.1 AA thresholds:
- Normal text: ≥ 4.5:1
- Large text (≥18pt or ≥14pt bold) and UI components/graphics: ≥ 3:1

Computed with the sRGB relative-luminance formula, not a design tool.

## Tokens in tokens.css

| Token | Hex | Role |
|---|---|---|
| `--color-primary-500` | `#0077B6` | Primary action colour (buttons, links, focus accent) |
| `--color-bg` | `#F6FAFD` | Page background |
| `--color-text` | `#03045E` | Body / primary text |
| `--btn-bg` | `var(--color-primary-500)` | Primary button background (alias of `--color-primary-500`) |

`base.css` additionally defines the focus ring `2px solid var(--color-primary-500)` and a
`prefers-reduced-motion` kill-switch.

## Contrast pairs computed from tokens.css

| # | Foreground | Background | Ratio | AA normal text (≥4.5:1) | AA large text / UI (≥3:1) | Result | Use |
|---|---|---|---|---:|---:|---|---|
| 1 | `#03045E` (`--color-text`) | `#F6FAFD` (`--color-bg`) | 16.92:1 | PASS | PASS | PASS | Body text on page background |
| 2 | `#FFFFFF` | `#0077B6` (`--color-primary-500` / `--btn-bg`) | 4.87:1 | PASS | PASS | PASS | White text on primary button |
| 3 | `#0077B6` (`--color-primary-500`) | `#F6FAFD` (`--color-bg`) | 4.64:1 | PASS | PASS | PASS | Primary text on page background (margin pass) |
| 4 | `#03045E` (`--color-text`) | `#FFFFFF` | 17.75:1 | PASS | PASS | PASS | Body text on white card surface |
| 5 | `#64748B` (ink-500) | `#F6FAFD` (`--color-bg`) | 4.53:1 | PASS | PASS | PASS | Muted helper text on page background (margin pass) |

## Supplementary: semantic status colours (DESIGN_SYSTEM.md, not in tokens.css)

| # | Foreground | Background | Ratio | AA normal (≥4.5:1) | AA large / UI (≥3:1) | Result | Note |
|---|---|---|---|---:|---:|---|---|
| 6 | `#0096C7` (info) | `#FFFFFF` | 3.39:1 | FAIL | PASS | FAIL (normal) | Info colour fails AA for normal text on white; usable only for large text/UI |
| 7 | `#1F9D63` (success) | `#FFFFFF` | 3.46:1 | FAIL | PASS | FAIL (normal) | Success colour fails AA for normal text on white; pair with label/icon, never colour alone |
| 8 | `#B45309` (warning) | `#FFFFFF` | 5.02:1 | PASS | PASS | PASS | |
| 9 | `#DC2626` (danger) | `#FFFFFF` | 4.83:1 | PASS | PASS | PASS | |
| 10 | `#94A3B8` (ink-300, disabled) | `#FFFFFF` | 2.56:1 | FAIL | FAIL | FAIL | Disabled text — expected low; ensure disabled controls are non-focusable and paired with an enabled alternative |

## Findings

1. **Core token pairs (1–5) pass WCAG 2.1 AA** for both normal and large text. The two
   margin cases (`--color-primary-500` on `--color-bg` at 4.64:1 and ink-500 on `--color-bg`
   at 4.53:1) pass but are close to the 4.5:1 line — any future darkening of `--color-bg` or
   lightening of `--color-primary-500` should be re-checked.
2. **Info (`#0096C7`) and success (`#1F9D63`) fail AA for normal text on white** (3.39:1 and
   3.46:1). Per §8.5, status must never be colour alone; these colours are acceptable only
   when paired with a text label and/or icon, and only at large text sizes or as UI component
   colours (≥3:1).
3. **Disabled text (`#94A3B8`) at 2.56:1 fails AA** — acceptable only because it is disabled
   (non-interactive); must not be used for any readable or actionable text.
4. **`--color-primary-500` (#0077B6) is the focus-ring colour** (base.css). 4.64:1 against
   `--color-bg` passes AA for UI components (≥3:1).

## Limitation

Contrast was computed from static token values. It does not account for:
- Text rendered over images, gradients, or semi-transparent overlays.
- Actual rendered font sizes (large-text threshold) per component.
- Focus-ring visibility against coloured backgrounds (verified structurally in base.css, not
  measured per surface).

No accessibility conformance is claimed.
