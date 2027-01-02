> **NON-BINDING:** This document is a non-binding design suggestion record restored verbatim from git commit `f7286f5` on 2026-12-30 (it was deleted in `16d2b89`). Suggestions here are not approved product/design decisions unless recorded as adopted in its §10 decision log and in `docs/OPEN_QUESTIONS.md`. Prototype pages are not changed by this document alone.
>
**Implementation note:** The React frontend has been implemented independently of this suggestion record (118 source files, 52+ pages). Adopted suggestions visible in the actual code include: plain-language copy sweep, notification bell removed from all app pages, zero-results state, CV-failed state, session-expired specimens, payment-confirming panel, Terms/Privacy skeleton routes, reset-password state, and "Purchased profiles" glossary. Deferred suggestions remain tracked in §10 and `docs/OPEN_QUESTIONS.md` (OQ-016 candidate label, OQ-029 Terms/Privacy ownership, OQ-030 bell scope).

---

# Twodots — Design Suggestions (SaaS Alignment)

**Status:** Suggestions only — updated 2026-12-17 (owner prototype-intent clarification incorporated); engineering review 2026-12-17 recorded decisions in §10 (product/legal items deferred to the client via OPEN_QUESTIONS). **No prototype page has been changed by this document, and none should be by adopting a suggestion below.**
**Scope:** `docs/design/pages/` (46 hi-fi prototype pages + hub), governed by `DESIGN_SYSTEM.md` and `SAAS_UI_POLICY.md`.
**Companions:** `WIREFRAME_GUIDE.md` (inventory), `docs/ARCHITECTURE.md` §12, `docs/IMPLEMENTATION_PLAN.md`, `docs/OPEN_QUESTIONS.md`, `docs/BUSINESS_RULES.md`.

---

## 0. Prototype intent — read this first

Confirmed by the project owner (2026-12-17):

- **Purpose:** the prototype exists so the **client can understand the content, design style, and layouts** before development. It is a review artifact, not a product increment.
- **Static reference only:** pages call **no endpoints**, load **no dynamic data**, and prove no integrations. In-page demo behaviour (modals, drawers, toggles, filter sheet) exists only to convey layout/state. Do not invest in wiring the prototype up; review effort belongs on content, style, and layout approval.
- **Duplication is intentional:** the same screen appears under different `.html` names per panel/role (e.g. separate subadmin/superadmin dashboards, prices, tickets, settings) so each role's content can be judged in context. Finding "the same screen twice" is therefore **expected, not a defect**. Consolidation into shared screens/components happens **during actual development** (§4, §8).
- **What suggestions in this file mean:** each item is a recommendation for (a) a client decision on content/layout/style while reviewing the prototype, and/or (b) how that screen should be built once during development. Wording such as "merge", "remove", or "add a page" always refers to the **built application**, never to editing prototype HTML.

### How to use this document

1. Review the prototype for content/style/layout per §1's checklist.
2. For each suggestion, record the client's decision in the §10 log (adopt / reject / defer + date + who decided). Suggestions needing a product decision also get an entry in `docs/OPEN_QUESTIONS.md`.
3. Adopted suggestions are implemented during the React port (shared components, real API data) and synced into `WIREFRAME_GUIDE.md` / `ARCHITECTURE.md` / `IMPLEMENTATION_PLAN.md` at that time. The prototype files remain the frozen review reference.

### Review checklist (per screen, 2 minutes)

- [ ] Content: is everything here true, needed, and in words a regular user understands? (§§3, 6)
- [ ] Style: tokens/layout consistent with `DESIGN_SYSTEM.md` (solid palette, Poppins/Open Sans, slightly-rounded)?
- [ ] Layout: primary action obvious in 5 seconds? Works at mobile width per the responsive contract?
- [ ] Sample story: do names/prices/orders make sense as one story across screens? (§5)
- [ ] Duplicates: if this screen exists for another role too, which copy is canonical at build time? (§4)

### SaaS alignment principles referenced below

1. **Time-to-value:** shortest honest path to the user's first outcome (employee: a confirmable profile; employer: first relevant candidate), then progressive disclosure.
2. **Plain language:** users see outcomes ("unlocked", "paid ₹2,500"), never system mechanics (paise, webhooks, snapshots, model versions, entitlements).
3. **One job per screen in the built app:** if two built screens answer the same user question, merge them (tabs/sections) — prototype copies stay separate for review.
4. **Hide internals, keep receipts:** order number/date/total/status for the user's own records; provider IDs, versions, audit detail belong in admin/support surfaces only.
5. **Errors help recovery:** plain-language primary message + next action; codes stay small/support-facing.
6. **Consistency is learnability:** one term per concept in the built app (§7 glossary).

---

## 1. Findings at a glance

| # | Area | Finding (prototype context → build implication) |
|---|---|---|
| A | Missing screens | No reset-confirm, Terms, Privacy, 404, session-expired, or payment-pending screen; notification bell has no destination. → Build these during porting (§3); prototype need not grow pages unless the client wants them for review |
| B | Repeated screens | Subadmin/Superadmin sets (19 files), support ×4, settings ×4, employer histories ×3, employee profile cluster — **intentional per-role review copies**. → Consolidate at build time per §4, picking a canonical copy per set |
| C | Jargon leakage | Shared payment/order modal on 45 files exposes "Immutable snapshot", paise, Razorpay IDs, price versions to employees/unrelated screens; checkout mentions webhooks; ML screen mentions model version/"priceable". → Plain-language replacements for the built UI, client to approve (§6) |
| D | Sample-data story | One sample order (`ORD-2081`, ₹2,500 = ₹1,500 + ₹1,000) recurs everywhere; candidates are `Candidate IT-104`/`CA-031` anonymously but `Aarav Kapoor` on the purchased profile. → Confirm the intended story with the client (§5); no dynamic data needed |
| E | Time-to-value | Employee 5-step wizard and employer hiring-profile step front-load configuration before value. → Build as account-first + dashboard checklist (§4.5) |
| F | Dashboard content | Employee/employer KPI/charts risk vanity metrics. → Next-action-first home (§4.6); Superadmin exception dashboard stays |

---

## 2. Review guidance: what to judge, what to ignore

**Judge:** information hierarchy, content correctness/completeness, plain language, layout at desktop/mobile widths, state coverage (empty/loading/error/locked), visual style consistency.

**Ignore (by design):** absence of API calls or real data, hardcoded sample values, duplicated shell/modal markup across files, inline demo JS, identical content repeated per role file. None of these need "fixing" in the prototype; §4/§8 say how development handles them.

---

## 3. Missing screens — build during development (prototype additions optional)

Unless the client explicitly wants a missing screen drawn for review, treat these as **build-time screens** in the stated phase. Adding them as prototype pages is a client-review choice, not a prerequisite.

| Screen | Why the built app needs it | Suggested route/state | Phase / decision |
|---|---|---|---|
| Set-new-password (reset confirm) | `forgot-password.html` starts recovery; the emailed link needs a landing page. Backend endpoint already catalogued (ARCH §11.2) | `/reset-password` (token from URL; new + confirm password; same validation pattern as login) | Phase 1; no product decision needed |
| Reset email sent confirmation | Prevents duplicate requests; sets expiry expectations | State on forgot-password page (not a route): "Check your email…" + resend throttle note | Phase 1 |
| Terms of Service | Linked at signup (legal clarity per SAAS policy §5) but no page exists | `/terms` (public; footer + signup) | Wording = owner/legal item |
| Privacy Policy | Candidate PII/CV promises in the UI need a policy behind them | `/privacy` (public; footer + signup) | Wording = owner/legal item |
| 404 / not found | Stale links/shared URLs/role changes need a designed landing | SPA catch-all: plain message + role-home CTA | Phase 1 (routing shell) |
| Session expired | Cookie sessions will expire mid-task (long CV review, cart). Silent submit failure loses work | Login redirect with safe `next` return; only promise preserved drafts that are server-saved | Phase 1; define saved-draft scope first |
| Payment "confirming…" pending | Razorpay return → backend verification → webhook is asynchronous (ARCH §8.4); success/failure modals exist but the in-between state — peak user anxiety — is undesigned | Checkout/order-status state: "Confirming your payment — don't pay again" while polling backend status | Phase 5; needs OQ-026 status mapping |
| CV processing failed | Upload shows scanning/suggestion; unreadable file needs a recoverable state + manual-entry path (already required, ARCH §8.6) | State on upload screen: "We couldn't read this file — try another PDF/DOCX or fill details manually" | Phase 3 |
| Zero-results (distinct from empty) | SAAS policy §4 requires both; `states-components.html` shows empty but no filtered-zero-results example | Component-kit state: "No candidates match — Clear filters" on search | Phase 4 / kit |
| Notifications destination **[approval]** | Bell renders on every app page; no notifications page/API/scope exists. A dead control is worse than none | Build-time choice: (a) omit bell until a notifications feature is approved, or (b) approve scope + page. Recommended default: (a) | **Approval required** if built |

Explicitly **not** suggested: help/FAQ centre, saved searches, candidate alerts, notification-preference centre — new scope with no approved backlog item. Support tickets already cover help.

## 4. Repeated screens — consolidation guidance for development

Prototype copies stay as-is for review. At build time, build each set **once**; the "canonical copy" column says which prototype file's content/layout should win, which is the decision the client is really making during review.

### 4.1 Admin: Subadmin (9) + Superadmin (10) → one `/admin/*`

Build one permission-filtered admin workspace (`GET /auth/me` drives nav/actions, ARCH §7/§12). Canonical sources: editable Superadmin screens for structure (dashboard exception strip, permission matrix, ticket board/inspector, platform settings as gated sections); Subadmin files define the restricted experience (e.g. read-only prices is the same screen with `manage_profile_prices` gating, not a separate page). Genuinely separate surfaces: permission-group and Subadmin management (Superadmin-only per owner decision 2026-12-31) and "Your access" (Subadmin self-view).

### 4.2 Support ×4 → one tickets component

`employee-support` / `employer-support` (owner view) and staff queue/board/inspector (canonical: `superadmin-tickets-refunds.html`) become one component: owners see only their tickets; staff see queue/table/board + inspector by permission. Note the Subadmin prototype page lacks board/inspector — treat it as the restricted staff view of the same component, not a separate design to build.

### 4.3 Settings ×4 → shared shell, role sections

One settings shell per user type, sections by job (Account & security / Preferences / Notifications-if-any / admin-only). Prototype per-role files approve the *sections*, not four separate builds.

### 4.4 Employer histories ×3 → one Purchased profiles area

`employer-my-purchases`, `employer-orders-payments`, `employer-download-history` each approve one tab's content: **Profiles** (unlocked candidates + current-CV download) · **Orders & payments** (receipts/status) · **Downloads** (plain-language history). Build as one tabbed `/employer/purchases`. Standardise the label "Purchased profiles" (§7).

### 4.5 Employee cluster + registration wizards → profile, preferences, checklist

- Build: **My profile** (public content + completion) · **Preferences** (job status/visibility — keep the prototype's invariant wording verbatim in spirit) · **Account settings**; CV versions become a history section inside Upload CV (current first).
- Wizards: keep the prototype's skip logic (account step required, rest skippable, honest Added/Skipped summary). Build sequence as **account → dashboard checklist** (Upload CV → Review & confirm → Preferences) reusing wizard screens as steps, rather than a 5-step gate before first value. Employer "Hiring profile" step: defer to a contextual prompt after first search/cart; company basics stay at signup.
- Backend phasing already matches this (Phase 1 account + employer shell; Phase 3 profile/CV) — skipping a step must never block login.

### 4.6 Dashboards per role → shared shell, role-specific first block

Build one app shell; first content block differs by job: employee = blocking next step + completion; employer = cart/search next step + recent purchases; admin = needs-attention/exception queues (Superadmin prototype pattern generalised). Demote employee/employer KPI charts unless each answers one question in a sentence and links to its queue.

## 5. Sample-data story — confirm once with the client (no dynamism needed)

The prototype deliberately reuses one cast of sample entities, which is good for review — but two points deserve an explicit client confirmation so nobody approves a contradiction:

1. **Anonymous → named reveal:** search/preview/cart show `Candidate IT-104` / `CA-031`; the purchased profile shows a real name (`Aarav Kapoor`). Is "identity revealed only after purchase" the intended story? That is a *different* answer from OQ-016's current recommendation (show full name in previews). Record the outcome against OQ-016/OQ-004 — whichever is decided, apply one consistent label story across search → preview → cart → purchase.
2. **Money story is coherent — keep it that way in review:** ₹1,500 (IT·WordPress) + ₹1,000 (CA) = ₹2,500 total recurs consistently. Receipts in the built app should show ₹ only (§6); paise/provider IDs in the prototype modal are review scaffolding, not approved copy.

No action on the prototype: if the client confirms the story, note it in §10; if they want different sample names/prices for the next review round, that's a prototype edit by the design owner, outside this document.

## 6. Content regular users do not need — plain-language approvals

Client-facing copy decisions to approve now; replacements apply in the built UI. (Admin-only internals — permission risk tiers, audit codes, webhook records — are appropriate for Superadmin and stay.)

| Current prototype copy (where) | Why users don't need it | Suggested built-UI replacement |
|---|---|---|
| "Immutable snapshot", "Category snapshot", "Price version v4" (shared order modal, 45 files) | Integrity mechanics; leaked onto employee/unrelated screens via duplicated modal | Receipt: `Order #ORD-2081 · 2 profiles · ₹2,500 · Paid`. Cart: "Prices are confirmed at checkout." Versions/snapshots only in admin order detail |
| "(250,000 paise)" beside ₹ totals | Paise is a storage rule, not display copy | ₹ amounts only |
| Razorpay IDs (`order_9fK2x…`, `pay_7Hq…`) in user receipts | Reconciliation detail for support/admin | Full IDs only in admin/support detail (copyable); users keep Order # |
| "Duplicate callbacks/webhooks cannot double-charge or double-grant" (checkout) | Backend concepts reassuring engineers | "You won't be charged twice for the same profiles." |
| "Payment Paid · verified" / "verified Razorpay payment" | System narration | "Payment confirmed" / "Unlocked instantly after payment" |
| "entitlement" (shared copy, 24+ files) | Internal/legalistic noun | "Purchased" / "unlocked" |
| "Suggested by ML · model v1.2 · Draft only · …priceable" (`employee-review-confirm`) | Model version + "priceable" mean nothing to candidates | "AI suggestion from your CV — check it, fix anything, then confirm. Once you confirm, employers can find you." (Model/version/confidence stay in audit metadata, ARCH §8.2; no invented confidence per OQ-028.) Keep human-in-control framing: suggested → corrected → confirmed (D28–D30) |
| "Visibility decides discoverability" (`employee-visibility-preferences`) | Jargon; the following invariant sentence is excellent | "Who can find you" + keep: "Contact & CV are never shown until an employer purchases your profile — that's always on." |
| "SLA" (`employee-support`) | Support-internal metric | Publish only a keepable promise ("We usually reply within 2 working days") or omit timing |
| Error code as headline | Codes are for support/keyboard traceability (SAAS §8) | Plain message + next action as headline; E-code small/muted beneath |

## 7. Consistency & SaaS polish for the build

- **Glossary (built app, one term each):** Purchased profiles (destination) · unlocked (state) · Order (receipt) · Payment confirmed (status) · Downloaded on \<date\> (history). Retire in user UI: entitlement, snapshot, price version, competing "My purchases" label.
- **Candidate label:** one style across search/preview/cart/checkout/orders/downloads, per the OQ-016 outcome (§5).
- **Mobile nav:** prototype topbar+drawer is acceptable; decide at build time whether role primary destinations also need bottom navigation. Don't ship both patterns inconsistently.
- **Tables on mobile:** admin tables scroll in wrapper (contract); employer-facing lists become card rows under 560px so amounts/actions never scroll horizontally.
- **Charts:** printed values + adjacent data always; drop any chart whose question can't be stated in one sentence.
- **States:** skeleton/empty/error/locked patterns from `states-components` carry into components; add zero-results (§3). Empty states get exactly one primary CTA.
- **Accessibility:** `DESIGN_SYSTEM.md` §9 is unverified — full keyboard/screen-reader/contrast/responsive pass is a Phase 8.5 exit gate on the React port, not a prototype claim (§9 of that doc).

## 8. Prototype → built route/component map (consolidation plan)

| Prototype file(s) | Built as |
|---|---|
| `landing`, `login`, `register`, `forgot-password` (+ §3 additions) | `/`, `/login`, `/register`, `/forgot-password`, `/reset-password`, `/terms`, `/privacy`, `*` (404) |
| `employee-register`, `employee-upload-cv`, `employee-review-confirm`, `employee-cv-versions` | `/register/employee` → dashboard checklist reusing upload/review components; CV history section inside upload |
| `employee-profile`, `employee-visibility-preferences`, `employee-settings`, `employee-dashboard` | `/employee/profile`, `/employee/preferences`, `/employee/settings`, `/employee` |
| `employer-candidate-search`, `employer-candidate-preview`, `employer-full-profile` | `/employer/search`, `/employer/candidates/:id/preview`, `/employer/candidates/:id` (entitlement-gated) |
| `employer-cart`, `employer-checkout` | `/employer/cart`, `/employer/checkout` (focus mode + confirming-payment state §3) |
| `employer-my-purchases`, `employer-orders-payments`, `employer-download-history` | One tabbed `/employer/purchases` (§4.4) |
| `employer-company-profile`, `employer-dashboard`, `employer-settings` | `/employer/company`, `/employer`, `/employer/settings` |
| `employee-support`, `employer-support`, `subadmin-support-tickets`, `superadmin-tickets-refunds` | One tickets component: `/tickets`, `/tickets/mine` (owners); `/admin/tickets` (staff queue/board/inspector by permission) |
| `subadmin-*` (9) + `superadmin-*` (10) | One permission-filtered `/admin/*` (§4.1); canonical sources noted there |
| `states-components` | Component kit reference only — **not a routed page** |
| (topbar bell, all pages) | Omit in build unless notifications approved (§3) |

## 9. Prioritised backlog

**P0 — client decisions during prototype review:** candidate-label story (§5 → OQ-016); plain-language direction (§6); tabbed Purchases merge (§4.4); bell omit-vs-approve (§3) **[approval if built]**; Terms/Privacy content ownership (§3); confirming the static/duplicated nature needs no prototype rework (§0).

**P1 — build order:** Phase 1: reset-confirm/email-sent states, Terms/Privacy/404 routes, session-expired behaviour, shared shell/UI-kit extraction, E-code backend mapping (IMPLEMENTATION_PLAN 1.12). Phase 3: CV-failed state, wizard→checklist. Phase 4: zero-results state. Phase 5: payment-confirming state. Phases 3–6: §4 consolidations as each area is built.

**P2 — polish:** glossary sweep (§7), mobile bottom-nav decision, landing trim (single pay-per-profile promise, no job/ATS implications), chart pruning, full accessibility verification (Phase 8.5 gate).

## 10. Decision log

Record client/owner decisions here; adopted items then move into the port tasks and companion docs. Prototype HTML is edited only if the design owner chooses a new review round — never as a side effect of this file.

| Date | Suggestion (§) | Client problem it solves | Decision (adopt / reject / defer) | Decided by | Ref (OQ / plan task) |
|---|---|---|---|---|---|
| 2026-12-17 | §0 Prototype intent: static, per-role duplicates intentional, consolidate at build | Prevents treating review copies as defects or wiring the prototype | **Adopted as working assumption** (owner clarification) | Project owner | `WIREFRAME_GUIDE.md` status note |
| 2026-12-17 | §3 Build-time screens: reset-confirm, reset-sent state, 404, CV-failed state, zero-results state | Recovery/activation completeness; endpoints already catalogued (ARCH §11.2 reset request/confirm; plan 1.3) | **Adopted** — build in stated phases (1.9, Phase 3 CV, Phase 4 zero-results); no prototype pages added | Engineering review 2026-12-17* | Plan 1.3/1.9; ARCH §11.2 |
| 2026-12-17 | §3 Terms / Privacy routes | Legal clarity behind signup + PII promises | **Adopted (routes, Phase 1); wording deferred** — owner/legal content required, no invented copy (`OQ-029`) | Engineering review 2026-12-17* | OQ-029; plan 1.9 |
| 2026-12-17 | §3 Session-expired behaviour | Avoid silent work loss on cookie expiry | **Deferred scope decision** — recommendation: login redirect with safe `next`, promise only server-saved drafts | Engineering review 2026-12-17* | OQ-031 |
| 2026-12-17 | §3 Payment "confirming…" state | Peak-anxiety gap between Razorpay return and verified fulfilment (ARCH §8.4) | **Adopted for Phase 5**, gated on status mapping | Engineering review 2026-12-17* | OQ-026; ARCH §8.4 |
| 2026-12-17 | §3 Notification bell → (a) omit until approved | Dead control on 22 app pages is worse than none; OQ-018 already defers notification emails, OBR-009 defers optional notifications | **Adopted default (a): omit bell + notifications in build until scope approved**; prototype bell stays a review artifact only | Engineering review 2026-12-17* | OQ-030 (related OQ-015/OQ-018) |
| 2026-12-17 | §4 Consolidations (admin ×19→`/admin/*`, support ×4→one component, settings shell, employer histories→tabbed Purchases, employee cluster, wizard→account+checklist, dashboard first-blocks) | Build once, permission-filtered; canonical-copy choices are the real client decisions | **Adopted as build-time guidance** with the canonical files named per subsection; prototype copies frozen for review. Wizard sequencing note already reflected in plan 1.9 (account here, profile/CV Phase 3, skip never blocks login) | Engineering review 2026-12-17* | Plan 1.9/1.12; ARCH §7/§12 |
| 2026-12-17 | §5.1 Candidate label story (anonymous → named reveal) | Prototype contradicts OQ-016's current recommendation (show full name); one consistent story must govern search→purchase | **Deferred — client decision required.** No prototype change; interim anonymous label stands until OQ-016 closes either way | Engineering review 2026-12-17* | OQ-016 (+OQ-004) |
| 2026-12-17 | §5.2 Money story coherence (₹1,500+₹1,000=₹2,500) | Review consistency across screens | **Adopted** — keep the single cast; receipts show ₹ only at build (§6) | Engineering review 2026-12-17* | §6 |
| 2026-12-17 | §6 Plain-language replacements (snapshot/paise/provider IDs/webhook & entitlement jargon, ML copy, visibility heading, error-code-as-headline) — verified wider than stated: jargon strings occur in 45/47 prototype files via the duplicated order modal | Regular users/receipts must not carry backend mechanics | **Adopted as built-UI copy direction** (replacement table approved; admin-only internals retained in admin surfaces). SLA line: publish only a promise support ops confirms, else omit | Engineering review 2026-12-17* | BUSINESS_RULES BR-PAY/BR-EMP; OQ-025/OQ-028 (ML wording keeps suggest→correct→confirm) |
| 2026-12-17 | §7 Glossary, candidate-label consistency, mobile nav, mobile tables, chart pruning, states, accessibility gate | One term per concept; no dual nav patterns; unverified a11y claims must not ship | **Adopted** (glossary + card-rows <560px + chart-question rule + 8.5 gate already in plan). Bottom-navigation: **deferred to Phase 1 shell build**, recommendation drawer-only v1 | Engineering review 2026-12-17* | Plan 8.5; DESIGN_SYSTEM §9 |
| 2026-12-17 | §8 Route/component consolidation map | Prevents rebuilding per-role copies 1:1 | **Adopted as the porting map** | Engineering review 2026-12-17* | Plan 1.9/1.12 |
| 2026-12-17 | §9 Prioritised backlog (P0 decisions / P1 build order / P2 polish) | Sequencing | **Adopted ordering**; P0 product decisions outstanding are OQ-016 (label), OQ-029 (Terms/Privacy ownership), OQ-030 (bell scope) | Engineering review 2026-12-17* | OQ-016/OQ-029/OQ-030 |

| 2026-12-17 | §§3, 6, 7 (adopted subset) — prototype implementation | Owner instructed: implement all valid suggestions. Applied to the prototype: reset-password + reset-sent state, Terms/Privacy skeleton routes, 404, CV-failed state, zero-results + session-expired specimens, payment-confirming panel, session-expired login notice, plain-language sweep (receipt-style order modal on user pages with provider IDs/versions removed, paise removed, ML/visibility/SLA copy, "Purchased profiles" glossary), notification bell removed from all app pages (adopted default §3). §4 consolidations and §5.1 remain build-time/client decisions per §0 — prototype copies intentionally stay separate | **Implemented in prototype** (adopted rows above; deferred rows unchanged) | Owner instruction 2026-12-17; engineering execution | OQ-016/OQ-029/OQ-030/OQ-031 for deferred items |

\* Engineering-review decisions recorded 2026-12-17 at the owner's request to check and consider these suggestions. Items marked deferred still need the client/owner decision in the referenced OQ before build. Prototype HTML was edited only for the implementation row directly above, under explicit owner instruction.
