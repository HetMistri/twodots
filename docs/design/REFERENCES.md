# Twodots — Design References

**Date:** 2026-12-30 · **Status:** reference repository for the UI overhaul (FE-FOUNDATION-002). This file records what was consulted, what was adopted, and what was rejected. It is **not** a design authority: `DESIGN_SYSTEM.md` (tokens) and `SAAS_UI_POLICY.md` (patterns) govern; `docs/OPEN_QUESTIONS.md` governs unresolved product decisions.

**Fetch honesty:** the dribbble.com entry below **failed to fetch** — no contents are claimed for it. The saasui.design fetch was thin. Vendor ROI/pricing figures in the LinkedIn/LogicServe guide are **publisher assertions, not evidence**, and are not relied on for any Twodots decision or figure.

## Reference table

| URL | Title / date | Takeaways | Adopt | Avoid | Twodots pages influenced |
|---|---|---|---|---|---|
| https://saasui.design | SaaSUI.Design principles (fetched 2026-12-30; thin fetch — homepage-level material only) | Time-to-value first; shortest honest path to first outcome, then progressive disclosure | Next-step-first dashboards; account step required, rest skippable | Onboarding that front-loads configuration before any value | `employee-dashboard`, `employer-dashboard`, registration wizards |
| https://dribbble.com/tags/saas-ui-ux | Dribbble — SaaS UI/UX tag (**FETCH FAILED 2026-12-30** — no contents claimed) | None — fetch failed; nothing is summarised or relied on. **Retry 2026-12-30:** markdown/text/html fetch all hit an AWS WAF robot challenge (HTML evidence: `awsWafCookieDomainList`, noscript “verify that you're not a robot”); websearch unavailable (HTTP 402); Bing returned no tag shots; DuckDuckGo bot challenge; mirror fetch failed. Conclusion: exclusion stands — **zero patterns adopted from this source**; future use requires human-browser capture. | Nothing (honest no-claim) | Treating shot galleries as UX specifications or evidence | None |
| https://f1studioz.com (F1Studioz SaaS UI/UX guide) | F1Studioz SaaS UI/UX Guide (2026-01-11) | Role-based everything; feedback for every action; design for recovery; progressive disclosure | Role-scoped nav/dashboards; toasts with next actions; error states that preserve input | One generic dashboard for every role | All dashboards, states appendix, support/ticket pages |
| https://www.fuselabcreative.com (FuseLab Creative) | SaaS UX guidance (2026-12-16) | Clarity of primary action; hierarchy is ranking, not subtraction; errors say what happened + what to do next | Ranked density on list/search surfaces; inline + summary errors; specific success toasts with real counts | Decorative hierarchy that hides the primary action | `employer-candidate-search`, states appendix (toasts, form errors), dashboards |
| https://theskinsfactory.com (The Skins Factory) | SaaS best practices (2026-04-28) | Every screen answers "where am I, what matters most, what do I do next" in five seconds; clarity over decoration | Five-second test per screen; needs-attention strips; one primary CTA per empty state | Data-dumping dashboards and vanity KPI rows | All role dashboards, `superadmin-dashboard` needs-attention strip |
| https://www.linkedin.com (LogicServe guide, via LinkedIn) | SaaS UI/UX guide by LogicServe (2026-05-22) | General SaaS UX framing; vendor ROI/pricing figures are **assertions, not evidence** | Only the generic clarity/feedback framing, where it agrees with the pinned policy | Quoting vendor ROI, conversion, or pricing numbers as Twodots evidence; any figure-dependent decision | None directly (no figure adopted) |
| https://saasui.design (login patterns) | SaaS login patterns (2026-06-20) | Login unhappy paths matter: vague credential errors, session-expired recovery with safe return, anti-enumeration copy | Vague 401 copy (never which field, never whether the account exists); session-expired notice promising only server-saved work | Field-specific credential errors; silent session loss | `login.html`, states appendix (401 [E201], session-expired) |
| https://pencilandpaper.io (Pencil & Paper navigation) | Navigation patterns (2026-08-24) | Noun-based navigation labelled by the user's objects/jobs, not the org chart; URL as shareable state | Noun nav (Purchased profiles, Orders & payments, Support); filters/tabs/view in the URL | Verb/system-mechanic labels ("entitlements", "snapshots") in user nav | Sidebars across panels, `employer-candidate-search` (URL filters), ticket pages |

## Consensus principles (across the fetched references)

1. **Time-to-value:** shortest honest path to the first real outcome; configuration follows value, never gates it.
2. **Clarity over decoration:** hierarchy ranks what matters; the primary action is obvious in five seconds.
3. **Feedback for every action, designed for recovery:** loading/empty/error/success are designed states; errors say what happened and what to do next, and preserve user input.
4. **Plain language:** users see outcomes ("unlocked", "paid ₹2,500"), never system mechanics (paise, webhooks, snapshots, model versions).
5. **Consistency is learnability:** the same component behaves the same everywhere; one term per concept.
6. **Unhappy paths are product paths:** vague-where-it-leaks auth errors, session-expired recovery, payment-confirming anxiety, and zero-results-vs-empty distinctions are designed, not improvised.
7. **URL as state:** filters, sort, tabs, view toggles and open records survive refresh, Back, and deep links.

## How each reference influenced the overhaul

- **Login unhappy paths** (saasui login patterns): 401 stays vague [E201 pattern], session-expired promises only server-saved work, account-may-exist copy stays anti-enumeration.
- **Noun navigation** (Pencil & Paper): destinations are named for user objects — Purchased profiles, Orders & payments, Support tickets — with system nouns kept to admin/support surfaces.
- **Ranked density** (FuseLab, Skins Factory): dashboards lead with the next step / needs-attention strip; search cards keep price + state + primary action visible with ≤2 metadata lines.
- **URL filters** (Pencil & Paper, F1Studioz): candidate search filters/sort/view and ticket table/board toggles live in the URL at port time.
- **Trust at the action moment** (F1Studioz, Skins Factory): payment trust copy sits on checkout ("Pay securely with Razorpay", "no access granted" on failure), not buried in help pages; verifying/webhook-pending states grant nothing.
- **Specific errors** (FuseLab, F1Studioz): inline + summary form errors with focus moves; toasts report the real saved result with counts ("2 profiles unlocked"), never a bare "Done!".

## Rejected patterns (considered, not adopted)

- **Conversational/AI-first interfaces** (chat-as-primary-navigation): Twodots is a structured catalogue + ticket product; ML is limited to CV extraction/category suggestions with employee confirmation. Not adopted.
- **SSO / passkey additions:** the approved auth architecture is Django sessions + CSRF. SSO/passkeys are **not approved auth** and were not introduced.
- **Gamified metrics** (streaks, badges-for-activity, vanity scores): rejected as dashboard content; dashboards show next steps and exception queues only.
- **Cream/terracotta and acid-on-black generic looks:** rejected against the pinned Twodots blue system (`DESIGN_SYSTEM.md` §2.5). Reference-site aesthetics never override pinned tokens.
- **Vendor ROI/pricing claims** (LogicServe guide figures): treated as marketing assertions, not evidence; no Twodots number, price, or business case rests on them.
- **Dribbble shot galleries as specifications:** the fetch failed and, regardless, imagery is not a UX contract. Nothing was taken from dribbble.com/tags/saas-ui-ux.

## Provenance note

Dated entries above (2026-01-11 … 2026-08-24) are the publisher dates supplied with the commissioning brief for this reference pass; this repository was compiled 2026-12-30. Where a fetch was thin (saasui.design homepage) or failed (dribbble.com), this file says so and claims no further contents.
