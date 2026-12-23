# Twodots — Changes Log

## Summary

This document records all changes made to the Twodots project across all completed and in-progress phases. Twodots is a recruitment and talent discovery SaaS platform: employees (candidates) create profiles and upload CVs; employers discover candidates and purchase access via Razorpay; backend-enforced entitlements gate protected contact information and CV downloads.

Engineering priorities (per AGENTS.md): security & candidate privacy first, correct business logic & data integrity, maintainability, predictable behavior, production readiness, simplicity.

Content is factual. Unverified items are marked "pending verification" rather than claimed. No existing project files were modified to produce this document; only `changes.md` (this file) was created at the repo root.

## Phase Summary

| Phase | Scope | Status |
|---|---|---|
| Phase 1 | Authentication, registration, permissions, audit logging, CSRF/session fixes, frontend wireframe port | Complete |
| OTP Email Verification | EmailOTP model, inactive registration, OTP verify, OTP-before-password-reset | Complete (backend verified) |
| Admin User Management | Subadmin invitations, user listing/detail, ban/reactivate, dev-delete, CSV export, deletion requests | Complete (backend) |
| OTP Frontend | VerifyEmail.tsx, ResetPassword.tsx OTP conversion, ForgotPassword.tsx navigate, register→verify wiring, App.tsx route | In Progress |
| Phase 2 | Categories, pricing, discovery | Not started |

## Feature Table

| Feature | Component | Status | Verification |
|---|---|---|---|
| Authentication (register/login/logout/password-change/me) | server/apps/accounts | Phase 1 — Complete | 63+3 tests pass (Phase 1) |
| Direct employer registration (no payment/admin approval) | server/apps/accounts | Phase 1 — Complete | 63+3 tests pass (Phase 1) |
| Permission catalogue (19 codenames) + group CRUD + subadmin assignment | server/apps/core/permissions.py | Phase 1 — Complete | 63+3 tests pass (Phase 1) |
| Audit logging (append-only AuditLog) | server/apps/accounts | Phase 1 — Complete | 63+3 tests pass (Phase 1) |
| CSRF/session fixes (D-1 browser logout, 7-day sliding session) | server + client | Phase 1 — Complete | 63+3 tests pass (Phase 1) |
| Frontend wireframe port (Login, Register, EmployeeRegister, EmployerRegister, ForgotPassword, ResetPassword, AuthSplit) | client/src/pages | Phase 1 — Complete | 63+3 tests pass (Phase 1) |
| EmailOTP model; registration creates is_active=False; /auth/otp/verify activates | server/apps/accounts | OTP Email Verification — Complete | 74 tests pass, ruff clean, makemigrations clean |
| OTP before password reset (replaces token-link flow) | server/apps/accounts | OTP Email Verification — Complete | 74 tests pass |
| OTP security: 6-digit, SHA-256 hashed, 10-min expiry, single-use, max 5 attempts | server/apps/accounts | OTP Email Verification — Complete | Security audit APPROVED, zero findings after fixes |
| Subadmin email invitations + verify | server/apps/accounts | Admin User Management — Complete (backend) | 95 tests pass, ruff clean, makemigrations clean |
| User listing/detail with role filter/search | server/apps/accounts | Admin User Management — Complete (backend) | 95 tests pass |
| Ban/reactivate (audited, manage_users) | server/apps/accounts | Admin User Management — Complete (backend) | 95 tests pass |
| Dev-mode-only hard delete (settings.DEBUG gate) | server/apps/accounts | Admin User Management — Complete (backend) | 95 tests pass |
| CSV export (export_user_data) | server/apps/accounts | Admin User Management — Complete (backend) | 95 tests pass |
| Deletion request (status=pending) | server/apps/accounts | Admin User Management — Complete (backend) | 95 tests pass |
| VerifyEmail.tsx OTP flow | client/src/pages | OTP Frontend — In Progress | Pending verification |
| ResetPassword.tsx OTP conversion | client/src/pages | OTP Frontend — In Progress | Pending verification |
| ForgotPassword.tsx navigate | client/src/pages | OTP Frontend — In Progress | Pending verification |
| Register→verify wiring | client/src/pages + client/src/App.tsx | OTP Frontend — In Progress | Pending verification |
| App.tsx route | client/src/App.tsx | OTP Frontend — In Progress | Pending verification |

## Verification Results

| Area | Command / Scope | Result |
|---|---|---|
| Phase 1 tests | server/tests/test_phase1.py | PASS — 63+3 tests pass |
| Phase 1 lint | ruff | clean |
| Phase 1 migrations | makemigrations | clean |
| OTP Email Verification tests | OTP-related tests | PASS — 74 tests pass |
| OTP Email Verification lint | ruff | clean |
| OTP Email Verification migrations | makemigrations | clean |
| OTP Email Verification security audit | Security reviewer | APPROVED — zero findings after MAJOR+MINOR fixes |
| Admin User Management tests | backend user management tests | PASS — 95 tests pass |
| Admin User Management lint | ruff | clean |
| Admin User Management migrations | makemigrations | clean |
| Admin User Management security audit | Security reviewer | Pending |
| OTP Frontend build | client build | Pending verification |

Notes:
- Test counts and pass/fail status are as reported in the task contract inputs; they were not independently re-executed by this agent.
- Security audit statuses are as reported in the task contract inputs.

## Security Audit Status

| Area | Status | Findings | Notes |
|---|---|---|---|
| OTP Email Verification | APPROVED | Zero findings | After MAJOR+MINOR fixes |
| Admin User Management | Pending | Not yet reviewed | Security reviewer audit outstanding |
| Phase 1 auth/permissions/audit | Reported as part of Phase 1 | Not separately itemized | 63+3 tests pass |

Security-relevant details recorded factually:
- Registration creates `is_active=False` until OTP verified via `/auth/otp/verify`.
- OTP: 6-digit, SHA-256 hashed, 10-minute expiry, single-use, max 5 attempts.
- Password reset uses OTP flow (replaces token-link flow).
- Dev-mode-only hard delete gated by `settings.DEBUG`.
- Direct employer registration requires no payment and no admin approval.

## File Inventory

Only `changes.md` was created by this task. The inventory below lists files touched across all phases per the task contract inputs (for reference; no existing file was modified by this task).

### Server
- `server/apps/accounts/{models.py, services.py, serializers.py, views.py, urls.py}`
- `server/apps/core/permissions.py`
- `server/tests/test_phase1.py`
- `server/apps/accounts/migrations/` (migrations generated across phases)

### Client
- `client/src/pages/*` (Login, Register, EmployeeRegister, EmployerRegister, ForgotPassword, ResetPassword, AuthSplit, VerifyEmail.tsx, ResetPassword.tsx OTP conversion)
- `client/src/App.tsx`
- `client/src/api.ts`
- `client/src/auth.tsx`
- `client/src/layouts/*`
- `client/src/components/ui/*`
- `client/src/styles.css`

### Docs
- `docs/PHASE_1_PROGRESS.md`
- `changes.md` (this file)

## Pending Work

| Item | Phase | Status |
|---|---|---|
| Security reviewer audit for backend user management | Admin User Management | Pending |
| OTP frontend build verification | OTP Frontend | Pending verification |
| Frontend for admin user management | Admin User Management | Not started |
| Phase 2: categories, pricing, discovery | Phase 2 | Not started |

## Conformance

- Created at repo root: `/home/hetm/Projects/Internship/twodots/changes.md`
- Only file created: `changes.md`. No existing project files (`server/**`, `client/**`, `docs/**`) were modified.
- Content is factual; uncertain items marked "pending verification."
- Security audit status reported accurately per task contract inputs.
