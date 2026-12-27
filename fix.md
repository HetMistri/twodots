# Twodots — Phase Remediation Plan (fix.md)

## Purpose

This plan documents how to mark Phases 0 through 7 as 100% complete per `docs/IMPLEMENTATION_PLAN.md` §16 "Definition of done".

**Definition of "100% complete" (IMPLEMENTATION_PLAN.md §16, lines 632-648):**
- A task is complete only when: intended behavior is implemented at the correct layer; authorization/ownership enforced server-side; validation and failure behavior cover documented edge cases; relevant tests have been executed and results recorded; security-sensitive behavior has negative tests; audit records exist where required; no protected data or secrets leak; migrations are reviewed and safe; affected documentation is updated; unresolved decisions/deviations recorded with an owner and safe interim behavior; task reviewed by the appropriate owner/agent.
- A phase is complete only when all phase exit criteria pass and evidence is recorded in `ENGINEERING_CONTEXT.md` or the relevant phase report. A green build alone is not phase completion.

**How to use this plan:** For each phase, complete the checkbox tasks, resolve blockers, answer open questions (owner decisions), then verify against the exit criteria. Work through phases in the Execution Order section to minimize conflicts. This is a plan document only — no application code is modified here. All `server/` paths are relative to the repository root `/home/hetm/Projects/Internship/twodots`.

**Classification key used throughout:**
- `[CODE]` = application code change (routine engineering unless marked approval)
- `[MIGRATION]` = Django migration required alongside code change
- `[TEST]` = test execution / new test
- `[CONFIG]` = configuration or environment change
- `[DOC]` = documentation change
- `[DECISION]` = owner/product decision required (approval gate)
- `[APPROVAL]` = explicit user/product approval required before implementation

---

## Phase 0 — Foundation

Status per source review: Implemented — verification pending.

### Tasks to Complete

- [ ] P0-T1 | Implement real logic for `cleanup_expired_uploads` Celery task: delete expired `UploadIntent` rows and orphaned S3 objects (currently a no-op placeholder). | `server/apps/core/tasks.py:9-12` | [CODE]
- [ ] P0-T2 | Confirm Celery beat schedule references the implemented task (schedule entries already present). | `server/server/celery.py:15-28` | [CONFIG]/[TEST]
- [ ] P0-T3 | Execute `pytest`, `ruff`, and `django-admin check`; record results. | `server/tests/`, repo root | [TEST]
- [ ] P0-T4 | Confirm `.env.example` exists; settings base/dev/prod/test exist with fail-fast. | `.env.example`, `server/settings/prod.py:5-20` | [CONFIG]/[TEST]
- [ ] P0-T5 | Answer OQ-014: default upload size limits (max bytes, allowed formats). | — | [DECISION]
- [ ] P0-T6 | Answer OQ-006: non-functional targets (performance, availability, retention). | — | [DECISION]

### Blockers & Fixes Needed

- `cleanup_expired_uploads` is a no-op placeholder (`server/apps/core/tasks.py:9-12`) → implement real expiration + orphaned-S3 cleanup logic → `server/apps/core/tasks.py` [CODE — routine engineering]
- Celery beat schedule points at the no-op (`server/server/celery.py:15-19`) → re-point/confirm after P0-T1 → `server/server/celery.py` [CONFIG]
- Tests not executed → run `pytest`, `ruff`, `django-admin check` and record output → `server/tests/` [TEST]

### Open Questions Requiring Answers

| OQ-ID | Question | Owner decision needed | Impact if unresolved |
|---|---|---|---|
| OQ-014 | Default upload size limits (max bytes) and allowed CV formats | Product / platform | Cleanup task cannot finalize size/retention thresholds; validators use hardcoded defaults |
| OQ-006 | Non-functional targets (latency, availability, retention windows) | Product / ops | Retention policy for `cleanup_expired_uploads` undefined |

### Exit Criteria for 100% Complete

- [ ] `cleanup_expired_uploads` implemented with real row + S3-object cleanup; beat schedule wired
- [ ] `.env.example`, base/dev/prod/test settings, prod fail-fast verified
- [ ] `pytest`, `ruff`, `django-admin check` executed; results recorded
- [ ] OQ-014 and OQ-006 answered and recorded (or safe interim defaults documented with owner)
- [ ] No protected data/secrets in logs; migrations reviewed if any schema change
- [ ] Phase exit criteria evidence recorded per §16

---

## Phase 1 — Authentication & Permissions

Status per source review: Implemented — verification pending.

### Tasks to Complete

- [ ] P1-T1 | Execute `test_phase1.py` (~2023 lines) and record results. | `server/tests/test_phase1.py` | [TEST]
- [ ] P1-T2 | Verify backend: registration, OTP, login/logout/CSRF, password reset, GET /auth/me, permission catalogue, permission-group CRUD, Subadmin assignment, object ownership, audit registration, error contract. | `server/apps/accounts/` | [TEST]/[CODE] (verification only)
- [ ] P1-T3 | Confirm permission-group-based Subadmin access (actor-subset rules, anti-escalation) enforced server-side, not frontend-only. | `server/apps/accounts/` | [TEST] (security-sensitive; needs negative tests)

### Blockers & Fixes Needed

- Tests exist but not executed → run `test_phase1.py` and record pass/fail → `server/tests/test_phase1.py` [TEST]

### Open Questions Requiring Answers

| OQ-ID | Question | Owner decision needed | Impact if unresolved |
|---|---|---|---|
| OQ-029 | ToS / Privacy Policy content and acceptance flow | Product / legal | Registration terms acceptance may be incomplete |
| OQ-030 | In-app notifications (scope, channels) | Product | Auth-related notifications undefined |
| OQ-031 | Session expiry / draft scope | Product / security | Session/token lifetime and draft visibility undefined |
| OQ-022 | Vercel preview API behavior | Product / infra | Preview deployment contract unclear |
| OQ-023 | Vercel rewrite sessions / CSRF | Product / security | CSRF/session handling behind proxy unclear |

### Exit Criteria for 100% Complete

- [ ] `test_phase1.py` executed; results recorded; failures fixed or recorded as known issues
- [ ] AuthZ enforced in backend views/services; no reliance on frontend route guards
- [ ] Permission-group Subadmin access tested (cross-group isolation, anti-escalation)
- [ ] Audit registration verified on auth mutations
- [ ] OQ-029/030/031/022/023 answered or deferred with owner + safe interim behavior
- [ ] Documentation updated for any auth behavior change

---

## Phase 2 — Catalog, Pricing, Platform Settings

Status per source review: Implemented — verification pending.

### Tasks to Complete

- [ ] P2-T1 | Consume `allowed_cv_types` platform setting in CV validators instead of hardcoded set (`ALLOWED_CV_EXTENSIONS = {".pdf", ".docx"}`). Current code already falls back to `PlatformSetting` with hardcoded default; ensure the stored setting is actually consumed end-to-end and document that adding a CV type requires a `CV_EXTENSION_MIME_TYPES` mapping. | `server/apps/core/validators.py:6`, `:15-18`, `:36-56` | [CODE] — routine engineering
- [ ] P2-T2 | Confirm price-resolution service (subcategory precedence over category fallback) and interim preview-scope resolve; employee-scoped endpoint `GET /pricing/resolve/{employee_id}/` deferred to Phase 3 (OQ-032). | `server/apps/pricing/` | [TEST]/[DOC]
- [ ] P2-T3 | Execute Phase 2 tests (`test_phase2_catalog.py`, `test_phase2_pricing.py`, `test_phase2_settings.py`, `test_phase2_regressions.py`). | `server/tests/test_phase2_*.py` | [TEST]
- [ ] P2-T4 | Confirm 2.7 Admin UI explicitly deferred to Phase 9 (not a backend gap); document deferral. | `docs/` | [DOC]

### Blockers & Fixes Needed

- `allowed_cv_types` platform setting stored but not consumed end-to-end; validators hardcode `{".pdf", ".docx"}` at `server/apps/core/validators.py:6` → wire setting consumption through `_resolve_allowed_cv_extensions` and require MIME mapping for new types → `server/apps/core/validators.py` [CODE — routine]
- Employee-scoped price resolution deferred → track as Phase 3 dependency (OQ-032) → no Phase 2 code change [DECISION]

### Open Questions Requiring Answers

| OQ-ID | Question | Owner decision needed | Impact if unresolved |
|---|---|---|---|
| OQ-032 | Employee-scoped price resolution (`GET /pricing/resolve/{employee_id}/`) timing and contract | Product / backend | Blocks Phase 3 employee-scoped pricing and Phase 4 cart snapshot completeness |

### Exit Criteria for 100% Complete

- [ ] `allowed_cv_types` setting consumed by validators; MIME mapping requirement documented
- [ ] Price-resolution service verified (subcategory-first, category fallback, effective-dated)
- [ ] Phase 2 tests executed; results recorded
- [ ] Phase 9 admin-UI deferral documented
- [ ] OQ-032 answered or deferred with owner

---

## Phase 3 — Employee Profile, CV Lifecycle, Extraction

Status per source review: Implemented — verification pending.

### Tasks to Complete

- [ ] P3-T1 | Implement abandoned-upload cleanup (real logic, shared with Phase 0 P0-T1): delete expired `UploadIntent` rows and orphaned S3 objects. | `server/apps/core/tasks.py:9-12` | [CODE]
- [ ] P3-T2 | Load ML extraction + sentence-transformers matcher model at runtime (model exists but not loaded at runtime). Confirm model/version per approved self-hosted decision. | `server/apps/core/` (ML loader) | [CODE] — [APPROVAL] if model/version or self-hosting changes (see OQ-025)
- [ ] P3-T3 | Verify employee review/correction/confirmation; profile completion calculation; category restricted to active values; Experience/Education CRUD; job-status/visibility. | `server/apps/employees/` | [TEST]
- [ ] P3-T4 | Execute Phase 3 tests (`test_phase3_profile.py`, `test_phase3_cv.py`, `test_phase3_extraction.py`). | `server/tests/test_phase3_*.py` | [TEST]

### Blockers & Fixes Needed

- Abandoned-upload cleanup is a no-op (shared with Phase 0) → implement real logic → `server/apps/core/tasks.py:9-12` [CODE — routine]
- ML model not loaded at runtime → implement model loading per approved self-hosted decision → ML loader module [CODE — may require approval for model selection OQ-025]

### Open Questions Requiring Answers

| OQ-ID | Question | Owner decision needed | Impact if unresolved |
|---|---|---|---|
| OQ-011 | CV extraction fields (which fields extracted) | Product / ML | Extraction contract incomplete |
| OQ-028 | ML confidence thresholds, fallback, override/audit behavior | Product / ML | Model output could be treated as authoritative without review |
| OQ-013 | Resume-data retention duration | Product / legal | Cleanup/retention behavior undefined |
| OQ-032 | Employee-scoped pricing dependency (see Phase 2) | Product / backend | Affects CV/price scoping |

### Exit Criteria for 100% Complete

- [ ] `cleanup_expired_uploads` implemented (shared with Phase 0)
- [ ] ML model loaded at runtime per approved decision; output treated as suggestion only, employee confirmation required
- [ ] Employee review/correction/confirmation verified; completion calculation verified
- [ ] Phase 3 tests executed; results recorded
- [ ] OQ-011, OQ-028, OQ-013, OQ-032 answered or deferred with owner
- [ ] No full CV contents logged; temp extraction artifacts cleaned up

---

## Phase 4 — Discovery, Previews, Cart

Status per source review: Implemented — verification pending.

### Tasks to Complete

- [ ] P4-T1 | Add visibility / `job_status` eligibility predicates to `CandidateListView.get_queryset` so private/hidden/ineligible profiles do not leak into discovery. Currently filters only `user__is_active` + category/subcategory non-null. | `server/apps/discovery/views.py:56-102` | [CODE] — routine (OQ-003 may require product confirmation of platform invariant)
- [ ] P4-T2 | Add `price_version` field to `CartItem` so the price version is identifiable after config changes (currently only `profile_price` FK, no version). Requires migration. | `server/apps/discovery/models.py:24-51` | [CODE] + [MIGRATION]
- [ ] P4-T3 | Add query/index performance tests (Task 4.8). | `server/tests/test_phase4_discovery.py` | [TEST]
- [ ] P4-T4 | Add direct-ID negative tests: hidden/private/ineligible profile returns 404 when guessed by ID (Task 4.9 incomplete). | `server/tests/test_phase4_discovery.py` | [TEST] (security-sensitive IDOR negative test)
- [ ] P4-T5 | Execute Phase 4 discovery/cart tests. | `server/tests/test_phase4_discovery.py` | [TEST]

### Blockers & Fixes Needed

- `CandidateListView` lacks visibility/job_status filter → private/hidden profiles leak into discovery → add filters → `server/apps/discovery/views.py:56-102` [CODE — routine; confirm OQ-003 invariant]
- `CartItem` has no `price_version` → version unidentifiable after config changes → add field + migration → `server/apps/discovery/models.py:24-51` [CODE + MIGRATION — routine]
- Task 4.8 performance tests missing → add → `server/tests/test_phase4_discovery.py` [TEST]
- Task 4.9 direct-ID negative tests incomplete → add → `server/tests/test_phase4_discovery.py` [TEST]

### Open Questions Requiring Answers

| OQ-ID | Question | Owner decision needed | Impact if unresolved |
|---|---|---|---|
| OQ-004 | Exact preview field set | Product | Preview serializer whitelist scope |
| OQ-016 | Candidate name in preview (interim = anonymous labels) | Product / privacy | PII exposure in preview |
| OQ-003 | Visibility toggles vs platform invariant | Product | Whether private/hidden profiles may ever appear in discovery |
| OQ-032 | Employee-scoped pricing (see Phase 2) | Product / backend | Cart price-resolution completeness |

### Exit Criteria for 100% Complete

- [ ] `CandidateListView` filters visibility/job_status; no private/hidden/ineligible leakage
- [ ] `CartItem.price_version` added + migration; snapshots identifiable
- [ ] Performance tests (4.8) and direct-ID negative tests (4.9) added and executed
- [ ] Preview serializer whitelist verified; no PII leak (OQ-016 resolved/interim documented)
- [ ] Phase 4 tests executed; results recorded
- [ ] OQ-004/016/003/032 answered or deferred with owner

---

## Phase 5 — Checkout & Razorpay

Status per source review: Implemented — verification pending. **Includes a known environmental risk (see Risks).**

### Tasks to Complete

- [ ] P5-T1 | Implement price-change confirmation flow per BR-CAT-008: checkout currently rejects with 409 `price_changed`; requires explicit employer confirmation flow bound to revised cart. | `server/apps/payments/` + `server/apps/discovery/` (cart/checkout views) | [CODE] — routine per approved BR-CAT-008; [APPROVAL] if flow scope changes
- [ ] P5-T2 | Move price revalidation inside `transaction.atomic()` to close the TOCTOU window (currently runs before the atomic block). | `server/apps/employees/views.py:806-825` (cart checkout revalidation) | [CODE] — routine
- [ ] P5-T3 | Fix stale comment about `Order.Status.CREATED` in concurrency test (code fixed; comment may be stale). | `server/tests/test_phase4_checkout_concurrency.py` | [TEST]/[DOC]
- [ ] P5-T4 | Execute Phase 5 checkout/payment tests, including concurrency test. | `server/tests/test_phase4_payments.py`, `test_phase4_checkout_concurrency.py`, `test_phase4_razorpay_fixes.py`, `test_phase4_webhook_out_of_order.py` | [TEST] — **see SQLite concurrency risk**
- [ ] P5-T5 | Sync docs for OQ-026 (capture mode — resolved) and OBR-023 (Razorpay fees/GST — resolved). | `docs/` | [DOC]

### Blockers & Fixes Needed

- BR-CAT-008 confirmation flow missing → checkout rejects 409 `price_changed` with no employer confirmation path → implement confirmation flow bound to revised cart → payments/cart views [CODE — per approved business rule]
- Price revalidation outside `transaction.atomic()` → TOCTOU window → move revalidation inside atomic block → `server/apps/employees/views.py:806-825` [CODE — routine]
- Stale concurrency-test comment → update comment to match `Order.Status.CREATED` fix → `server/tests/test_phase4_checkout_concurrency.py` [TEST/DOC — routine]

### Open Questions Requiring Answers

| OQ-ID | Question | Owner decision needed | Impact if unresolved |
|---|---|---|---|
| OQ-026 | Capture mode (resolved; docs need sync) | Product / payments | Docs out of sync with code |
| OBR-023 | Razorpay fee/GST treatment (resolved; docs need sync) | Product / finance | Docs out of sync with code |

### Exit Criteria for 100% Complete

- [ ] Price-change confirmation flow per BR-CAT-008 implemented; employer confirmation bound to revised cart
- [ ] Price revalidation inside `transaction.atomic()`; TOCTOU closed
- [ ] Idempotent fulfillment, failure/cancellation/late-success, webhook replay/out-of-order verified
- [ ] Concurrency test executed (note SQLite environmental risk); stale comment fixed
- [ ] Razorpay integer paise/INR, server-side signature verification, webhook signature vs raw body verified
- [ ] OQ-026 and OBR-023 documented as resolved
- [ ] Phase 5 tests executed; results recorded

---

## Phase 6 — Purchase Entitlements & Protected Access

Status per source review: Implemented — verification pending.

### Tasks to Complete

- [ ] P6-T1 | Build employer-facing full-profile view behind entitlement (Task 6.3 missing entirely). `EmployeeProfileView` requires `IsEmployee` (own profile only); employers can only retrieve previews. No employer-facing full-profile route exists. | `server/apps/employees/views.py:154` (`EmployeeProfileView`, `permission_classes = [IsEmployee]`) | [CODE] — routine; security-sensitive (entitlement enforcement required)
- [ ] P6-T2 | Execute Phase 6 entitlement/protected-access tests. | `server/tests/test_phase4_entitlement_expiry.py`, `test_phase4_cv_download_versions.py` | [TEST]

### Blockers & Fixes Needed

- No employer-facing full-profile view behind entitlement → employers limited to previews → add view/route scoped to `PurchaseEntitlement(employer, employee)` → `server/apps/employees/views.py` + urls [CODE — routine, enforce entitlement server-side]

### Open Questions Requiring Answers

| OQ-ID | Question | Owner decision needed | Impact if unresolved |
|---|---|---|---|
| OQ-013 | Retention duration (entitlement/CV download history) | Product / legal | Retention/archival behavior undefined |

### Exit Criteria for 100% Complete

- [ ] Employer full-profile view exists and requires valid `PurchaseEntitlement(employer, employee)`
- [ ] Protected fields excluded from non-entitled serializers/search; CV download authorized with presigned URL + exact-version `CVDownload` record
- [ ] Entitlement uniqueness (`UniqueConstraint(employer, employee)`) verified
- [ ] Phase 6 tests executed; results recorded
- [ ] OQ-013 answered or deferred with owner

---

## Phase 7 — Administration, Audit, Tickets, Refunds

Status per source review: Implemented — verification pending. `OBR-024` refund evidence/approval rules is an open product decision.

### Tasks to Complete

- [ ] P7-T1 | Add admin dashboard summary view + route (Task 7.5 missing). Only `EmployeeDashboardView` (own dashboard) exists; no admin dashboard summary route in `api_urls.py`. | `server/apps/` admin views + `api_urls.py` | [CODE] — routine
- [ ] P7-T2 | Complete refund workflow: add refund views/APIs/service (Task 7.7 incomplete). `RefundRecord` model exists but no refund views/APIs/service. | `server/apps/payments/` | [CODE] — routine; [DECISION] for OBR-024 evidence/approval rules
- [ ] P7-T3 | Fix `RefundRecord.payment` FK: currently points to `employees.Order`; should be `payments.Payment`. | `server/apps/payments/models.py:103-107` | [CODE] + [MIGRATION]
- [ ] P7-T4 | Add `ticket` FK to `RefundRecord` (model comment acknowledges `Ticket` model exists but field omitted; tickets app exists at `server/apps/tickets/`). | `server/apps/payments/models.py:103-125` | [CODE] + [MIGRATION]
- [ ] P7-T5 | Review `RefundRecord.order` FK semantics (`employees.Order`, nullable, SET_NULL) for correctness. | `server/apps/payments/models.py:108-114` | [CODE] + [MIGRATION]
- [ ] P7-T6 | Execute Phase 7 admin/audit/ticket/refund tests. | `server/tests/` (phase 7 + ticket tests) | [TEST]

### Blockers & Fixes Needed

- Admin dashboard summary view missing → add summary route/view → admin views + `api_urls.py` [CODE — routine]
- Refund workflow incomplete (no views/APIs/service) → implement refund service + APIs → `server/apps/payments/` [CODE — routine; OBR-024 rules needed first]
- `RefundRecord.payment` FK wrong target (`employees.Order` → `payments.Payment`) → correct FK + migration → `server/apps/payments/models.py:103` [CODE + MIGRATION — routine]
- `RefundRecord.ticket` FK omitted → add nullable ticket FK (tickets app exists) + migration → `server/apps/payments/models.py` [CODE + MIGRATION — routine]

### Open Questions Requiring Answers

| OQ-ID | Question | Owner decision needed | Impact if unresolved |
|---|---|---|---|
| OBR-024 | Refund evidence / approval rules | Product / finance | Refund service cannot finalize evidence/approval logic |
| OQ-013 | Retention duration (audit/ticket/refund records) | Product / legal | Retention/archival undefined |

### Exit Criteria for 100% Complete

- [ ] Admin dashboard summary view + route added
- [ ] Refund views/APIs/service implemented; `RefundRecord.payment` → `payments.Payment`; `ticket` FK added; migrations applied
- [ ] Audit-log query API + pagination + filters verified; permission-group anti-escalation verified
- [ ] Ticket models/views/services + internal notes verified
- [ ] Export/deletion workflows verified
- [ ] Phase 7 tests executed; results recorded
- [ ] OBR-024 and OQ-013 answered or deferred with owner

---

## Cross-Phase End-to-End Dependencies

Dependency flow (Phase N → Phase M):

1. Phase 0 → Phase 3: `cleanup_expired_uploads` shared task (expired `UploadIntent` + orphaned S3).
2. Phase 2 → Phase 3: `allowed_cv_types` setting consumed by validators (used by CV upload); employee-scoped pricing (OQ-032) deferred from Phase 2 to Phase 3.
3. Phase 3 → Phase 4: Confirmed category fields + preview whitelist drive discovery previews.
4. Phase 4 → Phase 5: `CartItem.price_version` snapshot enables checkout price revalidation per BR-CAT-008.
5. Phase 5 → Phase 6: Verified payment triggers `PurchaseEntitlement` creation (employer, employee).
6. Phase 6 → Phase 7: Entitlement-gated protected access and CV download feed audit; refund references `Payment`.

Critical path order (minimum sequential backbone):

```
Phase 0 (foundation + cleanup task)
  → Phase 2 (catalog/pricing + allowed_cv_types consumption)
    → Phase 3 (employee/CV lifecycle; shares cleanup task with Phase 0)
      → Phase 4 (discovery visibility filter + CartItem.price_version)
        → Phase 5 (checkout confirmation flow + TOCTOU fix)
          → Phase 6 (employer full-profile entitlement view)
            → Phase 7 (admin dashboard + refund workflow + RefundRecord FK fixes)
```

Phase 1 (auth/permissions) is largely independent and can be executed in parallel with Phase 0/2 early, since Phase 4–7 authorization builds on it.

---

## Execution Order

Recommended sequence to complete all phases with minimal conflict:

1. **Phase 0** — Foundation: implement `cleanup_expired_uploads`, run `pytest`/`ruff`/`django-admin check`, confirm settings. Answer OQ-014/OQ-006.
2. **Phase 1** — Auth & Permissions (parallel with Phase 0): execute `test_phase1.py`, verify server-side authorization. Answer OQ-029/030/031/022/023.
3. **Phase 2** — Catalog/Pricing: consume `allowed_cv_types` in validators; verify price resolution. Answer OQ-032.
4. **Phase 3** — Employee/CV: implement cleanup (shared w/ Phase 0), load ML model at runtime, verify review/confirmation/completion. Answer OQ-011/OQ-028/OQ-013/OQ-032.
5. **Phase 4** — Discovery/Cart: add visibility/job_status filter to `CandidateListView`; add `CartItem.price_version` + migration; add performance + direct-ID negative tests. Answer OQ-004/OQ-016/OQ-003/OQ-032.
6. **Phase 5** — Checkout: implement BR-CAT-008 confirmation flow; move price revalidation inside `transaction.atomic()`; fix concurrency-test comment; execute tests. Answer OQ-026/OBR-023 (docs sync).
7. **Phase 6** — Entitlements: add employer full-profile view behind entitlement; execute tests.
8. **Phase 7** — Admin/Refunds: add admin dashboard summary + route; implement refund workflow/service; fix `RefundRecord` FKs (`payment` → `payments.Payment`, add `ticket` FK, review `order` FK) + migrations; execute tests. Answer OBR-024/OQ-013.

File-ownership note: each phase's write set is disjoint except `server/apps/core/tasks.py` (shared Phase 0/3 cleanup task) and `server/apps/payments/models.py` (Phase 7 RefundRecord fixes). Serialize writes to those files; all other phases can proceed in parallel where dependencies allow.

---

## Risks

### High
- **Phase 4 — IDOR / privacy regression:** `CandidateListView` lacks visibility/`job_status` filters (`server/apps/discovery/views.py:56-102`), so private/hidden profiles leak into discovery. Fix before Phase 4 completion; add direct-ID negative 404 tests.
- **Phase 5/6 — Concurrency & fulfillment correctness:** TOCTOU price revalidation outside `transaction.atomic()` (`server/apps/employees/views.py:806-825`); idempotent entitlement creation after verified payment. Must close before Phase 6.

### Medium
- **Phase 5/6 — SQLite concurrency test environmental issue:** Concurrency tests (`test_phase4_checkout_concurrency.py`) may be flaky or unsupported on SQLite (row-level locking/`select_for_update` semantics differ from PostgreSQL). Do not treat SQLite concurrency test results as conclusive; verify on PostgreSQL or mark as environmental limitation. Known risk — record explicitly.
- **Phase 3 — ML model not loaded at runtime:** Extraction/matcher exist but model not loaded; output must remain suggestion-only pending OQ-028 confidence/fallback rules.
- **Phase 7 — RefundRecord FK fixes require migrations:** Changing `payment` FK target (`employees.Order` → `payments.Payment`) and adding `ticket` FK requires schema migrations and possible data backfill; review rollback safety per §12.

### Low
- **Phase 2 — `allowed_cv_types` not fully consumed:** Validators fall back to hardcoded defaults, so validation still works; end-to-end setting consumption should be completed.
- **Phase 0 — Tests not executed:** Pure verification gap; no code risk.
- **Phase 5 — Stale concurrency-test comment:** Documentation-only; no behavior risk.

### Items requiring explicit user/product approval vs. routine engineering

**Routine engineering (no approval needed — preserve approved behavior/architecture):**
- P0-T1 cleanup task implementation; P0-T3/P0-T4 test/config verification
- P2-T1 consume `allowed_cv_types`; P2-T3 test execution
- P3-T1 cleanup (shared); P3-T3/P3-T4 verification
- P4-T1 visibility filter (routine, pending OQ-003 confirmation); P4-T2 `price_version` + migration; P4-T3/T4 tests
- P5-T2 TOCTOU fix; P5-T3 comment fix
- P6-T1 employer full-profile view (entitlement-enforced)
- P7-T1 admin dashboard; P7-T3/T4/T5 RefundRecord FK fixes + migrations; P7-T6 tests

**Owner decisions required ([DECISION] — record answer + safe interim behavior):**
- OQ-014 (upload size limits), OQ-006 (non-functional targets), OQ-029 (ToS/Privacy), OQ-030 (notifications), OQ-031 (session expiry), OQ-022/023 (Vercel), OQ-032 (employee-scoped pricing), OQ-011 (extraction fields), OQ-028 (ML confidence/fallback), OQ-013 (retention), OQ-004 (preview fields), OQ-016 (candidate name), OQ-003 (visibility invariant), OBR-024 (refund evidence/approval)

**Explicit approval ([APPROVAL]) needed only if scope changes:**
- ML model/version or self-hosting change (OQ-025 tracked separately)
- Any change to BR-CAT-008 confirmation-flow scope, pricing/cart/checkout rules, entitlement lifetime, or candidate privacy
- Any destructive migration or production deployment

---

## Items Requiring Clarification Before Execution

1. **OQ-032 (employee-scoped pricing):** Blocks Phase 2 employee-scoped endpoint and Phase 4 cart completeness; confirm whether to implement now or keep deferred to Phase 3.
2. **OQ-003 (visibility toggles vs platform invariant):** Determines whether private/hidden profiles may ever appear in discovery; affects P4-T1 filter strictness.
3. **OBR-024 (refund evidence/approval rules):** Required before P7-T2 refund service logic is finalized.
4. **SQLite concurrency test limitation:** Confirm whether Phase 5 concurrency tests must pass on PostgreSQL rather than SQLite; record environmental limitation if SQLite is the only available test DB.
5. **`docs/ENGINEERING_CONTEXT.md`:** Phase completion evidence must be recorded here or in the relevant phase report per §16; confirm location/format.

