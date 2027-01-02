# Twodots SaaS UI/UX Policy — Design System & Page Architecture

**Status:** adopted policy for all wireframes in `docs/design/pages/` and the React port. Palette/typography remain as finalised in `DESIGN_SYSTEM.md` (solid colours, Poppins/Open Sans, slightly-rounded shapes) — this policy governs *patterns and behaviour*, not a rebrand.
**Sources distilled:** F1Studioz SaaS UI/UX Guide · HackerNoon "10 UI/UX tips for SaaS apps" · The Skins Factory SaaS best practices 2026 · SaaSUI.Design principles · WhatIfDesign SaaS guidelines — plus the ticket/catalogue/RBAC archetype framework in the commissioning brief.

## 1. Governing principles

1. **Clarity over decoration** (Skins Factory): every screen answers *where am I, what matters most, what do I do next* in five seconds. Hierarchy is ranking, not subtraction.
2. **Time-to-value first** (SaaSUI/F1): the shortest honest path to first outcome wins; onboarding guides to a real result, then gets out of the way.
3. **Progressive disclosure** (F1/WhatIf): core job first, detail on demand (filters, drawers, collapsed matrix sections, drill-downs).
4. **Consistency is learnability:** same component = same behaviour everywhere (buttons, tables, modals, toasts, error codes). Users learn the product once.
5. **Feedback for every action; design for recovery** (F1): success/error/loading are designed states, errors say what happened + what to do next, high-impact actions confirm *scaled to consequence*, reversible actions never nag.
6. **Role-based everything:** navigation, dashboards, and visible actions are scoped per role/permission — never one dashboard for everyone (F1/Skins).

## 2. Data-view policies (how collections are browsed)

| View | Twodots usage | Rules |
|---|---|---|
| **Table** | Admin records: users, orders, prices, audit, downloads, purchases (structured, comparable) | Wrapper-contained horizontal scroll (never page-level), sticky-feel header styling, right-aligned tabular money, bulk-action bar on selection (Users), URL-persisted sort/filter in port |
| **List** | Candidate search "List" mode; ticket activity; recent purchases | ≤4 scannable data points per row, status by badge+text (never colour alone), full-row affordances |
| **Gallery/Grid** | Candidate search "Grid" mode (default) — visual sampling of people | Fixed card structure, ≤2 metadata lines under the title (lock line is inline text, not a box), price + primary action always visible, honest fallback states (unpriced = unavailable, never a fake price) |
| **Board** | Superadmin tickets: Under review → In progress → Resolved | Column counts/WIP visible; lean cards only (id, subject, owner, blocker/order); keyboard-alternative path = Table view toggle (drag is never the only way) |
| **Master–detail** | Ticket pages: queue (list) + pinned inspector rail | Metadata (status/owner/priority/linked order/SLA) stays pinned while thread/activity flows beside it; left list keeps context |

**View-switcher policy:** offer a toggle only where the entity genuinely supports two jobs — candidate search (compare-grid vs scan-list) and tickets (triage-table vs workflow-board). Choice persists per user (localStorage demo + `#view=` URL hash in wireframes; workspace-level persistence in production). Default everywhere else: exactly one correct view.

## 3. Page archetypes (structural philosophies)

| Archetype | Twodots pages | Philosophy |
|---|---|---|
| **Dashboard / Overview** | All role dashboards | Exception detection, not data dumping: KPI row (with deltas) → **needs-attention strip** (actionable alerts linking to queues) → charts that each answer one question with values labelled → drill-down links. Superadmin strip live; employee/employer exception = the single blocking next step |
| **Catalog / Marketplace** | Candidate search, preview | Discovery + confidence: facets left (with counts), active-filter chips removable, sort explicit; cards show backend-resolved INR price and state (Add/In cart/Purchased/Unavailable); preview = full page (shareable) with prerequisites + locked fields stated plainly |
| **Cart / Checkout** | Cart, Checkout | Zero-distraction trust: checkout runs in **focus mode** (sidebar/search/notifications hidden), itemised summary with snapshot prices, fees never invented, one dominant Razorpay CTA, failure states that grant nothing and say so |
| **Record detail / Ticket** | Ticket queue + inspector, purchased profile | Context + resolution velocity: pinned inspector (status, owner, priority, linked order, SLA), chronological thread as the main canvas, primary resolution action in the inspector |
| **Admin RBAC** | Subadmins & Groups (tabs, matrix), Your-access (subadmin) | Blast-radius clarity + least privilege: plain-language permissions with descriptions and risk tiers, impact panels ("N members affected"), save confirmation scaled to restricted grants, effective-access preview for the affected user |
| **Auth & onboarding** | Login, register chooser, both registration wizards | Activation over configuration: account step required, everything else skippable with honest Added/Skipped summaries; no approval/payment-proof steps for employers (product rule, stated in UI) |
| **Settings** | Account/settings pages | Grouped by job (Security, Notifications, Platform), dangerous zones separated and styled as such, permission-gated sections explain *who* can grant access instead of dead-ending |

## 4. Cross-page behaviours

- **Modal vs drawer vs full page:** modals = short blocking confirmations and ≤3-field quick creates (refund decision, ban, invite, assign groups); drawers/sheets = mobile filters and mobile nav; full pages = deep entities and shareable detail (candidate preview/purchased profile). Inspector rails are the desktop equivalent of drawers for triage.
- **Four mandatory states** on every view: Loading (layout-shaped skeletons), Empty (why + one primary CTA), Zero-results (distinct from empty: "clear filters" reset), Error (traceable, actionable, input preserved — see §8).
- **URL as state:** view toggles, tabs (`#groups`, `#view=list|board|grid`), and (in production) filters/sort/pagination/open record live in the URL — refresh, Back, and deep links must all work.
- **Permission-aware UI, decided globally:** standard-user sections are **hidden** (cleaner); admin surfaces the user can partially see use **disabled-with-reason** (lock glyph + who can grant + request path). Users never click into a generic 403. Denials are vague (`E301`) by design.
- **Feedback & recovery:** every mutation toasts its result with a next action where useful; destructive/irreversible = confirm with consequences; reversible = toast + undo path in the port.

## 5. Accessibility & trust baselines (release blockers)

- **WCAG 2.1 AA:** 4.5:1 text contrast (solid palette roles in `DESIGN_SYSTEM.md` §2.5), visible focus everywhere, full keyboard operability (tabs/segmented = roving tabindex in port; board alternative = table), `prefers-reduced-motion` respected, 44px targets (compact 36px buttons are dense-admin only, chip-remove hit areas ≥30px).
- **Security visibility in context:** session/permission state is labelled (role chip, "Your access"), AI/ML outputs are labelled as suggestions with human confirmation required (employee review flow), payment trust copy sits at the moment of payment — never buried in help pages.
- **Legal/commercial clarity:** Terms/Privacy linked at signup, prices always INR with backend-resolved snapshots, no dark patterns in upgrade/cancel/refund flows (refund decisions are manual + audited, stated where they happen).
- **India/global:** INR integer-paise money handling, responsive-first for variable bandwidth/devices (no page-level horizontal scroll at 360px+, tables scroll inside wrappers), privacy disclosures aligned to intended markets (final legal review is a launch gate, tracked in `OPEN_QUESTIONS.md`).

## 6. Governance gates (before shipping a screen)

1. States designed: default · hover · focus · loading · empty/zero-results · error · success.
2. Pattern fit: which archetype/view does this match — if none, document why before inventing a layout.
3. Permission behaviour defined (hidden vs disabled-with-reason) and enforced server-side.
4. Error copy coded per §8 below; specific vs vague decided deliberately.
5. Responsive check at 360/390/768/1280px; no page-level horizontal scroll.
6. Activation check: does this screen move its user closer to their first outcome, or does it dump?

## 7. Applied in this pass (traceability)

Catalogue Grid/List toggle with `#view=` URL + persisted choice and inline lock line (`employer-candidate-search.html`) · Ticket Table/Board toggle + pinned inspector rail (`superadmin-tickets-refunds.html` only — the Subadmin ticket page (`subadmin-support-tickets.html`) is a queue/detail variant without the inspector rail or board toggle) · Checkout focus mode (`employer-checkout.html`) · Superadmin dashboard needs-attention strip · Permission matrix + split Subadmins/Groups tabs and coded error system from prior passes.

**Status note:** this policy governs both the prototype and its React port. The React port implements the documented patterns — grid/list toggle with `#view=` URL + persisted choice, table/board toggle with pinned inspector rail, checkout focus mode, superadmin dashboard needs-attention strip, permission matrix with split Subadmins/Groups tabs — across feature frontend code that now exists (118 source files, 52+ pages). Verification (responsive, keyboard, WCAG AA) remains a port-time gate (see `DESIGN_SYSTEM.md` §9 and `docs/IMPLEMENTATION_PLAN.md` Phase 8.5) and **has not yet been performed** — no accessibility conformance claim is made. Known prototype gaps and simplification suggestions are tracked in `docs/design/design-suggestion.md` (restored verbatim from git commit `f7286f5` on 2026-12-30 after deletion in `16d2b89`; **non-binding** — suggestions only, with adopted items recorded in its §10 and in `docs/OPEN_QUESTIONS.md`; prototype pages unchanged by it), `docs/design/WIREFRAME_GUIDE.md` (inventory), and `docs/design/REFERENCES.md` (reference repository). `docs/design/UI_IMPLEMENTATION.md` specifies the port mechanics (Vite/React port architecture, API-client/session+CSRF contract, component consolidation, security+accessibility implementation checklists, testing, and Phase-9 sequence).

## 8. Error messages — traceable, and vague where it matters

Every error is **traceable** (summary link → field, focus moves to the summary) and **intentionally vague** wherever detail would leak account, credential, or permission state. Pattern: error summary on top (`role="alert"`, focused on failed submit) **plus** inline message under the field, `aria-invalid` + `aria-describedby` wired. Error codes (below) are **internal/support-facing identifiers only — never rendered in the built UI**; users see the plain message and next action. Server logs carry internal detail + request ID.

**Specific is safe** (describes the user's own input): `E001` empty field — "Enter your full name" · `E102` email format — "Enter a valid email address" · `E103` password too short — "Password must be at least 8 characters" · `E104` password mismatch — "Passwords do not match" · `E105` terms not accepted · `E401` file type/size — "Only PDF or DOCX, up to the admin-set limit".

**Vague by design** (detail would leak state): `E201` sign-in failed — "Email or password is incorrect" (never which, never whether the account exists) · `E202` account-may-exist — "If an account exists for this email, you'll receive next steps" (register/reset anti-enumeration) · `E301` permission denied — "You don't have access to this section" (no hint what exists behind it) · `E501` payment failed — "Payment didn't complete — no access was granted" (+ retry path; never card/provider internals).

**Implementation contract:** API validation returns `{field, code, message}[]` — codes are the contract, wording is centralised; auth endpoints always return the single E201/E202 shape regardless of cause; denials return E301 with no resource metadata; never log passwords, full CV text, or card data.

**Alignment status:** the backend error envelope (`docs/ARCHITECTURE.md` §11.1) currently emits DRF-style codes (`validation_error`, `not_found`, …), not this E-code taxonomy. The E-codes above are the agreed UX contract; mapping the backend envelope to them (without leaking detail the vague codes exist to hide) is a Phase 1 implementation task. Until then, do not treat the prototype's E-code labels as implemented API behaviour.
