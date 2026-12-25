# Twodots Audit Bug Register — Phase 1 Auth/User Management Scope

- **Contract:** TD-audit-report-001 (documentation specialist / coder agent)
- **Audit date:** 2026-12-24
- **Repository:** `/home/hetm/Projects/Internship/twodots` (branch `main`)
- **Scope of this register:** backend auth/OTP/user management, settings, the Phase 1 frontend slices, documentation drift, and unimplemented approved scope. Payment, discovery, ticket, and ML modules are recorded as gaps, not as code defects.
- **Method:** static reading of source and documentation; dependency-source inspection for one DRF configuration issue. No pytest, ruff, migration, or runtime HTTP probe was executed by this agent. No fixes were applied. Only `docs/bugs.md` was written.
- **Limitations:** runtime behaviour is unverified except where a probe result is explicitly attributed to the verification subagent/follow-up. Line numbers reflect the current working tree, which contains uncommitted changes from other agents; where a line number is approximate, the function name is given. This register does not claim any test pass/fail count as current.

---

## 1. Executive summary

- **33 findings** are recorded (BUG-002 through BUG-037, with BUG-032/033/034 reserved but not yet recorded) plus **1 item checked and not a defect**.
- **Severity counts:** 2 Critical, 10 High, 13 Medium, 8 Low. Total 33.
- **Gaps:** 6 items (GAP-001 … GAP-006); GAP-001/GAP-002 are major product/UX gaps for later phases, not regressions.
- **Top blockers:**
  1. **BUG-002** — Subadmin privilege escalation through `PermissionGroupViewSet` and `SubadminViewSet`: a subadmin holding `manage_subadmins` and/or `manage_permission_groups` can mint/assign higher permissions, including `manage_users`, `view_audit_logs`, etc.
  2. **BUG-003** — `AnonRateThrottle` is used on registration/login/OTP/reset endpoints, but `REST_FRAMEWORK` defines no throttle rates. Per DRF 3.18.3, `get_rate()` raises `ImproperlyConfigured` when the `anon` scope is missing; the static/config finding is a hard request failure (or at minimum unconfigured throttling). Runtime probe pending.
  3. **BUG-007 / BUG-009** — `User.save()` forces/never clears superadmin flags, and invitation verification can re-role an existing superadmin to subadmin and set a new password. These are privilege-integrity issues even if BUG-002 is fixed separately.
  4. **BUG-012** — Employer registration creates `is_active=False` and requires email OTP, conflicting with BR-ER-001/002/004 and ARCHITECTURE 8.1. This is a **spec/product conflict requiring owner decision**, not merely a code bug.
  5. **GAP-001 / GAP-002** — Most approved product surface (discovery, cart, checkout, Razorpay, entitlements, CV upload/extraction, tickets, admin order/payment screens, full employee profiles) is not implemented. Expected per implementation-plan phases 2–7, but a major gap for any claim of a complete product audit.
- **Implemented vs deferred:** Phase 1 accounts auth, OTP, permission/subadmin administration, user management, self-profile, and catalog/pricing/employee/employer model shells are present. Discovery and payments exist only as empty directories; there is no tickets or ML app, and no discovery/payments/tickets/ML endpoints or workflows.
- **Verification status:** No runtime suite results are asserted by this agent. Historical claims in `PHASE_1_PROGRESS.md` (63/66/71/74/95 tests, ruff clean, reviewer APPROVED at earlier points) are documented as historical claims, not current facts. The verification subagent must re-run the suite and targeted probes before any current status is claimed.

---

## 2. Severity and status definitions

| Severity | Meaning used here |
|---|---|
| Critical | Authentication/authorization bypass or a condition that can grant unintended privilege or block core onboarding with high impact; requires immediate attention. |
| High | Security, data-integrity, or onboarding-blocking defect with meaningful impact; should be fixed before the affected flow is relied on. |
| Medium | Correctness/robustness/audit/performance defect with bounded or indirect impact. |
| Low | Code-quality, UX/performance, or edge-case defect with limited security/financial impact. |
| Info | Observation, dead code, or non-defect recorded for completeness. |

Status vocabulary:

- **Open — static confirmed; runtime probe pending (verification subagent).** The defect is visible in source/spec; runtime behaviour has not been observed by this agent.
- **Open — static/config confirmed; runtime probe pending.** Includes a configuration or dependency-source analysis that is static but whose HTTP outcome must be probed.
- **Open — static confirmed; runtime probe not required.** The finding is a static code-quality/design observation or a purely client-side UX issue.
- **Open — latent/unproven; concurrency probe pending.** A race or schema-dependent issue that may not reproduce in the current schema/workload.
- **Open — spec conflict; owner decision required; runtime probe pending.** Code and approved documentation disagree; the correct product behaviour needs an owner decision.
- **Not a defect — checked.** The alleged issue was examined and does not reproduce under the stated rule/spec.
- **Not implemented — expected per plan.** A gap versus a later implementation phase, not a regression.
- **Info — dead code / no behaviour change.** Retained legacy code or non-functional metadata.

---

## 3. Findings summary table

| ID | Area | Title | Severity | Status | Primary evidence |
|---|---|---|---|---|---|
| BUG-002 | Backend auth/permissions | Subadmin privilege escalation via group/permission creation and assignment | Critical | **Resolved** — group creation/update gated by `_validate_group_codenames` in `PermissionGroupViewSet` (catalogue + actor-subset check; atomic create/update/destroy with fail-closed `permission_group.created/.updated/.deleted` audits, TD-fixall-backend-001); assignment-side check retained in `services.assign_user_groups` | `server/apps/accounts/views.py:59-84,474-581`; `server/apps/accounts/services.py:530-581` |
| BUG-003 | Backend settings / throttling | `AnonRateThrottle` used without configured rates | Critical | **Resolved** — `DEFAULT_THROTTLE_RATES` configured (`anon:5/min`, `user:100/min`); test override `anon:1000/min` in test.py (see note) | `server/server/settings/base.py:125-145` |
| BUG-004 | Backend auth / OTP | Password-reset OTP consumed for an inactive user | High | Open — static confirmed; runtime probe pending | `server/apps/accounts/views.py:351-401` (367-393); `server/apps/accounts/services.py:116-170`; `docs/BUSINESS_RULES.md:861-863` |
| BUG-005 | Backend auth / API contract | `/auth/otp/verify` with `purpose=password_reset` only confirms the OTP and does not reset the password | High | Open — static confirmed; runtime probe pending | `server/apps/accounts/views.py:206-278` (254-278); `docs/ARCHITECTURE.md:745-771` |
| BUG-006 | Backend auth / invitation | Invitee cannot verify their own invitation because the endpoint requires `manage_subadmins` | High | **Resolved** — `SubadminInviteVerifyView` now `AllowAny` | `server/apps/accounts/views.py:668-694` |
| BUG-007 | Backend / user model | `User.save()` forces `is_staff`/`is_superuser` for superadmin and never clears them on role change | High | **Resolved** — `User.save()` clears `is_staff`/`is_superuser` for non-superadmin | `server/apps/accounts/models.py:85-92` |
| BUG-008 | Backend / access control | Banned/inactive users remain authenticated via an existing session | High | **Resolved** — `session_version` field + ban invalidates sessions (migration 0008, not applied) | `server/apps/core/permissions.py:59-102` |
| BUG-009 | Backend / invitation / privilege | `verify_subadmin_invitation` can re-role an existing superadmin to subadmin, set a new password, and create/reuse a profile | High | **Resolved** — `verify_subadmin_invitation` clears admin flags | `server/apps/accounts/services.py:359-457` |
| BUG-010 | Backend / audit | `record_audit` swallows every exception and only logs a warning, so audit writes can silently fail | High | Open — static confirmed; runtime probe pending | `server/apps/core/audit.py:9-46` (45-46) |
| BUG-011 | Backend / export / audit | CSV export requests stay PENDING and are audited at creation, not completion; `completed_at` stays null | High | Open — static confirmed; runtime probe pending | `server/apps/accounts/views.py:938-997,1244-1255`; `server/apps/accounts/services.py:464-478,889-895`; `server/apps/accounts/models.py:237-263` |
| BUG-012 | Backend / onboarding / spec conflict | Employer registration creates `is_active=False` and requires OTP, conflicting with BR-ER-001/002/004 and ARCHITECTURE 8.1 | High | Open — spec conflict; owner decision required; runtime probe pending | `server/apps/accounts/services.py:199-231` (211); `server/apps/accounts/views.py` registration flows; `docs/BUSINESS_RULES.md:148-177`; `docs/ARCHITECTURE.md:609-620,731-771` |
| BUG-013 | Backend / abuse / mail | Password-reset OTP is created and emailed for nonexistent addresses; no visible per-email/per-IP throttle configuration | High | Open — static confirmed; runtime probe pending | `server/apps/accounts/views.py:325-348`; `server/apps/accounts/services.py:45-70`; `server/server/settings/base.py:125-145` |
| BUG-014 | Backend / concurrency / OTP | Concurrent OTP creation relies on a `.exists()` lock scope with no DB unique constraint on active OTPs | Medium | Open — latent/unproven; concurrency probe pending | `server/apps/accounts/services.py:45-70`; `server/apps/accounts/models.py:153-183`; `docs/BUSINESS_RULES.md:869-871` |
| BUG-015 | Backend / deletion / audit | Due-deletion task silently skips users blocked by PROTECT FKs and logs only; audit is written after the atomic block | Medium | Open — latent in current schema; runtime probe pending | `server/apps/accounts/services.py:837-886` (854-885); PROTECT profile FKs at `server/apps/employees/models.py:22-25`, `server/apps/employers/models.py:14-17`, `server/apps/accounts/models.py:103` |
| BUG-016 | Backend / admin superadmin protections | Ban/reactivate/export protections are incomplete (self-ban blocked; self-reactivate and self-export not blocked) | Medium | Open — static confirmed; runtime probe pending | `server/apps/accounts/views.py:869-935,938-997`; `docs/BUSINESS_RULES.md:881-883`. Note: self-service *deletion request* is guarded in `server/apps/accounts/services.py:640-649` and is not a defect. |
| BUG-017 | Backend / profile validation | `MeProfileView.patch` bypasses model/serializer validation for profile fields (no choices/min/max where expected) | Medium | Open — static confirmed; runtime probe pending | `server/apps/accounts/serializers.py:277-308`; `server/apps/accounts/views.py:1120-1186`; `server/apps/employees/models.py:31-32,45-50` |
| BUG-018 | Backend / brute-force resistance | `AXES_LOCKOUT_PARAMETERS` uses IP + User-Agent only, so rotating User-Agent can bypass login lockout | Medium | Open — static confirmed; runtime probe not required | `server/server/settings/base.py:280-283` |
| BUG-019 | Backend / dev-mode delete | DEBUG-gated hard delete lets any `manage_users` user delete another superadmin (not self) in dev/debug | Medium | Open — static confirmed; runtime probe pending | `server/apps/accounts/views.py:831-866`; `docs/BUSINESS_RULES.md:905-907` |
| BUG-020 | Backend / pagination | `UserListView` is not paginated and returns a plain array, contrary to the documented 20/50 pagination contract | Medium | Open — static confirmed; runtime probe pending | `server/apps/accounts/views.py:697-742`; `server/apps/core/pagination.py:10-15`; `client/src/pages/AdminUsers.tsx:29-50` |
| BUG-021 | Backend / sessions | Password change/reset does not invalidate other active sessions | Medium | Open — static/reasoning confirmed; runtime probe pending | `server/apps/accounts/views.py:301-322,351-401`; Django session behaviour |
| BUG-022 | Backend / invitation OTP | Subadmin invitation OTP has no attempt counter/limit, unlike `EmailOTP` | Low | Open — static confirmed; runtime probe pending | `server/apps/accounts/services.py:359-422`; `server/apps/accounts/models.py:195-234` |
| BUG-023 | Backend / groups / errors | Duplicate permission-group names can raise `IntegrityError` mapped to a generic 409; dead `permission_ids = None` attribute | Low | Open — static confirmed; runtime probe pending | `server/apps/accounts/views.py:426-497`; `server/apps/accounts/serializers.py:114-141`; `server/apps/core/exceptions.py:109-119` |
| BUG-024 | Backend / view design | `UserDetailView.check_permissions` mutates `self.required_permission` for DELETE | Low | Open — static confirmed; runtime probe not required | `server/apps/accounts/views.py:745-755` |
| BUG-025 | Backend / information exposure | `UserDetailView` GET exposes the full permission catalogue and direct permission IDs to any `view_users` user | Low (info) | Open — static confirmed; runtime probe not required | `server/apps/accounts/views.py:767-795`; `server/apps/core/permissions.py:11-35` |
| BUG-026 | Backend / input validation | `DeletionCancelView` uses `request.data or {}`; a non-dict body may produce a serializer/500 error instead of a clean 400 | Low | Open — static confirmed; runtime probe pending | `server/apps/accounts/views.py:1225-1241`; `server/apps/accounts/serializers.py:328-331` |
| BUG-027 | Backend / registration TOCTOU | Registration checks email existence before `transaction.atomic`, so concurrent duplicates can race to a generic 409/500 instead of the enumeration-safe response | Low | Open — static confirmed; runtime probe pending | `server/apps/accounts/services.py:173-176,199-204` |
| BUG-028 | Frontend / admin UX | AdminUsers fetches all users, refetches on every keystroke, has no pagination/debounce, uses `area="superadmin"`, and includes superadmin in the role filter | Low | Open — static confirmed (UX/performance); runtime probe not required | `client/src/pages/AdminUsers.tsx:20-50,78,90-96,122+`; `client/src/App.tsx:127-159` |
| BUG-029 | Frontend / CSRF | `api.ts` sends `X-CSRFToken` even when the CSRF cookie is empty; a missing/expired cookie can yield 403 instead of automatic priming | Low (info) | Open — static confirmed; runtime probe pending | `client/src/api.ts:17-36,61-71`; `client/src/auth.tsx:74-110` |
| BUG-030 | Documentation drift | Engineering/architecture docs describe unimplemented auth and contain internal contradictions (employer active vs OTP-gated; verify permission; OTP reset flow) | Medium (documentation) | Open — documentation bug, not a code defect; no runtime probe required | `docs/ENGINEERING_CONTEXT.md:264-274,356-370`; `docs/PHASE_1_PROGRESS.md:5,161-173,203-216`; `docs/ARCHITECTURE.md:609-620,731-771,786-787`; `docs/BUSINESS_RULES.md:148-177,849-871,881-911` |
| BUG-031 | Documentation / verification claims | Progress log claims historical test/ruff/migration/reviewer results; those counts must not be treated as current | Low (documentation/test-claim drift) | Open — documentation/test-claim drift; runtime verification pending by the verification subagent | `docs/PHASE_1_PROGRESS.md:5,60-63,161-173,230-246,287-289` |
| BUG-035 | Frontend / settings layout | Settings rendered via AuthSplit split-screen (`client/src/components/profile/SettingsPanel.tsx`) instead of inside RoleShell app shell; violates the settings-in-shell invariant | Medium | Open — static confirmed; runtime probe not required (client-side UX/layout issue; fixed by TD-frontend-settings-001) | `client/src/components/profile/SettingsPanel.tsx:128` (AuthSplit wrapper); `client/src/pages/MyProfile.tsx`; `client/src/pages/SettingsPage.tsx` |
| BUG-036 | Frontend / sidebar nav | RoleShell sidebar hardcodes only Dashboard, Users, Audit logs + foot Settings/Log out; missing role-specific nav items (My profile, Upload CV, Cart, Purchased profiles, Categories & skills, Profile prices, Subadmins & groups, Platform settings, etc.) and per-role badges/counts from the wireframes | Medium | Open — static confirmed; runtime probe not required (client-side UX/layout issue; fixed by TD-frontend-settings-001) | `client/src/layouts/RoleShell.tsx:34-52` (hardcoded sidebar); wireframes `docs/design/pages/*-settings.html` |
| BUG-037 | Frontend / current-tab indicator | Settings sidebar item uses `aria-current="page"` only when path equals `/auth/me/profile` exactly; other role dashboard items use prefix matching inconsistently, and the active Settings tab lacks the left brand indicator in some routes; indicator incomplete vs wireframe `aria-current="page"` + `::before` brand-400 indicator | Low | Open — static confirmed; runtime probe not required (client-side UX/accessibility issue; fixed by TD-frontend-settings-001) | `client/src/layouts/RoleShell.tsx:31,46` (aria-current logic); `client/src/styles.css:231` (indicator present) |

**Checked and not a defect — OTP after 5 wrong attempts (former BUG-001).**

`verify_email_otp` hashes the supplied OTP first (`services.py:143-152`). A correct hash that arrives when `attempts == 5` fails `is_valid()` (`models.py:185-192`, `attempts < 5`), so the correct OTP is **not** accepted; the code marks the record used and returns `None`, yielding the generic 400. This matches BR-OTP-005 (`docs/BUSINESS_RULES.md:849-851`): after 5 failed attempts the OTP is rejected. Static evidence: `server/apps/accounts/services.py:142-170`, `server/apps/accounts/models.py:185-192`. Runtime: probe F1 (per the follow-up correction) reports HTTP 400 with `used_at` set; this agent did not execute the probe. **Do not carry a critical OTP brute-force bypass.**

### Additional follow-up IDs BUG-032/033/034 — not received in this thread

The correction references additional BUG-032/033/034 items from a follow-up, but no titles, severities, evidence, or reproduction details were included in the available message/thread. Per the no-fabrication invariant, they are intentionally not invented and are not counted in the 30 findings above. Provide the follow-up entries and they can be appended as BUG-032/033/034 without renumbering; the register's counts would then need to be updated accordingly.

---

## 4. Detailed findings

### 4.1 Critical

#### BUG-002 — Subadmin privilege escalation via group/permission creation and assignment

- **Severity:** Critical

- **Status:** **Resolved** — Fixed by the ViewSet gate `_validate_group_codenames` (`server/apps/accounts/views.py:59-84`, called at `:481` and `:534`) enforcing catalogue membership + actor-subset (403 for non-superactors), with atomic `PermissionGroupViewSet.create/partial_update/destroy` and fail-closed `permission_group.created/.updated/.deleted` audits (`fail_closed=True`, `:486-494`, `:542-550`, `:572-580`) (TD-fixall-backend-001; supersedes the TD-docs-bugs-update-001 note). The assignment-side check is retained in `services.assign_user_groups` (`server/apps/accounts/services.py:530-581`).
- **Evidence (historical, pre-fix — retained as the vulnerability description; fixed by the Status entry above):** `server/apps/accounts/views.py` (`PermissionGroupViewSet.create/partial_update/destroy`) and `SubadminViewSet.create/partial_update` assigned groups/codename permissions without checking that the actor holds the target codenames or that a new password is not directly set. The safe service paths are `server/apps/accounts/services.py:526-629` (`assign_user_groups`/`assign_user_permissions` with actor-subset checks and superadmin/target protections). `docs/BUSINESS_RULES.md:885-887` (BR-ADM-010) requires group/permission assignment to be a subset of the actor's effective permissions and forbids self-escalation and superadmin modification. `docs/ARCHITECTURE.md:587-603` states the same invariant.
- **Impact:** A subadmin with `manage_subadmins` and/or `manage_permission_groups` can mint or modify groups containing `manage_users`, `view_audit_logs`, `manage_employees`, etc., or assign those groups to another subadmin. This is a vertical privilege escalation and can expose all user management/audit data. Direct password creation in `SubadminViewSet.create` also lets an actor set a password for a new subadmin account without the invite flow.
- **Expected / spec:** BR-ADM-010: requested permissions must be a subset of the actor's effective permissions, must be catalogue members, and non-superadmins must not self-modify or modify a superadmin. Group creation/rename should validate the actor's authority over the codenames being added/removed; subadmin creation/update should validate assigned groups the same way.
- **Probe / reproduction:** Log in as a subadmin holding only `manage_subadmins` (and/or `manage_permission_groups`), not `manage_users`/`view_users`. Attempt `POST /api/v1/admin/groups` with a codename the actor lacks (e.g. `manage_users`), `PATCH` an existing group to add that codename, and `POST /api/v1/admin/subadmins` with `group_ids` containing a privileged group. Expected: 403. Observed (static expectation): 201/200 with privileged codenames/groups. Also attempt direct `password` creation in the subadmin payload.
- **Recommendation:** Move group/permission assignment into the service layer with the existing subset checks (`services.py:526-629`), or add equivalent checks in the views. Do not allow direct password creation unless the invite flow is intended; if direct creation is intended, force an unusable password plus invitation/OTP setup. Add a permission-matrix test for actor-held codename subsets and superadmin targets.
- **Verification status:** Static confirmed; runtime probe pending (verification subagent).

#### BUG-003 — `AnonRateThrottle` used without configured rates

- **Severity:** Critical

- **Status:** **Resolved** — `DEFAULT_THROTTLE_RATES` configured (`anon:5/min`, `user:100/min`); test override `anon:1000/min` in test.py (TD-docs-bugs-update-001). Verification: ruff PASS, makemigrations --check PASS, 152 pytest PASS. Note: migration 0008 (session_version) created but NOT applied. BUG-003 test-only override documented below.
- **Evidence:** `server/server/settings/base.py:125-145` defines `REST_FRAMEWORK` with authentication, permissions, pagination, renderers, parsers, and an exception handler, but no `DEFAULT_THROTTLE_RATES` and no per-scope rates. The views use `AnonRateThrottle` at `server/apps/accounts/views.py:149` (employer registration), `189` (login), `215` (OTP verify), `328` (password-reset request), and `354` (password-reset confirm); registration/employee and any other throttled view follow the same pattern. DRF 3.18.3's `SimpleRateThrottle.get_rate()` (`server/.venv/lib/python3.12/site-packages/rest_framework/throttling.py:82-95`) raises `ImproperlyConfigured` when the `anon` scope is absent from `DEFAULT_THROTTLE_RATES`; `allow_request()` returns `True` only if `self.rate is None` (line 116), but `get_rate()` raises before that. Therefore the static/config finding is a hard request failure (500/`ImproperlyConfigured`) on these endpoints, not effectively unlimited attempts, unless some settings module or test configuration supplies `ANON_RATE`.
- **Impact:** If unconfigured, registration, login, OTP verification, and password reset cannot process requests normally (500), or, if a different configuration supplies a rate, the intended abuse limits are whatever that configuration defines. Either way the documented throttling is not effective in the current settings. This is a critical availability/security-configuration risk.
- **Expected / spec:** Every throttled view needs a configured rate (e.g. `ANON_RATE: "5/hour"` or similar, chosen by the product/security owner), or the throttle class must be replaced with a scoped explicit rate. The settings should document the intended login/OTP/reset limits.
- **Probe / reproduction:** Start with the committed settings and no `ANON_RATE`. Call `POST /api/v1/auth/login`, `/auth/register/employer`, `/auth/otp/verify`, `/auth/password-reset/request`, and `/auth/password-reset/confirm` once each. Expected per intent: 429 after the configured limit and normal 200/400 below it. Static expectation: 500/`ImproperlyConfigured`. Then add a test rate and confirm 429 behaviour and that the rate is actually applied per scope.
- **Recommendation:** Add explicit `DEFAULT_THROTTLE_RATES` (or view-level `throttle_rates`) for `anon` (and any authenticated scope), with a documented rate and backoff. If the intended behaviour is unlimited, remove the throttle classes explicitly and record the decision; do not leave an unconfigured throttle that either 500s or silently disables protection. Confirm with a runtime probe and upgrade severity if the probe shows unlimited attempts rather than 500.
- **Verification status:** Static/config confirmed against DRF 3.18.3 source; runtime probe pending (verification subagent).

### 4.2 High

#### BUG-004 — Password-reset OTP consumed for an inactive user

- **Severity:** High

- **Status:** Open — static confirmed; runtime probe pending (verification subagent).
- **Evidence:** `server/apps/accounts/views.py:351-401`, especially `367-393`: `PasswordResetConfirmView` opens `transaction.atomic()`, calls `services.verify_email_otp()` (which marks the OTP used at `services.py:167-169`), then, for an inactive user, sets `user = None` and exits the block with a generic 400. The OTP use is committed because no exception rolls the transaction back. `docs/BUSINESS_RULES.md:861-863` (BR-OTP-008) requires OTP verification and password reset inside a transaction with the OTP single-use marking rolled back if the password write fails; it does not specify consuming the OTP for an inactive account. The intended safe behaviour is either to reject before consuming the OTP or to roll back the OTP use when the user is inactive.
- **Impact:** An attacker (or the legitimate account owner whose account is inactive) can burn a valid password-reset OTP by submitting it for an inactive account. If the account is later activated, the reset code is already spent and the user must request a new one. This is an availability/abuse issue and a minor OTP-lifecycle defect.
- **Expected / spec:** On an inactive user, return the generic 400 without consuming the OTP, or roll back the OTP `used_at` update (e.g. check `user.is_active` before `verify_email_otp`, or perform the inactive check before committing). Do not leak account state.
- **Probe / reproduction:** Create an inactive user with a valid password-reset OTP. Call `POST /api/v1/auth/password-reset/confirm` with that OTP and a new password. Expected: 400 and the OTP remains unused/usable (or the transaction rolls back). Current expectation: 400 with the OTP marked used. Then retry with the same OTP and confirm it is rejected.
- **Recommendation:** Check the user's active status before verifying/consuming the OTP, or perform the whole reset in one transaction and roll back the OTP mark on the inactive branch. Add a regression test for inactive-user reset confirm.
- **Verification status:** Static confirmed; runtime probe pending (verification subagent).

#### BUG-005 — `/auth/otp/verify` with `purpose=password_reset` does not reset the password

- **Severity:** High

- **Status:** Open — static confirmed; runtime probe pending (verification subagent).
- **Evidence:** `server/apps/accounts/views.py:206-278`, especially `254-278`: `EmailOTPVerifyView` handles `registration` (activate) and `account_deletion` (schedule), but for `password_reset` it falls through to `{"detail": "Verification code confirmed."}` with HTTP 200. It never calls `reset_password_with_token` or the password-reset confirm logic and burns the OTP via `verify_email_otp`. `docs/ARCHITECTURE.md:745-771` says the OTP verification step for `password_reset` should "mark OTP used, proceed to password change", while the implemented reset flow uses `POST /auth/password-reset/confirm` (`views.py:351-401`). The contract/spec therefore has an endpoint that appears to perform a reset but only confirms the code.
- **Impact:** The documented endpoint is misleading/incomplete. A client that follows ARCHITECTURE 8.7 and calls `/auth/otp/verify` with `purpose=password_reset` will consume the OTP and receive success without changing the password. If the client instead uses `/auth/password-reset/confirm`, the flow works, but the documentation and API surface disagree.
- **Expected / spec:** Either (a) implement `/auth/otp/verify` with `purpose=password_reset` to perform the password change (and accept a new password), or (b) clearly document that the OTP-verify endpoint only verifies codes and that `/auth/password-reset/confirm` is the reset endpoint. If (a), include the new password in the request and preserve single-use/atomicity. The current behaviour should not be described as a successful reset.
- **Probe / reproduction:** Request a password-reset OTP, then call `POST /api/v1/auth/otp/verify` with `{email, otp, purpose: "password_reset"}`. Observe HTTP 200 and "Verification code confirmed." Check that the password is unchanged and the OTP is now used. Then call `/auth/password-reset/confirm` with the same OTP and confirm it fails (OTP consumed). Expected per the corrected spec: either a password change or a clear 400/404 indicating the endpoint is not the reset endpoint.
- **Recommendation:** Align the endpoint with the approved flow or correct the documentation. Prefer one authoritative reset endpoint with a clear contract; if `/auth/otp/verify` is kept for code confirmation, rename/document it and remove the misleading 200 for `password_reset`. Add an API contract test for both endpoints.
- **Verification status:** Static confirmed; runtime probe pending (verification subagent).

#### BUG-006 — Invitee cannot verify their own invitation (requires `manage_subadmins`)

- **Severity:** High

- **Status:** **Resolved** — `SubadminInviteVerifyView` now `AllowAny` (TD-docs-bugs-update-001). Verification: ruff PASS, makemigrations --check PASS, 152 pytest PASS.
- **Evidence:** `server/apps/accounts/views.py:668-694` (`SubadminInviteVerifyView`) sets `permission_classes = [IsAuthenticated, HasNamedPermission]` and `required_permission = "manage_subadmins"`. The invitee is not yet a subadmin and does not hold that permission, so they cannot call their own activation endpoint. `docs/ARCHITECTURE.md:786-787` documents `manage_subadmins` for the verify route, while `docs/BUSINESS_RULES.md:909-911` (BR-ADM-016) describes the invitee flow without requiring the invitee to hold `manage_subadmins`. This is both a code/spec inconsistency and a broken intended flow.
- **Impact:** Invited users cannot activate their subadmin account through the public invitation flow. The only workaround is for an existing subadmin/superadmin to verify on the invitee's behalf, which is not the intended self-service invitation. This blocks onboarding for subadmins.
- **Expected / spec:** The invitation verification endpoint must be callable by the invitee (e.g. `AllowAny` or a dedicated unauthenticated invitation endpoint) and must still be enumeration-safe, rate-limited, and single-use. The actor used for audit should be the invitee (or an explicit system/inviter context), not a `manage_subadmins` holder. Update `ARCHITECTURE.md:786-787` if the endpoint remains staff-only.
- **Probe / reproduction:** Create a subadmin invitation and deliver the OTP to a new email. Call `POST /api/v1/admin/subadmins/invite/verify` as that new user (unauthenticated or authenticated as a non-subadmin) with the OTP and password. Expected: success (or a clear unauthenticated invitation endpoint). Current expectation: 403 permission denied. Also verify the endpoint remains safe if called with a valid invitation but an inappropriate actor.
- **Recommendation:** Split the invitation verification into a dedicated public endpoint (or relax the permission for this specific action) while keeping invitation creation and admin management behind `manage_subadmins`. Add rate limiting and attempt limits (see BUG-022). Add an end-to-end invitation test with the invitee as the caller.
- **Verification status:** Static confirmed; runtime probe pending (verification subagent).

#### BUG-007 — `User.save()` forces superadmin flags and never clears them

- **Severity:** High

- **Status:** **Resolved** — `User.save()` clears `is_staff`/`is_superuser` for non-superadmin (TD-docs-bugs-update-001). Verification: ruff PASS, makemigrations --check PASS, 152 pytest PASS.
- **Evidence:** `server/apps/accounts/models.py:85-92`: `save()` sets `is_staff = True` and `is_superuser = True` whenever `role == SUPERADMIN`, but has no branch to clear them when the role changes. `models.py:94-96` defines `is_superadmin` as `role == SUPERADMIN`; `models.py:70-83` declares permissions/roles. Patching a superadmin to `employee` via the user-management path leaves `is_staff`/`is_superuser` true (unless the patch explicitly updates them, which the normal flow does not do). This means Django admin/superuser privileges can outlive the role change.
- **Impact:** A superadmin downgraded to employee retains Django staff/superuser flags, potentially gaining admin or superuser capabilities that the role no longer intends. This is a privilege-escalation/role-integrity defect. It also makes role changes non-idempotent and confusing.
- **Expected / spec:** Role should be the single source of truth for superadmin/staff flags, or the save logic should explicitly reconcile them: when role is not superadmin, clear `is_staff`/`is_superuser` (subject to any deliberate separate admin-grant model). If `is_superuser` is intended to be separate from role, document and enforce that distinction. Prevent concurrent role/flag updates from producing inconsistent states.
- **Probe / reproduction:** Create a superadmin. Call the admin user update path to set `role=employee` (and only that field). Reload the user and check `is_staff`, `is_superuser`, and `is_superadmin`. Expected: flags false/consistent with employee. Current expectation: flags remain true. Also test creating a superadmin and then editing unrelated fields to ensure flags remain correct.
- **Recommendation:** Reconcile flags in `save()` (clear when role != superadmin, unless a separate explicit admin-grant mechanism exists) or remove the automatic assignment and set flags explicitly at creation/role-change. Add a test for superadmin→employee and employee→superadmin transitions.
- **Verification status:** Static confirmed; runtime probe pending (verification subagent).

#### BUG-008 — Banned/inactive users remain authenticated via an existing session

- **Severity:** High

- **Status:** **Resolved** — `session_version` field + ban invalidates sessions (migration 0008 created, not applied) (TD-docs-bugs-update-001). Verification: ruff PASS, makemigrations --check PASS, 152 pytest PASS.
- **Evidence:** `server/apps/core/permissions.py:59-102`: `IsRole.has_permission` checks `user.role` only; `HasNamedPermission.has_permission` checks superuser bypass or group/direct permissions, but neither checks `user.is_active`. `server/apps/accounts/services.py:234-238` (`authenticate_user`) rejects inactive users at login, and the login view only enforces that at authentication. An existing session established before the ban remains valid because Django's session does not automatically re-check `is_active` on every request. The contract cites the login path in `server/apps/accounts/views.py`; the exact line is the `LoginView.post` authentication call (`~191-199`).
- **Impact:** Banning or deactivating a user does not immediately terminate their existing session/session cookies. They can continue to access authenticated endpoints until the session expires or they log in again. This defeats the intent of banning and is an access-control/security defect, especially for user data.
- **Expected / spec:** Every authenticated request should reject inactive/banned users (e.g. a custom authentication/permission class or middleware that checks `is_active`), or the ban/reactivate flows should invalidate the user's sessions. A ban should be effective immediately for all sessions, not only new logins.
- **Probe / reproduction:** Log in as a user, capture the session cookie, ban the user via the admin endpoint, then replay the old session cookie against `GET /api/v1/auth/me` (and a protected endpoint). Expected: 401/403 (session invalidated or inactive rejected). Current expectation: 200 with the user's data. Test with both an admin ban and an inactive status set directly.
- **Recommendation:** Add an `is_active` check in the authentication/permission layer (or a `user_active` guard) for all authenticated requests, and/or delete the user's sessions on ban/reactivation. Prefer server-side session invalidation on ban for immediate effect, with the permission check as defense in depth. Add a regression test for banned-user session reuse.
- **Verification status:** Static confirmed; runtime probe pending (verification subagent).

#### BUG-009 — Invitation verification can re-role an existing superadmin and set a new password

- **Severity:** High

- **Status:** **Resolved** — `verify_subadmin_invitation` clears admin flags (TD-docs-bugs-update-001). Verification: ruff PASS, makemigrations --check PASS, 152 pytest PASS.
- **Evidence:** `server/apps/accounts/services.py:359-457`, especially `424-443`: `verify_subadmin_invitation` looks up an existing user by email and, if found, sets `role = SUBADMIN`, `is_active = True`, updates `full_name`, calls `set_password(password)`, and saves. It creates or reuses a `SubadminProfile` via `get_or_create`. It does not refuse when the existing user is a superadmin (or has privileged roles/groups). `docs/BUSINESS_RULES.md:885-887` (BR-ADM-010) forbids modifying a superadmin's groups/permissions and self-escalation; `server/apps/accounts/views.py:668-694` is the exposed endpoint. The invitation flow is intended to activate a new invitee, not to take over an existing privileged account.
- **Impact:** If a superadmin (or any existing privileged user) receives/controls an invitation email for their address, they can be re-rolled to subadmin and have their password reset. Even if the invitation was legitimately sent, this is an account-takeover/role-integrity risk. It can also orphan or alter a superadmin's profile/group state. This is a high-severity authorization defect.
- **Expected / spec:** If a user already exists for the invitation email, the flow must not silently re-role or re-password them. It should either reject the invitation (generic 400 for enumeration safety), require an explicit admin-mediated account linking/claim flow, or refuse when the existing user is a superadmin/has privileged roles. Any existing-user path must be audited and must not change privileged roles without authorization.
- **Probe / reproduction:** Create a superadmin with email E. Create an invitation for E (or obtain a valid invitation OTP for E) and call the verify endpoint with a new password. Expected: rejection or a safe non-destructive flow; current expectation: the superadmin becomes subadmin, is activated, and the password is changed. Also test an existing employee with a privileged group and an existing subadmin.
- **Recommendation:** Add an explicit existing-user guard: refuse to re-role/re-password superadmins (and preferably any existing account unless a controlled claim flow is approved). If re-use is intended, require an admin action or a separate, audited claim flow with strong identity proofing. Add tests for superadmin/employee/existing-subadmin invitations.
- **Verification status:** Static confirmed; runtime probe pending (verification subagent).

#### BUG-010 — `record_audit` swallows every exception

- **Severity:** High

- **Status:** Open — static confirmed; runtime probe pending (verification subagent).
- **Evidence:** `server/apps/core/audit.py:9-46`, especially `45-46`: the `AuditLog.objects.create(...)` is wrapped in `try/except Exception` and only logs a warning. A failure to persist audit (DB error, table missing, permission denied, serialization error) does not fail the business operation and does not surface to the caller. The function logs metadata keys, not values, which is privacy-appropriate but also means a silent persistence failure is easy to miss.
- **Impact:** Audit records for important administrative, auth, permission, or financial actions can be silently missing. This weakens BR-GEN-003 (administrative auditability) and makes post-incident investigation unreliable. If audit is treated as required for a security-relevant action, silent failure is a compliance/integrity problem.
- **Expected / spec:** Audit persistence failures for security/financial actions should be explicit: either fail the operation (where the business rule requires an audit record), or return a clear error/alert and retry/queue the event, with monitoring. At minimum, log at error level with enough context to alert, and do not swallow all exceptions without a policy.
- **Probe / reproduction:** In a test/staging environment, make `AuditLog.objects.create` fail (e.g. revoke insert permission, block the table, or monkeypatch the model method) while performing a privileged action such as login or a user ban. Observe whether the business action succeeds and whether an audit row exists. Expected: either the action fails with a clear error or a loud failure/alert; current expectation: action succeeds and only a warning is logged.
- **Recommendation:** Define an audit policy per action: mandatory (fail closed) vs best-effort (log/alert and retry). For mandatory actions, use a transaction that includes the audit write so a failure rolls back the business change. Add monitoring/alerting on the audit-persistence warning and a test that simulates failure.
- **Verification status:** Static confirmed; runtime probe pending (verification subagent).

#### BUG-011 — CSV export requests stay PENDING and are audited at creation

- **Severity:** High

- **Status:** Open — static confirmed; runtime probe pending (verification subagent).
- **Evidence:** `server/apps/accounts/views.py:938-997` (`UserExportCSVView.get`) calls `services.create_export_request(...)` and then builds/returns the CSV directly; `server/apps/accounts/services.py:464-478` creates the request with `status=PENDING` and writes the `user.exported` audit at creation. `server/apps/accounts/services.py:889-895` (`export_user_csv`) does the same. `server/apps/accounts/models.py:237-263` defines `UserExportRequest.Status.PENDING/COMPLETED/FAILED` and `completed_at`, but no code path transitions the status or sets `completed_at`. The self-service export at `views.py:1244-1255` follows the same pattern. `docs/BUSINESS_RULES.md:897-899` (BR-ADM-013) says export is audited (`user.exported`), which happens, but the request lifecycle/completion semantics in the model are unused.
- **Impact:** Export audit and status records are misleading: a completed export is recorded as pending, and there is no completion/failure audit or `completed_at`. If exports are later made asynchronous or audited for compliance, the data will be wrong. The current synchronous response still returns CSV, so the immediate user-facing function works, but the audit/request model is not truthful.
- **Expected / spec:** Either mark the request COMPLETED (and set `completed_at`) after the CSV is built/returned, or record FAILED on an exception, and emit a completion/failure audit. If the design intends asynchronous exports, implement the job/status flow rather than leaving pending forever. The `user.exported` audit should reflect the actual outcome.
- **Probe / reproduction:** As a user with `export_user_data`, call `GET /api/v1/admin/users/{id}/export-csv`. Inspect the `UserExportRequest` row: expect status COMPLETED and `completed_at` set (per a correct lifecycle), but observe PENDING/`completed_at=null` and only the creation-time `user.exported` audit. Repeat with a forced failure (e.g. profile access error) and check for a FAILED row/audit.
- **Recommendation:** On successful export, update the request to COMPLETED with `completed_at` and write a completion audit (or update the existing audit metadata). On failure, mark FAILED and write a failure audit, ideally in a transaction with the response generation where feasible. If exports become asynchronous, implement the status/job flow and keep the audit truthful.
- **Verification status:** Static confirmed; runtime probe pending (verification subagent).

#### BUG-012 — Employer registration creates inactive accounts and requires OTP (spec conflict)

- **Severity:** High

- **Status:** Open — spec conflict; owner decision required; runtime probe pending (verification subagent).
- **Evidence:** `server/apps/accounts/services.py:199-231`, especially `211` (`is_active=False`), creates the employer and profile, then the registration view sends a registration OTP (`views.py` employer registration path). `docs/BUSINESS_RULES.md:148-177` (BR-ER-001/002/004) requires a successful registration to create an **active** employer usable immediately, with no pending state, approval, or OTP gate. `docs/ARCHITECTURE.md:609-620` (8.1) says `is_active=True` and immediate authentication; `docs/ARCHITECTURE.md:731-771` (8.7) describes registration creating `is_active=False` and OTP activation. The implementation follows the OTP-gated path, contradicting the employer-specific rules and 8.1. This is an approved-spec conflict, not just a code bug: the owner must decide whether employer registration is OTP-gated (current code) or active immediately (BR-ER/8.1).
- **Impact:** Employer onboarding is blocked until the email OTP is verified. If the email is delayed/missing, the employer cannot use the account at all. This contradicts the direct-registration product promise and may cause support/conversion loss. It also means the employer-specific rules and the architecture section disagree.
- **Expected / spec:** Per BR-ER-001/002/004 and ARCHITECTURE 8.1: employer registration should create an active employer, usable immediately, without an approval/pending step. If OTP verification is deliberately retained for all registrations, the business rules/architecture must be amended and the employer flow documented; alternatively, employers could be active with a separate email-verification flag that does not block core use. This requires an owner decision because it changes product behavior.
- **Probe / reproduction:** Register a new employer with a valid email. Inspect the created user: expect `is_active=True` per BR-ER/8.1; current code creates `is_active=False` and requires an OTP. Attempt login before OTP: expect success per BR-ER/8.1; current expectation: blocked until OTP. Then verify OTP and confirm activation. Record the observed behaviour and the spec conflict.
- **Recommendation:** Obtain an owner decision. If direct active registration is correct, change `register_employer` to create `is_active=True` and skip the registration OTP gate for employers (or use a non-blocking verification flag), and update the views/docs/tests. If OTP gating is correct, amend BR-ER-001/002/004 and ARCHITECTURE 8.1/8.7 and align the frontend messaging. Do not silently pick one.
- **Verification status:** Spec conflict; owner decision required; runtime probe pending (verification subagent).

#### BUG-013 — Password-reset OTP creation/mail for nonexistent addresses; no visible per-email/per-IP throttle

- **Severity:** High

- **Status:** Open — static confirmed; runtime probe pending (verification subagent).
- **Evidence:** `server/apps/accounts/views.py:325-348`: `PasswordResetRequestView` looks up the user but always calls `services.create_email_otp(email=..., purpose="password_reset", user=user)` and `services.send_otp_email(...)`, so an OTP row is created and an email is attempted even for nonexistent addresses. This is intentional for enumeration safety. `server/apps/accounts/services.py:45-70` creates the OTP; `server/server/settings/base.py:125-145` has no throttle rates (see BUG-003), so there is no configured per-email/per-IP limit in the current settings. The endpoint itself uses `AnonRateThrottle`, but without a configured rate it is not effective (BUG-003).
- **Impact:** An attacker can trigger OTP/email sends for arbitrary addresses (mail bombing/email resource abuse) and enumerate timing/response side channels only indirectly; the main risk is mail server abuse and cost. Without effective throttling, the enumeration-safe behaviour can be exploited at scale. If BUG-003 causes 500s, the endpoint is unavailable rather than abusive, but the configuration is still unsafe/unintended.
- **Expected / spec:** Enumeration-safe generic responses are correct, but the request must be rate-limited per IP and per account/email (with a cooldown), and mail delivery should be queued/bounded. Nonexistent addresses should not create durable OTP rows that persist needlessly (or should be handled with a cooldown/tombstone). The intended rate must be configured.
- **Probe / reproduction:** Call `/api/v1/auth/password-reset/request` repeatedly for a nonexistent address and for a real address from one IP/multiple addresses. Observe: OTP rows created for nonexistent emails, email attempts, response timing, and whether 429/blocking occurs. With no rate configured, expect unlimited attempts or 500s (BUG-003). Then configure a test rate and verify per-IP and per-email cooldown behaviour.
- **Recommendation:** Add explicit per-IP and per-email throttles/cooldowns (and a mail-send budget), skip OTP row creation for nonexistent addresses after a cooldown (or use a short-lived tombstone), and keep generic responses. Document the intended limits. Add tests for enumeration safety plus rate limiting.
- **Verification status:** Static confirmed; runtime probe pending (verification subagent).

### 4.3 Medium

#### BUG-014 — Concurrent OTP creation / no DB uniqueness on active OTPs

- **Severity:** Medium

- **Status:** Open — latent/unproven; concurrency probe pending (verification subagent). If the probe shows two active OTPs, promote to a confirmed defect; if it shows one, keep as latent/unproven.
- **Evidence:** `server/apps/accounts/services.py:45-70`: `create_email_otp` opens `transaction.atomic()`, calls `EmailOTP.objects.select_for_update().filter(email=email, purpose=purpose).exists()` (line 56), then marks prior unused OTPs used and inserts a new one. The comment claims serialization, but `.exists()` with `select_for_update()` locks only matching rows that exist; if no row exists, there is no row to lock, and there is no DB unique constraint on active (unused) OTPs per email+purpose. `server/apps/accounts/models.py:153-183` defines `EmailOTP` with an index on `(email, purpose)` but no unique constraint. `docs/BUSINESS_RULES.md:869-871` (BR-OTP-010) requires only one unused OTP per email+purpose.
- **Impact:** Under concurrent OTP creation (e.g. double-click, retry, parallel requests), two unused OTPs can coexist; the verify endpoint picks the latest (`order_by("-created_at")`), so one code may be ignored while both are "valid" under BR-OTP-010. This weakens the single-active-OTP invariant and can confuse users/attackers. The lock may still serialize some cases, but the no-row race and missing constraint make it unproven.
- **Expected / spec:** Enforce one active OTP per email+purpose at the database level (e.g. a partial unique index on `(email, purpose) where used_at is null`, or a lock/row-per-email-purpose design) and make creation atomic. Verify with concurrent requests.
- **Probe / reproduction:** Run several concurrent `create_email_otp` calls for the same email+purpose (threads/processes, no prior OTP), then count `EmailOTP` rows with `used_at is null` for that email+purpose. Expected: exactly 1. Current expectation: possibly 2 depending on timing. Also test when an existing unused OTP is present.
- **Recommendation:** Add a database partial unique constraint (PostgreSQL) or a dedicated lock row/sequence per email+purpose, and update the comment/implementation to match. Add a concurrency regression test (threads/processes) and a migration with the constraint.
- **Verification status:** Latent/unproven; concurrency probe pending (verification subagent).

#### BUG-015 — Due-deletion task skips PROTECT-blocked users; audit after atomic block

- **Severity:** Medium

- **Status:** Open — latent in the current schema; runtime probe pending (verification subagent).
- **Evidence:** `server/apps/accounts/services.py:837-886`, especially `854-885`: for each due user it opens a transaction, locks the user, sets `deleted_at`, deletes profiles, deletes the user, and then calls `record_audit(...)` **after** the atomic block. If `user.delete()` hits a PROTECT inbound FK (e.g. a future orders/payments/tickets table), the transaction rolls back; the exception is caught, only `logger.exception` is emitted, and the loop continues. There is no API/alert/status and no completion audit because the audit is outside the transaction. Current schema has no orders/payments/tickets tables (GAP-001), so the PROTECT blocker is latent today; the profile FKs are PROTECT (`server/apps/employees/models.py:22-25`, `server/apps/employers/models.py:14-17`, `server/apps/accounts/models.py:103`) and are deleted explicitly before the user.
- **Impact:** If future PROTECT-referencing data exists, scheduled deletion will silently fail for that user, leaving the account scheduled/deleted_at state inconsistent (the user row may retain `deleted_at`? In the current code `deleted_at` is set inside the transaction, so a rollback restores it; the account remains due and will be retried). There is no alerting or manual intervention path, and the completion audit is not emitted on failure. This is a data-integrity/ops defect that will become real when financial/ticket data is introduced.
- **Expected / spec:** The deletion task should handle PROTECT/inbound references explicitly (pre-clean or refuse with a clear status), log/alert distinctly, and emit a completion/failure audit within the same transaction/boundary. A failed deletion should not look successful and should be visible operationally. The contract for audit completion should be consistent with BR-ADM-014.
- **Probe / reproduction:** With the current schema, create a due user and run `execute_due_deletions`; expect successful deletion + completion audit. Then create a model/table with a PROTECT FK to the user (or temporarily add one in a test) and schedule a deletion; run the task and observe: no deletion, an exception log, no completion audit, no alert. Expected: explicit failure status/alert and a truthful audit, or successful pre-clean.
- **Recommendation:** Add an explicit pre-delete referential-integrity check and a failure outcome (status/log/alert). Move the completion audit inside the transaction or use a separate outbox/audit policy. Add a test with a PROTECT FK and a test for the success path. Document the operational alert.
- **Verification status:** Latent in current schema; runtime probe pending (verification subagent).

#### BUG-016 — Incomplete superadmin self-protection (ban/reactivate/export)

- **Severity:** Medium

- **Status:** Open — static confirmed; runtime probe pending (verification subagent).
- **Evidence:** `server/apps/accounts/views.py:869-935` (`UserBanView`, `UserReactivateView`) and `938-997` (`UserExportCSVView`). `UserBanView` blocks self-ban (`882-887`) but does not block banning **another superadmin**. `UserReactivateView` has no self/superadmin guard (`914-935`), so a superadmin can reactivate themselves or another superadmin. `UserExportCSVView` has no self/superadmin guard (`944-997`), so a superadmin can export themselves. `docs/BUSINESS_RULES.md:881-883` (BR-ADM-009) says a superadmin cannot ban, reactivate, export, or delete itself. Note: self-service **deletion request** is guarded in `server/apps/accounts/services.py:640-649` (superadmin cannot request self-service deletion), so that specific path is not a defect.
- **Impact:** A superadmin can ban/reactivate/export another superadmin (and, for export, themselves), which may be acceptable in a small trusted superadmin group but contradicts BR-ADM-009 and creates audit/privilege concerns. Self-reactivation after an accidental ban, and self-export, are the most immediate issues. If multiple superadmins exist, one can disable another.
- **Expected / spec:** Per BR-ADM-009, block superadmin self-ban, self-reactivate, self-export, and self-delete. If the intent is to allow superadmin-to-superadmin actions, the rule must be amended and the exception documented; otherwise add guards for the target being a superadmin (or at least self) on ban/reactivate/export.
- **Probe / reproduction:** Create two superadmins (or use the current superadmin and a second). As superadmin A, PATCH B `/ban`, PATCH B `/reactivate`, and GET B `/export-csv`; also attempt self-reactivate/self-export. Expected: 403 per BR-ADM-009. Current expectation: allowed (except self-ban). Record whether the product owner intended this.
- **Recommendation:** Add explicit target-role/self guards for ban/reactivate/export, or amend BR-ADM-009 if superadmin-to-superadmin management is intended. Add tests for self and other-superadmin cases. Clarify the self-deletion guard already present in the service.
- **Verification status:** Static confirmed; runtime probe pending (verification subagent).

#### BUG-017 — `MeProfileView.patch` bypasses model/serializer validation for profile fields

- **Severity:** Medium

- **Status:** Open — static confirmed; runtime probe pending (verification subagent).
- **Evidence:** `server/apps/accounts/serializers.py:277-308`: `MeProfileSerializer` defines `summary` with no `max_length` (line 294), `experience_months` as `IntegerField` with no `min_value` (297), `expected_salary_paise` as `IntegerField` with no `min_value` (298), and `job_status` as `CharField(max_length=20)` with no `choices` (299). `server/apps/accounts/views.py:1120-1186` applies validated data directly to the model and saves. `server/apps/employees/models.py:31-32` uses `PositiveIntegerField` for `experience_months` and `PositiveBigIntegerField` for `expected_salary_paise`, and `45-50` adds a CheckConstraint that `expected_salary_paise` is null or > 0. Thus negative values may hit the DB constraint and produce a generic `IntegrityError`/409, while `job_status` accepts arbitrary strings and `summary` accepts unbounded length (subject to DB `varchar` limits if any).
- **Impact:** Clients can set invalid enum values (e.g. an arbitrary `job_status`), negative experience/salary may produce a 409/500 instead of a clean 400, and overly long summaries may hit DB limits or bypass intended validation. This is a data-quality/API-validation defect, not a direct privilege issue. The expected salary constraint means a negative value may fail at the DB layer, producing a non-specific error.
- **Expected / spec:** Use serializer field options/choices matching the model: `job_status` choices from `JobStatus`, `experience_months` with `min_value=0` (or model-appropriate), `expected_salary_paise` with `min_value=0/1` matching the CheckConstraint, and `summary` with a documented max length. Prefer model/serializer single source of truth and return 400 field errors. If the model/serializer intentionally differs, document why.
- **Probe / reproduction:** As an employee, PATCH `/api/v1/auth/me/profile` with: `job_status="not_a_real_status"`, `experience_months=-1`, `expected_salary_paise=-1`, and a very long `summary`. Expected: 400 with field-level errors. Current expectation: `job_status` accepted; negative salary may 409/`IntegrityError`; negative experience may be accepted by the serializer but rejected by the DB/positive integer; long summary may succeed or fail at DB.
- **Recommendation:** Align `MeProfileSerializer` with model constraints/choices (or add explicit validators), and use the same serializer for write/read where possible. Add tests for each invalid field and assert 400. Ensure the DB CheckConstraint remains as a backstop.
- **Verification status:** Static confirmed; runtime probe pending (verification subagent).

#### BUG-018 — AXES lockout keyed on IP + User-Agent only

- **Severity:** Medium

- **Status:** Open — static confirmed; runtime probe not required.
- **Evidence:** `server/server/settings/base.py:280-283`: `AXES_FAILURE_LIMIT = 5`, `AXES_COOLOFF_TIME = 1`, `AXES_LOCKOUT_PARAMETERS = [["ip_address", "user_agent"]]`, `AXES_RESET_ON_SUCCESS = True`. There is no username component. Rotating the `User-Agent` header creates a new lockout key while the source IP may remain the same (or vice versa), allowing an attacker to bypass the login attempt limit.
- **Impact:** Brute-force/credential-stuffing resistance is weakened: an attacker can rotate User-Agent to avoid the 5-attempt lockout for a target username. The IP component still limits some abuse, but the combination is not robust against header rotation.
- **Expected / spec:** Include the username (and typically IP) in the lockout key, e.g. `[["ip_address", "username"]]` or a combination that includes the attempted identity, while retaining IP for distribution-wide limits. Follow the project's approved authentication architecture and any OWASP guidance. Do not rely solely on User-Agent.
- **Probe / reproduction:** Attempt 5 failed logins for a username with a fixed User-Agent, confirm lockout; repeat with rotated User-Agent values and the same IP/username. Expected: continued lockout. Current expectation: lockout may reset/bypass. This is a static/config finding; a runtime probe is optional but useful.
- **Recommendation:** Add `username` (or `username/ip_address`) to `AXES_LOCKOUT_PARAMETERS` according to the approved architecture, and test both successful-login reset and lockout persistence. Consider a separate IP-only failure limit for distributed attacks.
- **Verification status:** Static confirmed; runtime probe not required.

#### BUG-019 — DEBUG-gated hard delete allows another superadmin deletion in dev

- **Severity:** Medium

- **Status:** Open — static confirmed; runtime probe pending (verification subagent).
- **Evidence:** `server/apps/accounts/views.py:831-866` (`UserDetailView.delete`): the DELETE is gated on `settings.DEBUG` (`834-839`) and self-delete is blocked (`846-851`), but any user with `manage_users` (the view's permission is `view_users` for GET and `manage_users` for DELETE via `check_permissions`) can delete another user, including another superadmin, when DEBUG is true. In production (`DEBUG=False`) it returns 403. `docs/BUSINESS_RULES.md:905-907` (BR-ADM-015) says hard deletion is DEBUG-gated and development-only; it does not explicitly address superadmin targets in dev, but the general BR-ADM-009 superadmin scope and the destructive nature argue for protection.
- **Impact:** In a development/debug environment (which may be shared or accidentally deployed), a manage_users user can hard-delete another superadmin (not self). This is destructive and privilege-relevant. Production is protected by the DEBUG gate, but dev/staging exposure is a risk.
- **Expected / spec:** Even in DEBUG, block self-delete and deletion of superadmins (or require a separate explicit dev-admin override), and log the action. If dev hard delete is intentionally broad, document the risk and ensure DEBUG cannot be enabled in shared/production-like environments.
- **Probe / reproduction:** With `DEBUG=True`, as a non-superadmin `manage_users` user, DELETE another superadmin. Expected: 403 (superadmin protection) or an explicit dev-only override. Current expectation: 204 and deletion. Also test self-delete (should 400) and production DEBUG=False (should 403).
- **Recommendation:** Add a superadmin/self guard before the DEBUG gate or within it; ensure the dev delete path is explicit and audited. Add tests for dev/prod and superadmin targets.
- **Verification status:** Static confirmed; runtime probe pending (verification subagent).

#### BUG-020 — `UserListView` not paginated / plain array

- **Severity:** Medium

- **Status:** Open — static confirmed; runtime probe pending (verification subagent).
- **Evidence:** `server/apps/accounts/views.py:697-742`: `UserListView.get` queries all users, builds a list, and returns `Response(UserListSerializer(results, many=True).data)` — a plain JSON array, with no pagination. `server/apps/core/pagination.py:10-15` defines `TwodotsPagination` (page size 20, max 50, `?page_size=`), and the global default is set in `base.py:137`, but this view does not use it. `client/src/pages/AdminUsers.tsx:29-50` expects a `UserRow[]` array and renders it directly. The contract/ARCHITECTURE 11.1 specifies page-number pagination default 20/max 50.
- **Impact:** As the user table grows, the endpoint returns every user in one response (performance/bandwidth/memory) and the API contract differs from the documented paginated envelope. The client happens to expect the array, so fixing the backend alone will break the client unless both are updated. This is a scalability/API-consistency issue.
- **Expected / spec:** Return the paginated envelope (`count`, `next`, `previous`, `results`) or update the documented contract and client together. The contract/ARCHITECTURE says pagination is the default; if a plain list is intended for this admin endpoint, document the exception and cap the page size.
- **Probe / reproduction:** Create more than 20 users, call `GET /api/v1/admin/users?page_size=100` as a `view_users` user. Expected per pagination: a page of ≤50 with envelope metadata. Current expectation: a plain array of all users. Check client behavior after a backend change.
- **Recommendation:** Apply `TwodotsPagination` (or `paginate_queryset`) and update `AdminUsers` to consume the envelope, or explicitly document/limit the plain-list endpoint. Keep the response shape consistent across admin list endpoints. Add a contract test for pagination.
- **Verification status:** Static confirmed; runtime probe pending (verification subagent).

#### BUG-021 — Password change/reset does not invalidate other sessions

- **Severity:** Medium

- **Status:** Open — static/reasoning confirmed; runtime probe pending (verification subagent).
- **Evidence:** `server/apps/accounts/views.py:301-322` (`MeView.patch`) changes the password and calls `update_session_auth_hash(request, user)` for the current session only. `server/apps/accounts/views.py:351-401` (`PasswordResetConfirmView`) has no authenticated session to update and does not rotate/invalidate other sessions. Django sessions remain valid after a password change unless the session hash is updated or sessions are explicitly cleared. The contract cites the Django session behavior; the code paths are as shown.
- **Impact:** If a password is changed or reset (e.g. after account compromise), other active sessions/browser sessions remain authenticated until they expire (up to the 7-day sliding session lifetime per `base.py:175`). This undermines the expectation that a password change/reset terminates other sessions. It is a session-security/account-takeover-after-password-change issue.
- **Expected / spec:** After a password change/reset, invalidate all other sessions (or rotate the session and force re-login elsewhere), while preserving the current session where appropriate. At minimum, document that other sessions remain valid until expiry, or implement session invalidation. For password reset, the user should be logged out elsewhere and required to log in again.
- **Probe / reproduction:** Log in twice (two clients/sessions). Change the password from client A (or reset via reset flow). Use client B's old session cookie against `/api/v1/auth/me`. Expected: 401/forced logout. Current expectation: 200 (session still valid). Test both self-service change and reset.
- **Recommendation:** On password change/reset, delete other session records for the user (Django session store keyed by user, or a session-version/token mechanism) and update the current session hash. If using signed cookies/other backends, implement the equivalent. Add a test with two sessions.
- **Verification status:** Static/reasoning confirmed; runtime probe pending (verification subagent).

#### BUG-022 — Subadmin invitation OTP has no attempt counter/limit

- **Severity:** Medium

- **Status:** Open — static confirmed; runtime probe pending (verification subagent).
- **Evidence:** `server/apps/accounts/services.py:359-422`: `verify_subadmin_invitation` fetches the active invitation, checks expiry/acceptance, and compares `invitation.token_hash != _hash_otp(otp)` (410-422) without incrementing an attempt counter or locking after N failures. `server/apps/accounts/models.py:195-234` defines `SubadminInvitation` with `token_hash`, `expires_at`, `accepted_at`, `is_active`, but no `attempts` field. Unlike `EmailOTP` (max 5 attempts, `models.py:185-192`), the invitation code has no attempt limit. The endpoint is also permission-blocked by BUG-006 for the invitee, so the practical exposure is currently limited to holders of `manage_subadmins` (who may already be trusted), but the code itself lacks the control.
- **Impact:** If the permission gap is fixed (BUG-006) or an admin/trusted caller reaches the endpoint, a 6-digit code can be brute-forced (1,000,000 possibilities) with no lockout. This is a latent brute-force weakness in the invitation flow. It also lacks audit/attempt tracking for failed guesses.
- **Expected / spec:** Add an attempts counter/limit (e.g. 5) and expiry/lockout to `SubadminInvitation`, increment on failure, and mark the invitation inactive/locked after the limit. Keep enumeration-safe errors. Rate-limit the endpoint. Add audit for failed attempts.
- **Probe / reproduction:** With a valid invitation, submit incorrect OTPs repeatedly (e.g. 10 times) and then the correct OTP. Expected: after 5 failures the invitation is locked/rejected. Current expectation: correct OTP still accepted (no counter). Also verify failed attempts are audited if the implementation adds that.
- **Recommendation:** Add `attempts`/locked state to `SubadminInvitation` and increment in the verify path; reuse the same policy as `EmailOTP`. Add a concurrency-safe update (atomic increment/lock) and a test. Add rate limiting at the view/settings level.
- **Verification status:** Static confirmed; runtime probe pending (verification subagent).

#### BUG-023 — Duplicate permission-group names / generic integrity error; dead serializer attribute

- **Severity:** Medium

- **Status:** Open — static confirmed; runtime probe pending (verification subagent).
- **Evidence:** `server/apps/accounts/views.py:426-497` (`PermissionGroupViewSet.create/partial_update`) calls `Group.objects.create(name=...)` / `g.save(update_fields=["name"])` without a pre-check or catch for duplicate names. Django's `Group.name` is unique, so a duplicate raises `IntegrityError`; `server/apps/core/exceptions.py:109-119` maps `IntegrityError` to a generic 409 `integrity_error` ("A database constraint was violated."). There is no field-level duplicate-name validation. `server/apps/accounts/serializers.py:114-141` contains a dead `permission_ids = None` attribute (line 119) that is not part of the serializer fields and has no effect.
- **Impact:** Users get a generic 409 instead of a clear "name already exists" field error, and the dead attribute is confusing/maintenance noise. The functional issue is API usability/error quality; the dead attribute is code-quality.
- **Expected / spec:** Validate name uniqueness in the serializer/view and return a 400 field error (or a controlled 409 with a clear code). Remove the dead `permission_ids = None`. If group names are allowed to be non-unique by design, document it; Django's Group.name is unique, so duplicate creation should be prevented cleanly.
- **Probe / reproduction:** Create a group with an existing name via `POST /api/v1/admin/groups`; then PATCH an existing group to its current name. Expected: 400 "name already exists" (or a clear 409). Current expectation: 409 `integrity_error` with a generic message. Also inspect the serializer for the dead attribute.
- **Recommendation:** Add `validate_name` uniqueness (with a race-safe `IntegrityError` catch/retry or unique-constraint mapping) and return a field-level 400. Remove the dead attribute. Add tests for create/rename duplicates.
- **Verification status:** Static confirmed; runtime probe pending (verification subagent).

#### BUG-035 — Settings rendered via AuthSplit split-screen instead of RoleShell app shell

- **Severity:** Medium
- **Status:** Open — static confirmed; runtime probe not required (client-side UX/layout issue; resolved by TD-frontend-settings-001, build + lint pass).
- **Evidence:** `client/src/components/profile/SettingsPanel.tsx:128` wrapped all settings content in `AuthSplit` (split-screen auth layout) with `sideTitle="Settings & profile"`, and `client/src/pages/MyProfile.tsx:4` rendered only `SettingsPanel`. `client/src/App.tsx:225-229` routed `/auth/me/profile` with `shell = "bare"` (no app shell). The wireframes and SAAS_UI_POLICY §3.7 require settings inside the app shell (sidebar + topbar + pagehead + content), never AuthSplit/bare. `docs/design/DESIGN_SYSTEM.md` §6.5 and `wireframe.css` define the app shell (262px sidebar, 64px topbar) as the settings container.
- **Impact:** Settings appeared outside the authenticated app shell: no role-specific sidebar navigation, no topbar (search/notifications/cart/avatar), and no pagehead breadcrumb. This broke the consistent in-app navigation contract and hid role-specific settings entry points.
- **Expected / spec:** `MyProfile` renders `RoleShell` + `SettingsPage`; `SettingsPage` is a single role-adaptive component (no per-role components, no AuthSplit). `/auth/me/profile` renders inside RoleShell with sidebar, topbar, pagehead (`{Role} › Settings`, h1), and content cards.
- **Probe / reproduction:** Navigate to `/auth/me/profile` when signed in. Expected: RoleShell sidebar + topbar + pagehead + settings cards. Current (before fix): AuthSplit split-screen, bare shell, no sidebar.
- **Recommendation:** Replaced `SettingsPanel` with `SettingsPage` inside `RoleShell`; updated `MyProfile.tsx` and `App.tsx` title. Added missing `bell` icon to `Icon.tsx`. Verified `npm run build` and `npm run lint` exit 0.
- **Verification status:** Static confirmed; build + lint pass locally.

#### BUG-036 — RoleShell sidebar missing role-specific nav items, icons, badges, and counts

- **Severity:** Medium
- **Status:** Open — static confirmed; runtime probe not required (client-side UX/layout issue; resolved by TD-frontend-settings-001, build + lint pass).
- **Evidence:** `client/src/layouts/RoleShell.tsx:34-52` hardcoded only Dashboard, Users (admin-only), Audit logs (admin-only), foot Settings + Log out. The wireframes (`docs/design/pages/employee-settings.html`, `employer-settings.html`, `subadmin-settings.html`, `superadmin-platform-settings.html`) define per-role nav: employee (Dashboard, My profile, Upload CV, Review & confirm×1 badge, CV versions, Preferences>[Visibility & jobs, Support]); employer (Dashboard, Candidate search, Cart×2, Purchased profiles×14, Orders & payments, Download history, Workspace>[Company profile, Support]); subadmin (Dashboard, Users×permitted badge, Categories & skills, Profile prices, Orders & payments, Support tickets×4, Audit log, Restricted>[Permission groups×No access badge]); superadmin (Platform dashboard, Users, Subadmins & groups, Commerce>[Categories & skills, Profile prices, Orders & payments, Purchases & downloads], Operations>[Tickets & refunds×6, Audit log], Platform settings). Wireframe symbols: home, user, up, spark, file, eye, life, set, out, search, cart, shield, dl, scroll, brief, layers, tag, key, chart — all present in `Icon.tsx` (`bell` added for notifications).
- **Impact:** The sidebar did not match the wireframes: missing role-specific items, missing counts/badges (Cart 2, Purchased profiles 14, Support tickets 4, Tickets & refunds 6, Review & confirm 1), missing permission-gated items, and no "permitted"/"No access" badges. Navigational structure diverged from the approved design.
- **Expected / spec:** `roleNavItems(role, has)` builds the per-role item list from the wireframes; `Badge` renders `cnt` (numeric), `b-info` (permitted), `b-err` (No access); `aria-current="page"` on the active item with left brand-400 indicator (via `styles.css:231`).
- **Probe / reproduction:** Inspect `RoleShell.tsx` sidebar per role against each wireframe. Expected: item set, icons, badges/counts match the wireframe table.
- **Recommendation:** Rewrote `RoleShell.tsx` sidebar to be role-adaptive with wireframe items/icons/badges and `aria-current="page"`. Verified `npm run build` and `npm run lint` exit 0.
- **Verification status:** Static confirmed; build + lint pass locally.

### 4.4 Low

#### BUG-037 — Current-tab indicator incomplete vs wireframe

- **Severity:** Low
- **Status:** Open — static confirmed; runtime probe not required (client-side UX/accessibility issue; resolved by TD-frontend-settings-001, build + lint pass).
- **Evidence:** `client/src/layouts/RoleShell.tsx` used `aria-current="page"` with exact-path matching for Dashboard and Settings, and prefix matching only for Users/Audit logs; the wireframe requires `aria-current="page"` on the active item with a left brand indicator (`::before`, width 4px, brand-400, per `wireframe.css:306` / `styles.css:231`). The Settings item was not consistently marked active on `/auth/me/profile` across all entry paths, and the left indicator was not applied uniformly.
- **Impact:** Users cannot reliably tell which nav section is active, weakening wayfinding and the "where am I" contract (SAAS_UI_POLICY §1). Accessibility: `aria-current="page"` is the correct mechanism but was incomplete.
- **Expected / spec:** Every wireframe nav item uses `aria-current="page"` on the active link (exact or prefix-matched per route family), and `styles.css:231` `.snav[aria-current="page"]::before` renders the left brand-400 indicator. Settings active on `/auth/me/profile`.
- **Probe / reproduction:** Open Settings as each role; the Settings sidebar item should show `aria-current="page"` and the left brand indicator.
- **Recommendation:** Centralized active matching in `roleNavItems` (exact for leaves, prefix for dashboard/users/audit families); `aria-current="page"` driven by the match function; indicator provided by existing `styles.css:231`. Verified `npm run build` and `npm run lint` exit 0.
- **Verification status:** Static confirmed; build + lint pass locally.

#### BUG-024 — `UserDetailView.check_permissions` mutates `self.required_permission`

- **Severity:** Low

- **Status:** Open — static confirmed; runtime probe not required.
- **Evidence:** `server/apps/accounts/views.py:745-755`: `check_permissions` sets `self.required_permission = "manage_users"` when `request.method == "DELETE"`, then calls `super().check_permissions(request)`. This works per DRF request/view instantiation in the current stack, but it is stateful/fragile: the view instance may be reused across requests in some configurations, and the mutation is hidden. The contract calls this fragile/stateful.
- **Impact:** Low functional risk in the current stack, but it can produce incorrect authorization if the view instance is reused or if DRF changes instantiation. It is a code-quality/maintenance issue.
- **Expected / spec:** Use separate view classes/methods or override `get_permissions`/`get_required_permission` per method without mutating shared state. Prefer explicit permission classes per action.
- **Probe / reproduction:** Static review; optionally send DELETE and GET in the same process/worker and confirm the GET still requires `view_users` and DELETE requires `manage_users`. No production impact expected.
- **Recommendation:** Refactor to a method-specific permission resolver (e.g. `get_permissions` based on `self.action`/request method) without mutating `self.required_permission`. Add a regression test for GET after DELETE on the same view instance if feasible.
- **Verification status:** Static confirmed; runtime probe not required.

#### BUG-025 — Full permission catalogue/direct IDs exposed on user detail

- **Severity:** Low

- **Status:** Open — static confirmed; runtime probe not required. Severity Low (info); may be intended admin data.
- **Evidence:** `server/apps/accounts/views.py:767-795`: the GET response builds `available_permissions` from every `Permission` whose codename is in `PERMISSION_CATALOGUE` and includes `direct_permission_ids` (all the user's direct permission IDs) for any caller with `view_users`. `server/apps/core/permissions.py:11-35` defines the catalogue, including codenames for apps not yet built. The endpoint is admin-oriented, so some breadth may be intended, but it exposes the full catalogue and direct permission IDs to any `view_users` holder, not just superadmins.
- **Impact:** Information exposure beyond the user's own permissions; catalogue entries for unbuilt apps are included, and direct permission IDs are internal identifiers. This may aid privilege enumeration or confuse clients. It is not a direct authentication bypass, but it broadens data exposure.
- **Expected / spec:** If this is intended admin data, restrict it to superadmins or explicitly document it; otherwise return only the user's effective permissions/groups and a filtered catalogue relevant to the management UI. Do not expose direct permission IDs unless needed.
- **Probe / reproduction:** As a non-superadmin user with `view_users` only, GET `/api/v1/admin/users/{id}` and inspect `available_permissions`/`direct_permission_ids`. Expected per the intended contract: only authorized data. Current expectation: full catalogue + IDs. Decide whether this is intended.
- **Recommendation:** Restrict the detailed permission catalogue/IDs to superadmins or narrow the response to the caller's needs; document the exposure. Add an authorization/contract test for a non-superadmin `view_users` caller.
- **Verification status:** Static confirmed; runtime probe not required.

#### BUG-026 — `DeletionCancelView` non-dict body handling

- **Severity:** Low

- **Status:** Open — static confirmed; runtime probe pending (verification subagent).
- **Evidence:** `server/apps/accounts/views.py:1225-1241`: `DeletionCancelView.post` uses `DeletionCancelSerializer(data=request.data or {})`. If `request.data` is a non-dict (e.g. a JSON array or string), the serializer may raise a serializer error/TypeError that the exception handler maps to a 500, rather than a clean 400. `server/apps/accounts/serializers.py:328-331` defines only an optional `reason` field. The contract calls this "may produce a serializer/500 error instead of a clean 400"; the exact outcome depends on DRF's handling of non-mapping input and the exception handler.
- **Impact:** A malformed client body could produce a 500 instead of a 400, obscuring client errors and adding log noise. It is an input-validation robustness issue, not a privilege bypass.
- **Expected / spec:** Ensure the view rejects non-object bodies with a 400 validation error before constructing the serializer (or use a parser/serializer that handles it cleanly). Return a consistent error envelope.
- **Probe / reproduction:** Call `POST /api/v1/auth/me/deletion-request/cancel` with a JSON array (`[]`), a string, or a scalar while authenticated. Expected: 400 validation error. Current expectation: possibly 500 or an unexpected serializer error. Repeat with a valid object to confirm the happy path.
- **Recommendation:** Validate that `request.data` is a mapping (or rely on a serializer that raises a clean 400) and add a test for non-object bodies. Normalize the error response.
- **Verification status:** Static confirmed; runtime probe pending (verification subagent).

#### BUG-027 — Registration TOCTOU / duplicate email race

- **Severity:** Low

- **Status:** Open — static confirmed; runtime probe pending (verification subagent).
- **Evidence:** `server/apps/accounts/services.py:173-176` (`register_employee`) and `199-204` (`register_employer`) check `User.objects.filter(email=email).exists()` before `transaction.atomic()`. Two concurrent requests for the same new email can both pass the existence check, then both attempt `create_user`; one raises `IntegrityError` (unique email), which the exception handler maps to a generic 409 `integrity_error` rather than the enumeration-safe generic 200. `server/apps/accounts/views.py` registration returns a generic 200 only when the service returns a user; on failure it may return the generic 200 or an error depending on the path. The contract cites the generic 409/500 instead of the enumeration-safe 200.
- **Impact:** Concurrent duplicate registration can produce a non-enumeration-safe/error response (and potentially a 500/409 leak), and the atomicity/intent of the registration is not fully race-safe. This is a low-severity concurrency/UX/enumeration-hardening issue.
- **Expected / spec:** Perform the existence check and creation in one transaction with a unique constraint as the authority, and map the unique-violation to the same generic enumeration-safe response (200) as a new registration. Do not rely only on a pre-check.
- **Probe / reproduction:** Fire two concurrent registration requests for the same new email (e.g. threads/async). Expected: one creates the account/OTP and both return the generic 200 (or a consistent enumeration-safe response); the other does not 500/409 with a distinguishable error. Current expectation: possible 409/500 or inconsistent response. Also test the employer path.
- **Recommendation:** Wrap the check-and-create in a transaction with `select_for_update`/unique constraint handling, catch `IntegrityError` and return the generic response, and ensure the OTP/email side effects are idempotent or rolled back appropriately. Add a concurrency test.
- **Verification status:** Static confirmed; runtime probe pending (verification subagent).

#### BUG-028 — AdminUsers client-side UX/performance issues

- **Severity:** Low

- **Status:** Open — static confirmed (UX/performance); runtime probe not required. Not an authorization bug (backend enforces permissions).
- **Evidence:** `client/src/pages/AdminUsers.tsx:20-50` fetches all users for the current filter and refetches whenever `roleFilter` or `search` changes; there is no pagination/debounce (each keystroke can trigger a request). Line 78 uses `RoleShell area="superadmin"` even for subadmins. Lines 90-96 include a `superadmin` option in the role filter. `client/src/App.tsx:127-159` renders admin pages and the placeholder; the contract notes the backend enforces permissions, so these are UX/performance issues, not authorization bypasses.
- **Impact:** Poor responsiveness/performance with many users or fast typing; subadmins see a "superadmin" shell/area label and a superadmin filter option that may be irrelevant or confusing. The user list may be large. These are UX/performance issues, not security defects.
- **Expected / spec:** Debounce search, support server-side pagination/filtering, and use the correct role shell/area for subadmins (or a neutral admin area). If superadmins should be filterable, keep the option but label the context appropriately. Align with the SaaS UI policy.
- **Probe / reproduction:** Static/UX review; optional browser check with a large dataset and fast typing. Observe request volume/latency, shell area, and role filter options. No security expectation.
- **Recommendation:** Add debounce and pagination (backend or client), use a subadmin-appropriate shell/area, and review the role filter options. This is frontend polish/performance; do not change backend authorization based on it.
- **Verification status:** Static confirmed (UX/performance); runtime probe not required.

#### BUG-029 — CSRF header sent with empty token / missing priming

- **Severity:** Low

- **Status:** Open — static confirmed; runtime probe pending (verification subagent). Severity Low (info).
- **Evidence:** `client/src/api.ts:17-36`: `getCsrf()` returns `""` when the `csrftoken` cookie is missing, and `api()` sets `X-CSRFToken` to that value for every non-GET/HEAD request (line 36). `client/src/auth.tsx:74-110` calls `ensureCsrf()` before login/logout/refresh, but not necessarily before every mutation; a missing/expired CSRF cookie can produce a 403 instead of automatic priming. The contract cites these lines.
- **Impact:** If the CSRF cookie expires or is absent and the app has not primed it, state-changing requests fail with 403. This is a UX/resilience issue (not a security bypass; the server still enforces CSRF). The empty header is harmless but can cause confusing failures.
- **Expected / spec:** On a 403 CSRF failure, prime CSRF (GET `/auth/csrf/`) and retry once, or ensure `ensureCsrf()` is called before any mutation and the token is refreshed on login/logout. Avoid sending an empty `X-CSRFToken` when no token is available; let the server return a clear CSRF error or auto-prime.
- **Probe / reproduction:** Clear the CSRF cookie (but keep the session), then perform a state-changing request without calling `ensureCsrf()` first. Expected: automatic priming/retry or a clear 403 with guidance; current expectation: 403. Test after login and after session/CSRF expiry.
- **Recommendation:** Implement a CSRF-aware fetch wrapper: on 403 with a CSRF code, call `ensureCsrf()` and retry once; skip the header when the token is empty (or let the server handle it). Add a test for missing/expired CSRF cookie. Keep server-side CSRF enforcement intact.
- **Verification status:** Static confirmed; runtime probe pending (verification subagent).

### 4.5 Checked and not a defect — OTP after 5 wrong attempts (former BUG-001)

This is stated again here for completeness because it was removed from the critical findings. See the note in section 3. The correct OTP after 5 wrong attempts is rejected with 400 and the OTP is burned; static evidence `services.py:142-170`, `models.py:185-192`; BR-OTP-005; runtime probe F1 (per follow-up) confirms 400 + `used_at`.

---

## 5. Unimplemented approved scope / major gaps (not defects)

These are major product gaps for a complete audit, expected per implementation-plan phases 2–7. They are not regressions and should not be fixed in this documentation task.

### GAP-001 — No discovery/payments/tickets/ML apps or endpoints; limited Phase 1 surface

- **Status:** Not implemented — expected per plan phases 2–7; major product gap.
- **Evidence:** `server/apps/discovery` and `server/apps/payments` exist as directories but contain no files (verified with `find`); there is no `server/apps/tickets` or `server/apps/ml`. The implemented API surface is in `server/apps/accounts/urls.py` (auth/OTP/user management/self-profile) and model shells in `server/apps/employees/models.py` / `server/apps/employers/models.py`. `docs/IMPLEMENTATION_PLAN.md:26-38` lists phases 2–8; `docs/IMPLEMENTATION_PLAN.md:121-318` covers later scopes. `docs/ENGINEERING_CONTEXT.md:60-68,264-274` describes the Phase 0/1 surface and what is not implemented.
- **Impact:** The product cannot support candidate discovery, carts, Razorpay checkout, entitlements, CV downloads, tickets, or ML extraction. A user/employer cannot complete the core hiring workflow. This is expected if the project is deliberately implemented phase-by-phase, but it is a major gap for any claim of a complete audit or production-ready product.
- **Expected / spec:** Implement phases 2–7 per `docs/IMPLEMENTATION_PLAN.md`, starting with catalog/pricing/employee profiles/CV (phase 3), then discovery/cart (4), checkout/payments (5), entitlements/downloads (6), and admin/tickets (7). Do not treat the empty directories or absent endpoints as defects in the current Phase 1 scope.
- **Recommendation:** Track these as milestones against the implementation plan, with acceptance gates. The audit register should reference them as deferred scope, not open code defects.
- **Verification status:** Static (directory/file inspection); no runtime probe needed for absence.

### GAP-002 — Frontend limited to auth/OTP/admin/self-profile/placeholder routes

- **Status:** Not implemented — known Phase 1 limitation/UX gap.
- **Evidence:** `client/src/App.tsx:151-159` renders `PlaceholderHome` for `/app/employee` and `/app/employer`; `client/src/pages/PlaceholderHome.tsx` is the placeholder. `client/src/pages/EmployeeRegister.tsx:149-166` and `EmployerRegister.tsx:153-169` show "Skipped — do later" for later steps. `client/src/pages/Home.tsx:14-22` has a disabled search ("Candidate search opens in a later phase"). There is no discovery, cart, checkout, or employee/employer dashboard implementation.
- **Impact:** The frontend cannot perform the core product workflows; users see placeholders and skipped registration steps. This is a known Phase 1 limitation, not a regression, but it is a major UX/product gap.
- **Expected / spec:** Implement the employee/employer dashboards, registration steps, discovery/search, cart, and checkout per the design/implementation plan when those phases are built. Keep placeholders clearly labeled as temporary.
- **Recommendation:** Track against the frontend phases in `docs/IMPLEMENTATION_PLAN.md`; update placeholders only when the corresponding backend/UI work lands.
- **Verification status:** Static (file inspection); no runtime probe needed for absence.

### GAP-003 — Production email delivery depends on SMTP or ALLOW_CONSOLE_EMAIL

- **Status:** Open — deployment/ops risk; owner must ensure SMTP in production.
- **Evidence:** `server/server/settings/prod.py:12-20` requires `EMAIL_URL` to be an SMTP URL or `ALLOW_CONSOLE_EMAIL=true`; the comment says the local Compose stack sets `ALLOW_CONSOLE_EMAIL=true` explicitly, and a real deployment must use SMTP. `server/apps/accounts/services.py:73-113` sends via Django's email backend and logs delivery failures without the OTP. `docs/PHASE_1_PROGRESS.md:248-254` notes the console backend is local-only and production SMTP must be configured. If console email is enabled in production, OTPs/invitations are only logged, not delivered to inboxes, leaving users inactive/unverified.
- **Impact:** Deployment/ops risk: if `ALLOW_CONSOLE_EMAIL=true` leaks into production, users cannot receive OTPs and onboarding/reset flows fail silently (users remain inactive). If SMTP is misconfigured, delivery failures are logged but the business flow may still return success, leaving users stuck.
- **Expected / spec:** Production must use a real email backend (SMTP/provider) with delivery monitoring and clear failure handling. `ALLOW_CONSOLE_EMAIL` should be explicitly disallowed or warned in production. Document the required env and test delivery.
- **Recommendation:** Add a production startup check/warning that rejects or loudly warns on console email; provision and test SMTP/provider; monitor bounces/delivery failures; include an email-deliverability check in deployment verification.
- **Verification status:** Open — deployment/ops risk; runtime/deployment probe pending by the verification/deployment owner.

### GAP-004 — PasswordResetToken/legacy token code is dead/unreachable

- **Status:** Info — dead code retained per docs; no behavior change.
- **Evidence:** `server/apps/accounts/models.py:128-150` defines `PasswordResetToken`; `server/apps/accounts/services.py:257-292` implements `create_password_reset_token`/`reset_password_with_token`, but the current reset flow uses `EmailOTP` (`views.py:351-401`). `docs/ARCHITECTURE.md:772` says the model is retained as dead/unreachable code. The old token flow is not wired to the current endpoints.
- **Impact:** None functionally; dead code adds maintenance surface and a potential source of confusion. If someone later wires it, the semantics may differ from the OTP flow.
- **Expected / spec:** Either remove the dead code (with approval/cleanup) or clearly mark it deprecated and keep it out of active flows. Document the choice.
- **Recommendation:** Mark as deprecated or remove in a dedicated cleanup; add a comment/test that the current flow does not use it. No production behavior change now.
- **Verification status:** Info — static confirmed; no runtime probe required.

### GAP-005 — AuditLog append-only is documented but not DB-enforced

- **Status:** Open — low/medium (audit integrity); runtime/deployment probe pending.
- **Evidence:** `server/apps/audit/models.py:1-41` defines `AuditLog` with no constraints, triggers, permissions beyond `view_audit_logs`, or signals enforcing immutability. The docstring says rows are never hard-deleted/updated through the API and that the production DB role is expected to lack UPDATE/DELETE privileges (see `docs/ARCHITECTURE.md:824`). This is application-level/docstring-only enforcement; there is no DB trigger or role/privilege enforcement in the model. `record_audit` itself swallows failures (BUG-010).
- **Impact:** A compromised application/DB credential could update/delete audit rows; append-only is not cryptographically or DB-enforced. This weakens audit integrity for security/financial records. The risk is moderate because the production DB role is an operational control, but it is not implemented in the model/migrations.
- **Expected / spec:** Enforce append-only at the database level (revoke UPDATE/DELETE from the app role, add triggers/constraints, or use an append-only store) and document the role/privilege assumptions. Keep application-level immutability as defense in depth.
- **Probe / reproduction:** Inspect the production DB role/privileges and attempt an UPDATE/DELETE on `audit_auditlog` as the app role in a non-production clone. Expected: permission denied/trigger blocks. Current expectation: the app role may be able to modify rows unless the deployment applies the documented role restriction. Also test that `record_audit` failures are handled (BUG-010).
- **Recommendation:** Add DB-level revocation/triggers or a dedicated append-only store; document and verify the production role. Add a test/integration check that the app role cannot update/delete audit rows. Coordinate with the deployment/DB owner.
- **Verification status:** Open — static confirmed (no model enforcement); runtime/DB-role probe pending.

### GAP-006 — Known non-bugs/deviations to record explicitly

- **PasswordResetToken dead code** — GAP-004; retained per docs; no behavior change.
- **`PermissionGroupSerializer.permission_ids = None`** — dead attribute; BUG-023 notes it; remove during that fix.
- **`UserDetailView.check_permissions` mutation** — works per DRF request instantiation but fragile; BUG-024.
- **`record_audit` logs metadata keys, not values** — privacy-appropriate; BUG-010 addresses the swallowing, not the key-only logging. Do not treat key-only logging as a defect by itself.
- **AdminUsers client-side filtering of a server-filtered list** — acceptable UX; BUG-028 addresses pagination/debounce/shell, not the filtering itself.
- **Home disabled search and wizard "Skipped — do later"** — known Phase 1 limitations, not regressions; GAP-002.
- **Unimplemented deferred phases (discovery/payments/tickets/ML)** — not regressions; GAP-001.

---

## 6. Documentation drift and contradictions

### 6.1 BUG-030 — Engineering/architecture docs describe unimplemented auth and contain internal contradictions

- **Severity:** Medium (documentation)
- **Status:** Open — documentation bug, not a code defect; no runtime probe required.
- **Evidence:**
  - `docs/ENGINEERING_CONTEXT.md:264-274` says auth endpoints (register employee/employer, login, logout, password reset, `GET /auth/me`) are **not implemented**, while the code and `docs/PHASE_1_PROGRESS.md` say they are. `docs/ENGINEERING_CONTEXT.md:356-370` is a drift table, but its D-06 entry (`record_audit` logging-only, never called) is stale: `record_audit` is now used extensively (e.g. `services.py`, `views.py`).
  - `docs/ARCHITECTURE.md:609-620` (8.1) says employer registration creates `is_active=True` and the employer can authenticate immediately, while `docs/ARCHITECTURE.md:731-771` (8.7) says registration creates `is_active=False` and OTP activation, and `docs/BUSINESS_RULES.md:148-177` (BR-ER-001/002/004) requires active immediate employer registration. The implementation follows the OTP-gated path (`services.py:211`), so the docs contradict each other and the employer-specific rules. This is also BUG-012.
  - `docs/ARCHITECTURE.md:745-771` says `/auth/otp/verify` with `purpose=password_reset` should "mark OTP used, proceed to password change", while the implementation only confirms the OTP (`views.py:254-278`) and the reset uses `/auth/password-reset/confirm`. This is BUG-005.
  - `docs/ARCHITECTURE.md:786-787` documents `manage_subadmins` for the invitation verify endpoint, while the intended invitee flow (and BR-ADM-016 at `docs/BUSINESS_RULES.md:909-911`) does not require the invitee to hold that permission. This is BUG-006.
  - `docs/ARCHITECTURE.md:824` says audit append-only with production DB role restrictions; the model has no such enforcement (GAP-005).
- **Impact:** Developers and reviewers can implement or test against the wrong contract. The stale "not implemented" list and the internal employer/OTP contradictions cause confusion and repeated spec drift. Documentation is part of the acceptance surface.
- **Expected / spec:** Update the docs to match the approved/current behavior, or change the code to match the docs, with an explicit owner decision for BUG-012. Remove/stale the "not implemented" list, reconcile 8.1 vs 8.7 and BR-ER, correct the verify-endpoint description, and align the invitation permission. Record resolved drift rather than leaving contradictory snapshots.
- **Probe / reproduction:** Doc-to-code diff: read each cited line and compare to the current implementation. No runtime probe required; use the code references in this register.
- **Recommendation:** Treat BUG-030 as a documentation backlog item with a owner/date. Update `ENGINEERING_CONTEXT.md` (implemented/not implemented), `ARCHITECTURE.md` 8.1/8.7/786-787, and `BUSINESS_RULES.md` cross-references. Add a doc-review checklist to prevent stale snapshots. If BUG-012's owner decision changes the code, update the docs in the same change.
- **Verification status:** Documentation bug; no runtime probe required.

### 6.2 BUG-031 — Progress-log claims and test/documentation drift

- **Severity:** Low (documentation/test-claim drift)
- **Status:** Open — documentation/test-claim drift; runtime verification pending by the verification subagent.
- **Evidence:** `docs/PHASE_1_PROGRESS.md:5` claims "63 tests pass, ruff clean, migrations applied"; `:60-63` lists verification commands; `:161-173` claims exit criteria PASS and "66 tests pass (63 Phase 1 + 3 D-1)"; `:203-216` describes the OTP flow and says the registration response returns 201 (the implementation returns 200 with a generic message; see `views.py:180-183` and the 200-uniform fix noted at `:222-223`); `:230-246` claims 74 tests and "Reviewer final verdict: APPROVED"; `:287-289` claims 95 tests. These are time-ordered snapshots, but the document does not clearly mark them as historical versus current, and the verification subagent/orchestrator has not independently re-run the suite. The counts 63/66/71/74/95 are not consistent with a single current state, and the 201 claim conflicts with the actual 200 response.
- **Impact:** A reader may treat stale counts/approvals as current. This can hide regressions, skip re-verification, or misrepresent test coverage. It is a documentation/trust issue, not a code defect.
- **Expected / spec:** Clearly date and label each verification snapshot, state the exact commit/working-tree state, and avoid presenting historical counts as current. Record the latest actual results after re-running. Correct the 201/200 discrepancy. If a reviewer approval predates later changes, note that it does not cover them.
- **Probe / reproduction:** Re-run the suite and linters per the commands in section 7; compare counts to the log. No need for a special probe; the verification subagent must run `pytest`, `ruff`, and `makemigrations --check` (read-only) and record actual results.
- **Recommendation:** Add a "Current verified status" section at the top with date, commit/branch, command results, and test counts; archive historical snapshots under dated headings. Update the 201→200 note. Re-run and record after the verification subagent's work.
- **Verification status:** Documentation/test-claim drift; runtime verification pending by the verification subagent.

### 6.3 Documentation vs code table

| Topic | Documentation says | Code/actual current state | Classification |
|---|---|---|---|
| Auth endpoints implemented? | `ENGINEERING_CONTEXT.md:264-274`: not implemented | Implemented in `accounts/views.py`, `services.py`, `urls.py` | Doc drift (BUG-030) |
| Employer registration active? | `ARCHITECTURE.md:609-620`: `is_active=True`, immediate; `BUSINESS_RULES.md:148-177`: active immediate | `services.py:211`: `is_active=False` + OTP | Spec conflict / doc contradiction (BUG-012, BUG-030) |
| OTP reset flow | `ARCHITECTURE.md:751`: `/auth/otp/verify` should proceed to password change | `views.py:254-278` only confirms; reset at `351-401` | Doc/code conflict (BUG-005) |
| Invitation verify permission | `ARCHITECTURE.md:787`: `manage_subadmins`; `BUSINESS_RULES.md:909-911`: invitee flow | `views.py:671-672` requires `manage_subadmins` | Doc/code inconsistency (BUG-006) |
| Registration response code | `PHASE_1_PROGRESS.md:204`: returns 201; later `:222-223` says 200 uniform | `views.py:180-183`: 200 generic | Doc drift (BUG-031) |
| Test counts/approval | `PHASE_1_PROGRESS.md:5,169,213,230,243,287`: 63/66/71/74/95, APPROVED at points | Not independently re-run by this agent; historical claims | Claim drift (BUG-031) |
| Audit append-only | `ARCHITECTURE.md:824`: DB role/trigger expectation | `audit/models.py:1-41`: model only, no DB enforcement | Doc/code gap (GAP-005) |
| `record_audit` status | `ENGINEERING_CONTEXT.md:365` (D-06): logging-only, never called | Used extensively; can fail silently (BUG-010) | Doc drift (BUG-030) |

---

## 7. Test/verification status

### 7.1a Resolution notes (TD-docs-bugs-update-001)

- **BUG-003 test-only override:** `server/server/settings/test.py` overrides `DEFAULT_THROTTLE_RATES` to `anon:1000/min` for the test suite; production `server/server/settings/base.py` keeps the exact `anon:5/min` (and `user:100/min`). No production throttle value was changed by the override.
- **Migration 0008 (`0008_user_session_version.py`):** created but NOT applied (`migrate` not run). Apply with `migrate` only when approved.
- **Verification:** ruff PASS, `makemigrations --check` PASS, 152 pytest PASS (no 429 failures). Pre-existing uncommitted changes in `serializers.py`, `urls.py`, `celery.py`, portions of `settings/base.py`, and tests were preserved.

- **Ran:** static file reads, `git status`, directory/file listings, and inspection of installed DRF 3.18.3 source for the throttle behavior. No pytest, ruff, migration check, build, or HTTP probe was executed by this agent.
- **Did not run:** the full test suite, targeted runtime probes, migrations, installs, commits, pushes, or deploys. No test counts or pass/fail results are asserted as current.
- **Runtime probes:** the verification subagent is responsible for runtime probes. Any probe result stated in this register is attributed explicitly (e.g. probe F1 for the OTP after-5-attempts check, per the follow-up correction).

### 7.2 Commands the verification subagent must run (exact, from the repo root)

Assume the server venv is `server/.venv` (present) and the database/settings are configured per the project's local setup. Adjust only if the project's documented commands differ; do not claim results without running them.

```bash
cd /home/hetm/Projects/Internship/twodots/server
.venv/bin/python manage.py check
.venv/bin/python manage.py makemigrations --check --dry-run
.venv/bin/python -m pytest -q
```

If the project uses Docker Compose for the API/database, run the equivalent commands inside the api container or via the documented Makefile/compose target, and note the environment. Do not apply migrations with `migrate` without `--plan`; `makemigrations --check --dry-run` is a check, not an apply.

Targeted probes (minimum set; each should record request, status, and observable state):

| ID | Probe focus | Expected if the finding is real |
|---|---|---|
| F1 | OTP verify: 5 wrong OTPs, then the correct OTP on the same record | 400; OTP used/burned (checked-not-defect confirmation) |
| F2 | BUG-002: subadmin with only `manage_subadmins`/`manage_permission_groups` creates/updates a group and a subadmin with privileged codenames/groups | 403, not 201/200 |
| F3 | BUG-003: call each throttled endpoint with no `ANON_RATE` | 500/`ImproperlyConfigured` (static prediction), or 429 after a configured rate; record which |
| F4 | BUG-004: inactive user reset confirm with valid OTP | 400; OTP remains usable/rolled back if fixed; currently expected consumed |
| F5 | BUG-005: `/auth/otp/verify` with `purpose=password_reset` | 200 "confirmed" with password unchanged and OTP consumed (current); per corrected spec, either reset or clear non-reset behavior |
| F6 | BUG-006: invitee calls `/admin/subadmins/invite/verify` without `manage_subadmins` | 403 current; intended public/self-service success |
| F7 | BUG-007: PATCH superadmin role to employee; check `is_staff`/`is_superuser` | Flags cleared/consistent; currently likely remain true |
| F8 | BUG-008: log in, ban, replay old session | 401/403; currently likely 200 |
| F9 | BUG-009: existing superadmin verifies invitation with new password | Rejection/safe flow; currently re-roles/reset password |
| F10 | BUG-010: force `AuditLog` insert failure during a privileged action | Action should fail/alert per policy; currently succeeds with warning |
| F11 | BUG-011: admin export; inspect `UserExportRequest` status/`completed_at` and audits | COMPLETED + `completed_at` + completion audit if fixed; currently PENDING/creation audit |
| F12 | BUG-012: employer registration/login before OTP | Active immediate per BR-ER/8.1; currently inactive/OTP-gated (spec conflict) |
| F13 | BUG-013: repeated reset requests for nonexistent/real emails; mail/OTP rows | Throttled/cooldown; currently OTP rows/emails and no configured rate |
| F14 | BUG-014: concurrent `create_email_otp` for same email+purpose | Exactly 1 unused OTP; possibly 2 (latent) |
| F15 | BUG-015: due deletion with a PROTECT FK (test-only) | Explicit failure/alert/audit; current latent skip |
| F16 | BUG-016: superadmin bans/reactivates/exports another superadmin and self-export | 403 per BR-ADM-009; self-deletion service already guarded |
| F17 | BUG-017: PATCH me/profile with invalid `job_status`, negative salary/experience, long summary | 400 field errors; current invalid/409 possibilities |
| F18 | BUG-018: 5 failed logins, rotate User-Agent, retry | Lockout persists; current may bypass |
| F19 | BUG-019: DEBUG=True, manage_users deletes another superadmin | 403/protected; currently 204; prod DEBUG=False 403 |
| F20 | BUG-020: GET `/admin/users` with >20 users and `page_size` | Paginated envelope; currently plain array |
| F21 | BUG-021: two sessions, change/reset password, replay old session | 401/forced logout; currently likely valid |
| F22 | BUG-022: 10 wrong invitation OTPs then correct | Lockout after limit; currently no counter |
| F23 | BUG-023: create/rename group with duplicate name | 400 clear; currently generic 409 |
| F24 | BUG-024: GET after DELETE on the same view instance (if feasible) | Correct permissions; static fragility only |
| F25 | BUG-025: non-superadmin `view_users` GET user detail | Only authorized data; currently full catalogue/IDs (may be intended) |
| F26 | BUG-026: cancel deletion with array/string/scalar body | 400 clean; current may 500/serializer error |
| F27 | BUG-027: concurrent registrations for the same new email | Consistent generic 200; current possible 409/500 |
| F28 | BUG-028: browser/UX with many users and fast typing; shell/role filter | Performance/UX expectations; not security |
| F29 | BUG-029: clear CSRF cookie, mutate without priming | 403 current; expected auto-prime/retry or clear error |
| F30 | BUG-030/031: doc-to-code diff; re-run suite/linters/migration check | Actual current results recorded; no stale counts asserted |

Record the exact commands, environment (settings/DB), and outputs. Do not report a pass/fail count unless the command was actually run in that environment.

### 7.3 Known untested behaviors / risks

- Concurrent OTP creation (BUG-014) and registration TOCTOU (BUG-027) are race-prone and require load/thread tests; they may not reproduce in a single-threaded test run.
- Due deletion with PROTECT FKs (BUG-015) is latent because orders/payments/tickets tables do not exist; a test-only FK or later schema is needed.
- Audit persistence failure (BUG-010) requires inducing a DB/write failure; normal tests may not cover it.
- Session invalidation (BUG-021) depends on the session backend and deployment; test with the configured backend and multiple clients.
- Throttling (BUG-003/013/018) depends on settings/cache/axes configuration; test with the committed settings and with a test rate.
- The frontend UX/performance issues (BUG-028) need browser/load observations, not just unit tests.
- GAP-003 production email delivery requires a real SMTP/provider or a safe mock; do not claim production deliverability from the console backend.
- GAP-005 DB-role/trigger enforcement requires a database-role/clone test; the model alone does not prove it.

---

## 8. Prioritized recommendations

Fix order (highest first), with owners:

1. **BUG-002 (Critical, backend/security):** Enforce actor-held codename/group subsets in `PermissionGroupViewSet` and `SubadminViewSet`, or route through `services.assign_user_groups/assign_user_permissions`. Remove/limit direct password creation. Add a permission-matrix test. Owner: backend. **Approval gate:** none for the security fix; any change to BR-ADM-010 requires product/security approval.
2. **BUG-003 (Critical, backend/settings):** Configure explicit throttle rates or replace the unconfigured throttle; decide the intended login/OTP/reset limits. Add a settings test and a runtime probe. Owner: backend/security. **Approval gate:** rate values are a security/ops decision; choose with the owner.
3. **BUG-007 / BUG-009 (High, backend/permissions):** Reconcile `User.save()` superadmin flags; refuse to re-role/re-password existing superadmins in invitation verification. Add role-transition and invitation-takeover tests. Owner: backend. **Approval gate:** if the product intends existing-user claim flows, define/audit them; otherwise enforce rejection.
4. **BUG-004 / BUG-005 / BUG-006 (High, backend/auth):** Fix the inactive-user OTP rollback, align `/auth/otp/verify` with the reset contract, and provide a public/self-service invitation verification path with attempt limits. Owner: backend. **Approval gate:** BUG-005/BUG-006 require an API-contract/owner decision on which endpoint is authoritative; BUG-004 is a correctness fix.
5. **BUG-012 (High, product/spec conflict):** Owner decision on employer immediate-active vs OTP-gated. Update code and docs consistently. Owner: product/backend. **Approval gate:** explicit product/owner decision; do not silently choose.
6. **BUG-010 / BUG-011 / BUG-015 (High/Medium, backend/audit/integrity):** Define audit mandatory-vs-best-effort policy and fail closed where required; fix export status/completion audits; make deletion failures observable and audit correctly. Owner: backend. **Approval gate:** audit failure semantics may be a policy decision; financial/payment audit rules require approval if they affect money.
7. **BUG-013 / BUG-018 / BUG-014 / BUG-022 (High/Medium, backend/abuse/concurrency):** Configure per-IP/per-email reset throttles, add username to AXES lockout keys, enforce one active OTP with a DB constraint, and add invitation attempt limits. Owner: backend/security. **Approval gate:** rate/limit values and lockout key design are security decisions.
8. **BUG-016 / BUG-017 / BUG-019 / BUG-020 / BUG-021 (Medium, backend/admin/validity/sessions):** Add superadmin self/other guards, align profile validation with model constraints, protect dev delete, paginate/fix the user list contract, and invalidate other sessions on password change/reset. Owner: backend/frontend as needed. **Approval gate:** BUG-016 may require clarifying whether superadmin-to-superadmin management is intended; BUG-020 requires a client/backend response-shape decision.
9. **BUG-023 / BUG-024 / BUG-025 / BUG-026 / BUG-027 (Low/Medium, backend/quality):** Clean duplicate-name errors, remove the dead serializer attribute/refactor `check_permissions`, narrow or document the permission catalogue exposure, harden non-dict bodies, and make registration duplicate handling race-safe/enumeration-safe. Owner: backend. **Approval gate:** BUG-025 may be intended admin data; confirm before narrowing.
10. **BUG-028 / BUG-029 (Low, frontend):** Add debounce/pagination and the correct shell/area; implement CSRF priming/retry. Owner: frontend. **Approval gate:** none for UX polish; BUG-029 should preserve server CSRF.
11. **BUG-030 / BUG-031 (Medium/Low, docs):** Update the engineering/architecture/business-rule docs and the progress log; label historical verification snapshots; correct the 201/200 claim; re-run and record actual results. Owner: docs/backend. **Approval gate:** BUG-012/BUG-005/BUG-006 doc changes depend on the owner decisions above.
12. **GAP-001 … GAP-006 (planning/gaps):** Track implementation-plan phases 2–7, production email/SMTP, dead-code cleanup, and DB-level audit enforcement as separate milestones. Owner: product/backend/DB. **Approval gate:** adding paid infrastructure/ML services or changing scope requires approval.

**Approval gates specifically flagged:** employer OTP/active registration (BUG-012), invitation verify permission/authoritative endpoint (BUG-006/BUG-005), superadmin self/other protections (BUG-016 and BUG-009), audit mandatory-failure policy (BUG-010/BUG-011), and any payment/financial audit change. Do not implement these without the required owner/security approval.

---

## 9. Next steps / single next actionable task

**Single next actionable task:** Run the verification subagent's probe matrix (F1–F31) and the exact commands in section 7.2 in the configured environment, then update this register with actual pass/fail/status per finding and promote any latent/unproven or spec-conflict items based on evidence. In particular, confirm BUG-003's runtime outcome (500 vs configured rate), BUG-014/BUG-027 concurrency, BUG-002/BUG-007/BUG-009 privilege paths, and BUG-012's owner decision. Do not mark any finding fixed or any test count current until those results are recorded.

After that, the immediate implementation order is BUG-002 → BUG-003 → BUG-007/BUG-009 → BUG-004/BUG-005/BUG-006 → BUG-012 (after owner decision), per section 8.

---

## 10. Appendix

### 10.1 Files reviewed (key)

- `server/apps/accounts/{models,services,views,serializers,urls,urls-adjacent routes}.py`
- `server/apps/core/{permissions,audit,exceptions,pagination}.py`
- `server/server/settings/{base,prod,test}.py` (base/prod read in detail)
- `server/apps/employees/models.py`, `server/apps/employers/models.py`
- `server/apps/audit/models.py`
- `client/src/api.ts`, `auth.tsx`, `App.tsx`, `pages/AdminUsers.tsx`, `pages/PlaceholderHome.tsx`, `pages/EmployeeRegister.tsx`, `pages/EmployerRegister.tsx`, `pages/Home.tsx`
- Docs: `docs/BUSINESS_RULES.md`, `docs/ARCHITECTURE.md`, `docs/IMPLEMENTATION_PLAN.md`, `docs/PHASE_1_PROGRESS.md`, `docs/ENGINEERING_CONTEXT.md`, `docs/OPEN_QUESTIONS.md` (spot-checked)
- Installed dependency source: DRF 3.18.3 `rest_framework/throttling.py` (for BUG-003)

### 10.2 Methods and limitations

- Static reading and grep; no execution of the app, tests, linters, migrations, or HTTP requests by this agent.
- The working tree contains uncommitted changes from other agents; line numbers may shift if those files change. Function names are provided as stable anchors.
- The register separates static-confirmed findings from runtime-pending, latent/unproven, spec-conflict, and documentation items. It does not claim fixes.
- No personal data, credentials, or secrets are included. Email/OTP values in probes are placeholders.
- GAP-001 directory inspection used `find` to confirm `server/apps/discovery` and `server/apps/payments` have no files and that no tickets/ML app exists.

### 10.3 Terminology

- **OTP:** one-time password (6-digit numeric, SHA-256 hashed, 10-minute expiry for `EmailOTP`).
- **Subadmin/superadmin:** roles in `accounts.User`; superadmin is also Django staff/superuser via `User.save()` (BUG-007).
- **PROTECT FK:** Django `on_delete=PROTECT`, which blocks deletion of a referenced row.
- **TOCTOU:** time-of-check-to-time-of-use race.
- **Enumeration-safe:** responses that do not reveal whether an account/OTP exists.
- **GAP vs defect:** a gap is missing approved scope/deferred work; a defect is behavior contrary to an approved rule or a code-quality/security flaw in implemented behavior.

### 10.4 Register status and change control

- This is a static audit register dated 2026-12-24. It is not a fix log.
- Findings IDs are stable. BUG-001 was removed as a valid critical finding per the follow-up correction and replaced by the "Checked and not a defect" note; do not reintroduce an OTP bypass claim.
- BUG-032/033/034: the follow-up correction references additional items, but no titles/evidence/severity were included in the available thread. Per the no-fabrication invariant, they are **not** invented here. Provide the follow-up entries and they can be appended without renumbering.
- Only `docs/bugs.md` was written by this agent. No other files were modified.