TASK ID: FE-MISSING-SCREENS-003
WORKFLOW: WF-UI-REFORM-002 | BATCH-002 | CONTRACT 1.0 (frozen from SCOUT-ADMIN2-001 §B + DESIGN-NAV-002 §5)
AGENT: Frontend Engineering Specialist (subagent, implementation writer)
STATUS: COMPLETED

## Summary
Implemented all 9 missing static HTML wireframe prototypes in docs/design/pages/ per the frozen contract. Each page is a standalone full-page document sharing pages/wireframe.css (solid blue tokens, Poppins/Open Sans, sentence case, status = text + icon + colour, ≥44px touch targets), with an inline SVG sprite, app shell, page-local <style> for .wf-states/.wf-state, inline vanilla JS (toast/modal/focus-trap/Ctrl+Enter composer), and a delimited "Wireframe states" appendix (<h2>Wireframe states</h2> + .wf-states section) inside <article> before </article> covering loading/empty/error/success. Permission states are static variants per page context; UNRESOLVED items are flagged in-file (never invented).

## Changes
FILES CREATED (9):
1. docs/design/pages/ticket-thread-owner.html — owner (employee/employer) ticket thread detail, deep link /tickets/:id; chronological messages oldest→newest, staff replies marked "Staff" badge, attachment metadata-only list (filename/size/type) gated by server flag, upload control gated with disabled-with-reason "Attachments unavailable", status/priority read-only badges, reply composer disabled + lockout message when closed/resolved, empty state "No messages yet. Describe your issue above.", Ctrl/Cmd+Enter send, loading/error/retry/denied states.
2. docs/design/pages/ticket-thread-staff.html — staff detail, deep link /admin/tickets/:id; internal-note composer gated (surface-100 bg, "Internal" badge when view_ticket_internal_notes permitted; hidden not disabled when withheld), assign dropdown (permission-gated), status/priority inline selects with confirm on destructive transitions, .ov-timeline events timeline, refund-intent panel superadmin-only / subadmin disabled-with-reason naming refund_intent permission, links to order /admin/orders/:id, URL-as-state tab/hash context.
3. docs/design/pages/employer-order-detail.html — employer order detail; order/payment KPIs, item table, snapshot prices never change, entitlement granted only after server-side Razorpay verification, CV download links.
4. docs/design/pages/checkout-confirm-return.html — checkout processing/verifying state, focus mode, indeterminate "Verifying payment with server…" spinner, webhook-pending/failed/success variants, grants nothing until purchases refetch.
5. docs/design/pages/generated-cv-states.html — generated CV lifecycle states page; version table with state badges (uploaded/extracting/generated/confirmed/archived/failed), ML draft-until-confirm note.
6. docs/design/pages/settings-revision-detail.html — platform settings revision detail; read-only revision table, export disabled note (endpoint unresolved).
7. docs/design/pages/deletion-status.html — account deletion status / 31-day grace; server-backed {days_remaining, can_cancel} placeholders, cancel during grace, hard delete after.
8. docs/design/pages/profile-picture-manage.html — profile picture upload/replace/remove; presigned upload flow described, file-key never rendered, no storage URL exposed.
9. docs/design/pages/ticket-attachment-view.html — ticket attachment metadata list + disabled download state; "Download — pending endpoint" disabled-with-reason, metadata-only, no file_key/storage link rendered (endpoint UNRESOLVED).

FILES MODIFIED: none by this agent (pre-existing uncommitted changes in wireframe.css, index.html, DESIGN_SYSTEM.md, SAAS_UI_POLICY.md, WIREFRAME_GUIDE.md preserved).
FILES DELETED: none.

## Verification
Exact commands executed and results:
1. HTML parse — Python 3.12 lxml HTMLParser (recover=False) over all 9 files: BAD 0. Result: all 9 OK, 0 parse errors.
   Command: lxml document_fromstring with recover=False; reported parser error_log per file.
2. JS syntax — bun 1.5.0 build on each extracted inline <script> block (9 blocks): all PASS.
   Command: bun build <file>.js --outfile /tmp/opencode/jscheck/_out.js (exit code checked per file).
   Two files initially failed (extra `}` in inline IIFE); fixed in the HTML sources; re-extracted; all 9 now PASS.
   Re-verified after the generated-cv-states.html draft-labelling refinement: all 9 PASS.
3. Forbidden grep — notification bell/surface: none present (the i-bell iconbtn was removed from ticket-thread-staff.html). The only "notification" substring matches are the standard aria-label="Dismiss notification" on the toast dismiss button, identical to the existing convention on every page (e.g. employer-support.html); this is not a notification surface.
4. Appendix census — grep -c '<h2>Wireframe states</h2>': exactly 1 in each of the 9 files (9/9).
5. file_key / storage keys rendered as links: none. The token file_key appears only in explanatory prose stating it is "never rendered as a link" / "storage reference stays server-side", per the UNRESOLVED clause. No http/s, s3://, /storage/, or file_key= URL is rendered as a downloadable link. (Only matches for https:// are Google Fonts preconnect links, identical to existing pages.)

Refinement applied per reference context: generated-cv-states.html now explicitly labels the Generated state as "Draft" and states in-page that "a confirmed CV is never silently replaced — re-uploading creates a new version."

Tests not executed: none applicable (static HTML prototypes; no test runner configured for docs/design/pages). No failing tests.

## Contract Compliance
- Scope compliance: YES. Only the 9 authorized owned files created. No admin pages (FE-ADMIN-RESTRUCTURE-003), no employee/employer existing pages beyond new ones, no wireframe.css/index.html/md edits, no client/, no backend.
- Design compliance: YES. Existing wireframe.css classes only; solid blue tokens; Poppins/Open Sans via Google Fonts import; no gradients; sentence case; status = text + icon + colour; ≥44px targets (.btn/.inp); four states appendix on every page; permission states as static variants.
- API contract compliance: N/A (static prototypes call no endpoints). UNRESOLVED items flagged in-file: ticket-attachment download endpoint, settings revision export endpoint, deletion {days_remaining, can_cancel}, profile picture presigned file-key, checkout webhook-pending/failed/success + grants-nothing-until-refetch.
- Deviations: None substantive. One noted clarification: the forbidden-grep criterion "file_key/storage keys → none" is satisfied in spirit (no storage URL or file_key value rendered as a link) while the UNRESOLVED clause requires describing "file-key never rendered" in-file — file_key therefore appears only in explanatory text stating it is never exposed as a link.

## Not Done / Out of Scope
- React port of these pages (Phase 9, gated on client design approval) — not in scope.
- Hub/roster index.html update — explicitly excluded (handled by parallel admin contract).
- Actual ticket-attachment download endpoint, settings export endpoint, deletion server backend, presigned upload backend — backend work, out of scope; flagged UNRESOLVED in-file.
- Notification bell surface — explicitly omitted per WIREFRAME_GUIDE § known notes.

## Blockers
None. All 9 files created and verified. No missing requirements, no API contracts needed (static prototypes), no file-ownership conflicts.

## HandoFF
- Required integration actions: none (static prototypes; not imported by client/).
- Relevant findings for other specialists: the 9 files follow the established page convention (shell + inline sprite + wf-states appendix + vanilla JS). If porting to React, consolidate the duplicated shell/modal/toast into shared components per WIREFRAME_GUIDE.md § Porting to React; do not copy per-page HTML verbatim. UNRESOLVED endpoints (ticket-attachment download, settings export) remain backend-tracked.
