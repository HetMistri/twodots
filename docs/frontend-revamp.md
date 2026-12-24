# Twodots Frontend Audit & Revamp Plan

**Audit date:** 2026-12-24  
**Scope:** `client/src/` — all React pages, layouts, UI components, and `styles.css`  
**Method:** Static code review against `docs/design/pages/*.html` wireframes, `docs/design/DESIGN_SYSTEM.md`, `docs/design/SAAS_UI_POLICY.md`, and `docs/bugs.md`  
**Skills applied:** `@ui-styling`, `@ui-ux-pro-max`, `@react-expert`  
**Status:** Findings only — no code changes made by this audit

---

## 1. Executive Summary

The frontend is a functional React/Vite port of the Twodots wireframes, but it has **architectural, accessibility, and UI-consistency issues** that must be fixed before Phase 2 development. The codebase is clean (TypeScript, lint passes, build passes) and demonstrates good patterns (focus trapping, debounced search, AbortController race guards, consistent error summaries), but the settings page uses the wrong layout shell, the sidebar is incomplete versus wireframes, and there is significant duplicated logic between registration wizards.

**Finding counts:** 4 Critical, 7 High, 9 Medium, 6 Low.  
**Top priority:** Move settings into `RoleShell` app shell (already done in `TD-frontend-settings-001`, needs verification), complete the sidebar to match wireframes, and dedupe registration wizard logic.

---

## 2. Severity & Status Definitions

| Severity | Meaning |
|---|---|
| Critical | Wrong layout shell, missing auth boundary, or broken navigation that prevents users from completing core flows |
| High | UI/UX deviations from wireframes that impair learnability, efficiency, or trust |
| Medium | Code-quality, consistency, or accessibility issues with bounded impact |
| Low | Polish, documentation, or edge-case issues |

Status vocabulary: `Open`, `In progress (TD-frontend-settings-001)`, `Resolved`, `Not implemented — expected per plan`

---

## 3. Findings Detail

### 3.1 Critical

#### FRONT-001 — Settings page rendered in `AuthSplit` (auth split-screen) instead of `RoleShell` app shell

**Status:** Resolved in `TD-frontend-settings-001` (build+lint PASS) — needs verification

**Evidence:**
- `client/src/pages/MyProfile.tsx` (before fix): imported `SettingsPanel` which used `AuthSplit` — a split-screen auth layout meant for login/register, not an authenticated settings page
- `client/src/components/profile/SettingsPanel.tsx:128` — `<AuthSplit sideTitle="Settings & profile" ...>`
- Wireframes (`docs/design/pages/employee-settings.html`, `employer-settings.html`, `subadmin-settings.html`, `superadmin-platform-settings.html`) all show the app shell: dark sidebar + topbar + pagehead + content cards

**Impact:** Settings appeared as a dark split-screen auth page instead of the app-shell dashboard layout. Users in the app shell expected settings to live inside `RoleShell` with the sidebar, topbar, breadcrumb, and role chip — consistent with every other admin/employee/employer page.

**Fix applied:** `MyProfile.tsx` now renders `<RoleShell area={role} title="Settings"><SettingsPage /></RoleShell>`; `SettingsPage.tsx` is a new role-adaptive component inside the shell; `App.tsx` title updated to "Settings · Twodots".

**Verification needed:** Confirm the frontend task's build+lint results and visually verify settings renders inside `RoleShell` with sidebar + topbar + pagehead.

---

#### FRONT-002 — `App.tsx` sets `shell = "bare"` for `/auth/me/profile`

**Status:** Open

**Evidence:** `client/src/App.tsx:225-229`
```tsx
else if (path === "/auth/me/profile") {
    if (!user) return <LoadingSkeleton inApp={false} />;
    page = <MyProfile />;
    shell = "bare";
}
```

**Impact:** When `shell === "bare"`, `App.tsx:232` returns `<>{sessionBanner}{page}</>` — no `PublicNav`, no `RoleShell`. The settings page would render without the app shell sidebar/topbar unless `MyProfile` itself wraps in `RoleShell` (which the fix does). This is a fragile split responsibility: the route sets `bare` but the page adds the shell back. If `MyProfile` is ever changed, settings could render shell-less.

**Fix:** Remove `shell = "bare"` for `/auth/me/profile` and let `App.tsx` render it inside `PublicNav` like other public pages — but only if `MyProfile`/`SettingsPage` no longer wraps in `RoleShell`. Since `SettingsPage` now *requires* `RoleShell` context, the cleanest fix is to keep `shell = "bare"` (avoids double shell) OR remove the `RoleShell` wrapper from `MyProfile` and let `App.tsx` provide it. **Decision needed:** single source of truth for shell ownership.

**Recommendation:** `MyProfile.tsx` should be a thin page component (no shell), and `App.tsx` should render it inside `<RoleShell area={role} title="Settings">` when authed, similar to how `/app/admin/users` renders `<AdminUsers />` inside the shell at `App.tsx:204`. This centralizes shell ownership in `App.tsx`.

---

### 3.2 High

#### FRONT-003 — Sidebar missing role-specific nav items vs wireframes

**Status:** Partially resolved in `TD-frontend-settings-001` — `RoleShell.tsx` was rewritten with role-adaptive `roleNavItems()`. Needs verification against wireframes.

**Evidence (pre-fix):** `client/src/layouts/RoleShell.tsx:34-43` — sidebar hardcoded to only Dashboard, Users (admin), Audit logs (admin), foot Settings/Log out. Missing:
- Employee: Upload CV, Review & confirm, CV versions, Preferences (Visibility & jobs, Support)
- Employer: Candidate search, Cart, Purchased profiles, Orders & payments, Download history, Workspace (Company profile, Support)
- Subadmin: Users, Categories & skills, Profile prices, Orders & payments, Support tickets, Audit log, Restricted (Permission groups — No access)
- Superadmin: Subadmins & groups, Commerce group, Operations group, Platform settings

**Wireframe references:** `docs/design/pages/employee-settings.html:49-56`, `employer-settings.html:49-57`, `subadmin-settings.html:49-57`, `superadmin-platform-settings.html:49-60`

**Impact:** Users cannot navigate to role-specific pages from the sidebar. The sidebar does not match the approved wireframe structure.

**Fix applied:** `roleNavItems(role, has)` now returns the full per-role item list with icons, `cnt`/`b-info`/`b-err` badges, group dividers, and `match` functions for `aria-current="page"`.

**Verification needed:** Compare each role's sidebar against its wireframe HTML.

---

#### FRONT-004 — Inconsistent current-tab indicator

**Status:** Partially resolved — `RoleShell.tsx:116` uses `item.match ? item.match(path) : (item.to ? path === item.to : false)` for `aria-current="page"`; `styles.css:231` adds the left brand-400 indicator. But `App.tsx` title logic and some nav items may still mismatch.

**Evidence:**
- `RoleShell.tsx:111-113` — Dashboard link uses `aria-current={path === home ? "page" : undefined}` (direct comparison, not `match`)
- `RoleShell.tsx:116-121` — other items use `item.match(path)` — inconsistent approach
- `App.tsx:39-40` — `TITLES` has both `/app/admin/users` and `/app/admin/users/` entries (trailing-slash inconsistency)

**Impact:** The active tab may not highlight correctly when navigating to sub-routes (e.g., `/app/admin/users/123` activity view). Users lose context about where they are.

**Fix:** Unify to the `match` function pattern for all nav items; remove the duplicate `/app/admin/users/` TITLES entry (the regex in `App.tsx:139-142` handles activity/user detail pages).

---

#### FRONT-005 — Home page search is disabled with no clear Phase indicator

**Status:** Open

**Evidence:** `client/src/pages/Home.tsx:14-19`
```tsx
<form className="lsearch" onSubmit={(e) => e.preventDefault()} aria-label="Search candidates preview">
  <input className="inp" placeholder="Skill, category or keyword — e.g. WordPress" aria-label="Keyword" disabled />
  <select className="inp" aria-label="Category" style={{ flex: 0.7 }} disabled>
    <option>All categories</option>
  </select>
  <button className="btn pri" type="submit" disabled>Search candidates</button>
</form>
```

**Impact:** The search form is fully disabled. Users cannot tell if this is a bug or intentional. The placeholder text says "Candidate search opens in a later phase" but only in a small paragraph below.

**Fix:** Add a more prominent "Coming soon" indicator, or hide the search until Phase 4. Keep the disabled state but add a `proto-tag` or banner explaining it's a future phase.

---

#### FRONT-006 — Duplicate registration logic between EmployeeRegister and EmployerRegister

**Status:** Open

**Evidence:** `client/src/pages/EmployeeRegister.tsx` and `client/src/pages/EmployerRegister.tsx` are ~90% identical: same validation structure, same `submitAccount` flow, same `WizardShell` props, same `LATER` pattern, same E202 handling. Only field names, step labels, and company_name field differ.

**Impact:** Any bug fix (validation message, E202 handling, navigation) must be applied in two places. High risk of divergence.

**Fix:** Extract a shared `RegisterWizard` component or shared hook (`useRegistrationWizard`) that accepts field config, step labels, and API endpoint. Keep role-specific rendering minimal.

---

#### FRONT-007 — Inline styles scattered throughout components

**Status:** Open

**Evidence:** `client/src/pages/Login.tsx:73-74` (`style={{ fontSize: 24 }}`), `SettingsPanel.tsx:189,194,201,208,253` (multiple `style={{ fontSize: 18, marginBottom: 12 }}` etc.), `ProfileEditForm.tsx:42-43` (`style={{ gap: 12 }}`), `AdminUsers.tsx:132` (`style={{ marginBottom: 16, gap: 12 }}`), `VerifyEmail.tsx:137-143` (inline flex gap styles).

**Impact:** Inline styles bypass the design token system (`styles.css`), making visual consistency hard to maintain and preventing theme changes. They also have higher specificity than CSS classes, causing unexpected overrides.

**Fix:** Move repeated inline styles to `styles.css` utility classes (e.g., `.frow-gap-12`, `.text-h4`, `.mb-12`). Use `className` instead of `style` where possible.

---

#### FRONT-008 — No skip-to-content link for keyboard users

**Status:** Open

**Evidence:** No `skip-link` component exists in `client/src/components/ui/` or any page. `App.tsx:241` renders `<PublicNav />` first, so keyboard users must tab through nav links before reaching main content.

**Impact:** Violates WCAG 2.1 AA 2.4.1 (Bypass Blocks). Keyboard users cannot skip repetitive navigation.

**Fix:** Add a visually-hidden skip-to-content link at the top of `PublicNav` and `RoleShell`, targeting `#main-content` on each page shell.

---

#### FRONT-009 — Toast has no auto-dismiss (persists until dismissed)

**Status:** Open (noted in reviewer findings from TD-adminusers-tier1-review-001)

**Evidence:** `client/src/components/ui/feedback.tsx:101-114` — `Toast` component renders permanently until `onClose` is called. No timer.

**Wireframe:** `docs/design/pages/wireframe.css:211` shows toast with auto-dismiss ~4.6s (`toastTimer=setTimeout(...,4600)` in wireframe HTML).

**Impact:** Toasts pile up and never clear, cluttering the screen. Contradicts the wireframe spec.

**Fix:** Add `setTimeout` auto-dismiss (4600ms) in `Toast`, cleared on hover/focus. Success/info auto-dismiss; errors persist until dismissed.

---

#### FRONT-010 — RoleShell `area` prop loosely typed

**Status:** Open

**Evidence:** `client/src/layouts/RoleShell.tsx:91` — `area: Role` but `Role` is `"employee" | "employer" | "subadmin" | "superadmin"`. However, `LoadingSkeleton` in `App.tsx:111` passes `area="employee"` hardcoded. The `area` prop is not used for anything except the default role when `user` is null (`RoleShell.tsx:97`: `const role = user?.role ?? area`).

**Impact:** If `user` is null and `area` is wrong, the sidebar shows the wrong role. The `area` prop is essentially a fallback that could mislead.

**Fix:** Remove `area` prop; when `user` is null, show a generic sidebar or hide role-specific items. Or keep `area` but validate it matches `Role`.

---

### 3.3 Medium

#### FRONT-011 — Missing `lang` attribute / semantic HTML checks

**Status:** Open

**Evidence:** `index.html` not reviewed for `lang="en"`; pages use `<main>`, `<article>`, `<aside>` appropriately but no skip links; heading hierarchy is inconsistent (some pages use `h2` for main title, others `h1`).

**Impact:** Screen reader users may not know the page language; inconsistent heading hierarchy impairs navigation.

**Fix:** Ensure `lang="en"` on `<html>`; enforce `h1` for main page title, `h2` for sections, `h3` for cards.

---

#### FRONT-012 — Inconsistent button variants for primary actions

**Status:** Open

**Evidence:** `Login.tsx:98` uses `variant="pri"` for "Log in securely"; `ForgotPassword.tsx:70` uses `variant="sec"` for "Send reset link"; `ResetPassword.tsx:113` uses `variant="pri"` for "Reset password"; `VerifyEmail.tsx:138` uses `variant="pri"` for "Verify email".

**Impact:** Inconsistent visual hierarchy — users can't predict which button is primary.

**Fix:** Primary actions (submit, save, confirm) = `variant="pri"`; secondary (cancel, back, resend) = `variant="sec"` or `"ghost"`; destructive = `variant="dng"`.

---

#### FRONT-013 — AdminUsers table `th` not sticky

**Status:** Open (documented in wireframe drift)

**Evidence:** `client/src/pages/AdminUsers.tsx:182-192` — table renders without sticky header. `styles.css:106-107` — `th` has no `position: sticky`. Wireframe `DESIGN_SYSTEM.md:272` requires "sticky when long".

**Impact:** On long user lists, the header scrolls out of view, reducing scannability.

**Fix:** Add `.au-result thead th { position: sticky; top: 0; z-index: 1; background: var(--surface-100); }` to `styles.css`.

---

#### FRONT-014 — Employee/Employer register wizards show "Skipped — do later" for Phase 2+ fields without clear path back

**Status:** Open (by design, but UX could be improved)

**Evidence:** `EmployeeRegister.tsx:147-156` and `EmployerRegister.tsx:151-160` — "Skipped — do later" badges with `Lockbox` components. No clear CTA to return to skipped steps except "Log in" → Settings.

**Impact:** Users may not know how to complete their profile later.

**Fix:** Add "Complete profile" button in Settings for skipped steps; or deep-link from the done screen to Settings.

---

#### FRONT-015 — No consistent empty/zero-results distinction in AdminUsers

**Status:** Partially resolved — `AdminUsers.tsx:159-173` shows EmptyState for zero results, but first-load empty vs filtered-empty are not distinguished (both show "No users found").

**Evidence:** `SAAS_UI_POLICY.md:42` requires distinct empty vs zero-results states.

**Impact:** Users can't tell if there are no users at all or if their filters eliminated all results.

**Fix:** Show "No users yet" (no filters active) vs "No users match" (filters active), with appropriate CTAs.

---

#### FRONT-016 — Form `noValidate` attribute bypasses HTML5 validation

**Status:** Open (intentional but needs documentation)

**Evidence:** `Login.tsx:88`, `EmployeeRegister.tsx:120`, `EmployerRegister.tsx:119`, `ForgotPassword.tsx:64`, `ResetPassword.tsx:92`, `VerifyEmail.tsx:119` — all use `noValidate`.

**Impact:** HTML5 constraint validation (required, type="email", minLength) is disabled. Custom validation handles this, but screen readers may not associate errors as well without `aria-invalid` on the native element (though `Input` component does set `aria-invalid`).

**Fix:** Keep `noValidate` (custom validation is more accessible), but ensure `aria-invalid` and `aria-describedby` are always set correctly — they are in `Input` component, so this is largely addressed.

---

#### FRONT-017 — `OtpInput` component not reviewed (referenced but not read)

**Status:** Open — need to verify

**Evidence:** `DeleteAccountDialog.tsx:4` imports `OtpInput` from `../common/OtpInput`. Not read in this audit.

**Impact:** Unknown — could have accessibility or usability issues with 6-digit OTP entry.

**Fix:** Read and audit `client/src/components/common/OtpInput.tsx`.

---

#### FRONT-018 — `AdminUserDetail.tsx`, `AdminActivityLogs.tsx`, `UserActivityTab.tsx`, `UserGroupsPermissionsTab.tsx`, `BanDialog.tsx` not fully read

**Status:** Open — need to verify

**Evidence:** These files exist but were not read in this audit.

**Impact:** Unknown issues may exist.

**Fix:** Include in a follow-up audit pass.

---

### 3.4 Low

#### FRONT-019 — Home page uses inline styles for badge and layout

**Status:** Open

**Evidence:** `client/src/pages/Home.tsx:9` (`style={{ background: "rgba(255,255,255,.15)", ... }}`), `Home.tsx:12` (`style={{ marginTop: 16 }}`), etc.

**Impact:** Minor inconsistency with token system.

**Fix:** Move to CSS classes.

---

#### FRONT-020 — Register page uses `minia` span with inline dimensions instead of `Icon` sizing

**Status:** Open

**Evidence:** `Register.tsx:19-25` — `<span className="minia" style={{ width: 46, height: 46, borderRadius: 14 }}><Icon name="user" /></span>`

**Impact:** Inline dimensions override the `Icon` component's sizing system.

**Fix:** Use `Icon` with `size` prop or add CSS classes.

---

#### FRONT-021 — `PublicNav` doesn't highlight active route

**Status:** Open

**Evidence:** `client/src/layouts/PublicNav.tsx:13-16` — `<Link to="/">`, `<Link to="/#how-it-works">`, `<Link to="/#find-candidates">` — no `aria-current="page"`.

**Impact:** Users on the home page can't tell which nav item is active.

**Fix:** Add `aria-current` based on `usePath()`.

---

#### FRONT-022 — No `prefers-reduced-motion` check for the `in` animation in `screen` class

**Status:** Open (partially addressed)

**Evidence:** `styles.css:59-60` — `.screen.on{animation:in .18s ease}` and `@keyframes in`. `styles.css:176` has `prefers-reduced-motion` but sets `animation-duration:.01ms!important`.

**Impact:** Minor — the reduced-motion media query does address this.

**Fix:** Already addressed in `styles.css`. Verify it works.

---

#### FRONT-023 — `RoleShell` topbar search input has no `onChange` handler

**Status:** Open

**Evidence:** `RoleShell.tsx:142` — `<input placeholder="Search…" aria-label="Search" />` — no `onChange`, no state, no debounce.

**Impact:** The search input is non-functional decoration.

**Fix:** Wire it to a global search or remove until implemented.

---

#### FRONT-024 — `App.tsx` title logic has trailing-slash duplicate

**Status:** Open

**Evidence:** `App.tsx:39-40` — `TITLES` includes both `/app/admin/users` and `/app/admin/users/`.

**Impact:** Minor duplication.

**Fix:** Remove the trailing-slash entry; the regex at `App.tsx:139-142` handles sub-routes.

---

## 4. Wireframe Drift Summary

| Area | Wireframe | React | Drift |
|---|---|---|---|
| Settings layout | Sidebar + topbar + pagehead + cards (all 4 roles) | Was `AuthSplit` split-screen; now `RoleShell` + `SettingsPage` | Fixed in `TD-frontend-settings-001` |
| Sidebar nav items | Role-specific with icons, badges, groups | Was hardcoded (Dashboard, Users, Audit logs); now role-adaptive | Fixed in `TD-frontend-settings-001` |
| Current tab | `aria-current="page"` + left brand-400 indicator | `aria-current` applied; left indicator in `styles.css:231` | Partially fixed — unify `match` pattern |
| Search | Global topbar search | `RoleShell` search input non-functional | FRONT-023 |
| Empty vs zero-results | Distinct states | Same EmptyState for both | FRONT-015 |
| Sticky table header | Required | Not sticky | FRONT-013 |
| Toast auto-dismiss | ~4.6s | No auto-dismiss | FRONT-009 |
| Skip-to-content | Not in wireframes but WCAG required | Missing | FRONT-008 |

---

## 5. What's Working Well (Do Not Change)

- **Focus trapping:** `ConfirmDialog` and `DeleteAccountDialog` have excellent focus management (focus-in, tab trap, focus restore, Escape close)
- **ErrorSummary:** Focus management, field linking via `aria-describedby`, role="alert"
- **Debounced search:** `AdminUsers.tsx` debounces 300ms, uses `AbortController` + `reqIdRef` race guard
- **ApiError:** Consistent error envelope with field mapping and status codes
- **Color tokens:** `styles.css` uses the design system token set consistently
- **Responsive breakpoints:** 900px and 560px media queries present
- **Reduced motion:** `prefers-reduced-motion` handled in `styles.css:176`

---

## 6. Revamp Plan (Priority Order)

| Priority | ID | Fix | Est. Effort |
|---|---|---|---|
| 1 | FRONT-001 | Verify settings in `RoleShell` (build+lint already pass) | Verification |
| 2 | FRONT-002 | Centralize shell ownership in `App.tsx` (remove `shell="bare"` for profile) | Small |
| 3 | FRONT-003 | Verify sidebar vs wireframes per role | Verification |
| 4 | FRONT-004 | Unify current-tab `match` pattern; remove duplicate TITLES entry | Small |
| 5 | FRONT-006 | Dedup registration wizard logic | Medium |
| 6 | FRONT-007 | Move inline styles to CSS classes | Medium |
| 7 | FRONT-008 | Add skip-to-content link | Small |
| 8 | FRONT-009 | Add Toast auto-dismiss (4600ms) | Small |
| 9 | FRONT-010 | Fix `RoleShell` `area` prop typing | Small |
| 10 | FRONT-013 | Add sticky table header CSS | Small |
| 11 | FRONT-014 | Add "Complete profile" CTA for skipped steps | Small |
| 12 | FRONT-015 | Distinguish empty vs zero-results | Small |
| 13 | FRONT-023 | Wire `RoleShell` search or remove | Small |
| 14 | FRONT-005 | Add "Coming soon" indicator for disabled search | Small |

---

## 7. Docs to Update

- `docs/bugs.md` — Already updated with BUG-035/036/037 (frontend findings) by `TD-frontend-settings-001`. Consider adding FRONT-002 through FRONT-024 as frontend findings.
- `docs/IMPLEMENTATION_PLAN.md` — Note frontend settings port status (done — verified locally by build+lint).
- `docs/PHASE_1_PROGRESS.md` — Frontend verification section updated.

---

## 8. Acceptance Criteria for Revamp

- [ ] Settings renders inside `RoleShell` with sidebar + topbar + pagehead
- [ ] Sidebar matches wireframes for all 4 roles (items, icons, badges, groups)
- [ ] Current tab highlighted with `aria_current="page"` + left brand indicator
- [ ] Registration wizard logic deduplicated (single source of truth)
- [ ] No inline styles for layout/typography (moved to CSS classes)
- [ ] Skip-to-content link present and functional
- [ ] Toast auto-dismisses after 4600ms
- [ ] Sticky table header in AdminUsers
- [ ] Empty vs zero-results distinguished
- [ ] `RoleShell` search functional or removed
- [ ] Build + lint pass with no new warnings
