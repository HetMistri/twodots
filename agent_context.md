# Agent Context — Twodots Remediation (fix.md)

## Workflow
- WORKFLOW_ID: fix-phase-remediation (all Phases 0-7 per docs/IMPLEMENTATION_PLAN.md §16)
- Source plan: fix.md (396 lines)
- Status: IMPLEMENTATION IN PROGRESS — all agents running in parallel, awaiting reports
- Created: 2026-12-28
- Updated: 2026-12-28

## Settled Decisions (accepted by user)
- OQ-003: visibility invariant = public AND job_status != not_looking; default PRIVATE stays; contact/CV protection purchase-gated
- OQ-014: CV 5 MB / ticket 5 MB, configurable 1-20 MB
- OQ-006: §6 interim non-functional defaults adopted
- OQ-032: employee-scoped pricing deferred to Phase 3; preview-scope resolve stands; allowed_cv_types consumption now in validators.py
- OQ-013: proposed 3-year financial/audit retention pending legal
- OBR-024: kept open; record/intent-only refund path
- OQ-028: kept open; no invented ML confidence threshold
- SQLite concurrency tests: environmental limitation only
- Vercel/OQ-022/OQ-023: deferred to frontend Phase 9

## Open Items Needing Owner Input (recorded, not blocking routine fixes)
- Visibility default (private vs public) — user accepted public+not_looking filter; default remains PRIVATE pending any future owner decision
- OBR-024 refund evidence/approval rules
- OQ-028 ML confidence thresholds
- OQ-013 retention legal confirmation
- OQ-029 ToS/Privacy legal content

## Active Tasks (spawned, awaiting completion reports)
| Session ID | Agent | Task | Files owned | fix.md ref |
| ses_d44a2d019ffeb6d6P09w0RKSsc | @backend | P0-T1/P3-T1 cleanup_expired_uploads real logic | server/apps/core/tasks.py | P0-T1/P3-T1 |
| ses_d44a2d018ffemJzIkUqusUzmEk | @backend | P4-T1 visibility/job_status filters + preview 404 | server/apps/discovery/views.py | P4-T1 |
| ses_d44a2d017ffekZBmi08xF6n59w | @database | P4-T2 CartItem.price_version + P7-T3/T4/T5 RefundRecord FKs + migrations | discovery/models.py, payments/models.py, migrations | P4-T2/P7-T3/4/5 |
| ses_d44a2d016ffeZvWqr4cPQlEcaL | @backend | P5-T2 TOCTOU fix + P6-T1 employer full-profile view | employees/views.py, employees/api_urls.py | P5-T2/P6-T1 |
| ses_d44a2a4c6ffeX1Z0lasencqrnD | @backend | P7-T1 admin dashboard + P7-T2 refund API | new admin app, payments/views.py, payments/api_urls.py | P7-T1/T2 |
| ses_d44a278a1ffeEgZWaG0oI9YsXc | @tester | P0-T3/P4-T3/P4-T4 run suite + perf + direct-ID negative tests | test files only | P0-T3/P4-T3/P4-T4 |
| ses_d449c89f7ffeZSiHBw4FdwY2O7 | @architect | Record decisions in docs/OPEN_QUESTIONS.md + ENGINEERING_CONTEXT.md | docs/ only | documentation |

## File Ownership (current)
- server/apps/core/tasks.py — @backend (cleanup agent)
- server/apps/discovery/views.py — @backend (discovery agent)
- server/apps/discovery/models.py — @database
- server/apps/payments/models.py — @database
- server/apps/employees/views.py — @backend (TOCTOU agent)
- server/apps/employees/api_urls.py — @backend (TOCTOU agent)
- new admin app files — @backend (admin agent)
- server/apps/payments/views.py — @backend (admin agent)
- server/apps/payments/api_urls.py — @backend (admin agent)
- server/tests/* — @tester

## Policy (fix stage — effective immediately)
- During the fix stage, agents ARE ALLOWED to update previous changes, including files owned by other previously-active writers, if it helps their current task.
- The strict "one active writer per file" rule is RELAXED during this fix stage.
- Agents must still coordinate conflicts through the orchestrator and report what they changed.
- No commits, pushes, or deploys without explicit approval.

## Repository Facts (already discovered)
- server/apps/core/models.py: UploadIntent (INITIATED/VALIDATED/FAILED/EXPIRED, expires_at, object_key, validated_key), PlatformSetting singleton pk=1
- server/apps/employees/models.py: EmployeeProfile Visibility (PUBLIC/PRIVATE default PRIVATE), JobStatus (LOOKING/OPEN_TO_BETTER/NOT_LOOKING)
- server/apps/payments/models.py: RefundRecord (payment FK -> employees.Order [to be changed to payments.Payment], order FK, razorpay_refund_id, status); Ticket model exists in server/apps/tickets/models.py
- server/server/celery.py: beat schedule references apps.core.tasks.cleanup_expired_uploads daily
- server/apps/core/validators.py: _resolve_allowed_cv_extensions already reads PlatformSetting pk=1
- docs/: PROJECT.md, BUSINESS_RULES.md, ARCHITECTURE.md, IMPLEMENTATION_PLAN.md, OPEN_QUESTIONS.md, ENGINEERING_CONTEXT.md

## Next Steps After Agent Reports
1. Reconcile all completion reports
2. Run integration verification (pytest, ruff, django-admin check)
3. Record phase completion evidence in docs/ENGINEERING_CONTEXT.md
4. Produce final report per IMPLEMENTATION_PLAN.md §16

INSTRUCTIONS FOR FUTURE SESSIONS: Read this file first to restore context. Do not re-discover what is already recorded here. Update this file when task states change.
