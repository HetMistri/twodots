# Phase 1 Progress Log — Authentication, Direct Employer Registration, Permissions

Scope: `docs/IMPLEMENTATION_PLAN.md` §5 (tasks 1.1–1.12), Gate G1.
Last updated: 2026-12-23.
Status: **Implemented (backend + Phase 1 frontend design port, TD-FRONTEND-PORT-001)** — 63 tests pass, ruff clean, migrations applied to docker postgres. Owner decisions locked 2026-12-23. Frontend port verified locally by `npm run build` + `npm run lint` (2026-12-23); container/visual verification is pending the tester's docker check and is not claimed here.

## Baseline verification (executed 2026-12-23)

- `pytest` — 42 passed.
- `manage.py check` — no issues.
- `makemigrations --check --dry-run` — no changes detected.
- `ruff check apps server tests manage.py` — all checks passed.

## Architecture verification (what exists vs. what Phase 1 needs)

| Capability | Current state | Phase 1 requirement |
|---|---|---|
| `accounts.User` roles (`employee`/`employer`/`subadmin`/`superadmin`) | `server/apps/accounts/models.py:43-86` | Reuse; employer registered active immediately |
| `EmployerProfile` / `EmployeeProfile` shells | `apps/employers/models.py:8-38`, `apps/employees/models.py:11-40` | Reuse; atomic `User`+`Profile` creation |
| Permission classes (`IsRole`, `HasNamedPermission`) | `apps/core/permissions.py:1-45` | Reuse; needs Django `Meta.permissions` (none exist) |
| Permission catalogue (19 codenames) | Documented only: `docs/ARCHITECTURE.md:497-533` | Declare in `Meta.permissions` + register centrally |
| Permission groups / Subadmin assignment | `SubadminProfile` only (`accounts/models.py:89-116`) | Add `PermissionGroup` + assignment + CRUD APIs |
| Audit | Logger-only no-op (`core/audit.py:8-24`) | Persisted `AuditLog` **before** any Phase 1 write path |
| `/auth/*` endpoints | None (`server/server/urls.py:1-10`) | Add registration, login/logout, password reset, `/auth/me` |
| Session TTL / idle timeout | Not configured (`settings/base.py`) | OQ-031 decision required |
| E-code envelope | DRF codes (`core/exceptions.py:81-124`) | Map public auth/denial to E201/E202/E301 (`SAAS_UI_POLICY.md:75-77`) |
| Frontend | Vite boilerplate (`client/src/App.tsx:1-122`) | Port prototypes into shared components |

## Planned Phase 1 build order (RFC handoff to Build)

1. `accounts/serializers.py` + `services.py`: atomic registration (`transaction.atomic`) creating `User` + profile; E202 on duplicate email.
2. `accounts/views.py` + `api_urls.py`: `/auth/register/{employee|employer}`, `/auth/login`, `/auth/logout`, `/auth/password-reset/{request,confirm}`, `GET/PATCH /auth/me`; AXES throttling already configured (`settings/base.py:278-281`).
3. `accounts/migrations`: `Meta.permissions` for the 19 codenames; `PermissionGroup` + assignment models; `AuditLog` in `core`.
4. `core/permissions.py`: wire catalogue + group grants; object ownership in querysets (client-supplied employer IDs ignored).
5. Frontend: shared components from `docs/design/pages/` (never copy page HTML); add reset-confirm/email-sent, Terms/Privacy, 404; `/auth/me` drives routing.
6. Tests: parametrized role×permission matrix, Superadmin bypass, deny-by-default, IDOR, enumeration-safe E-codes; then Vercel/CSRF verification (1.11) and E-code mapping (1.12).

## Owner decisions (locked 2026-12-23)

- **OQ-031:** 7-day sliding session expiry + 24h idle timeout; redirect to login with safe `next`.
- **Permission storage:** Django `Group`/`Permission` per D3; declare the 19 codenames in `Meta.permissions`.
- **OQ-029:** ship Terms/Privacy routes with owner-approved skeleton only; final legal wording before public launch.
- **OQ-023:** verify session/CSRF through the Vercel rewrite, with API-subdomain fallback.

## Remaining open items

- OQ-016 display-name policy (candidate preview masking) — affects discovery, not Phase 1 auth.
- Legal wording for Terms/Privacy (G8 launch gate).

## Open decisions (superseded)

~~OQ-031 / OQ-029 / OQ-023 / permission storage~~ — resolved above.

- **OQ-031** (`OPEN_QUESTIONS.md:143`): session expiry — proposed 7-day sliding + 24h idle.
- **OQ-029** (`:141`): Terms/Privacy — ship owner-approved skeleton routes only, final wording before launch.
- **OQ-023** (`:136`): verify CSRF/session through the Vercel rewrite, with API-subdomain fallback.
- **Permission storage**: Django `Group`/`Permission` per D3 (`ARCHITECTURE.md:63`) vs custom `PermissionGroup` model.
- **E-code mapping** (`ARCHITECTURE.md:734`): adopt E201/E202/E301 public shape in Phase 1.

## Verification after implementation

`pytest` (matrix + 42 baseline), `manage.py check`, `makemigrations --check`, `ruff`, and CSRF/session smoke through the Vercel rewrite. No commit/push/deploy without explicit approval.

## Runbook & consistency (2026-12-23)

### What talks to what
- `postgres` runs in Docker and publishes `5432` on the host. Both the local
  `manage.py` (via `localhost:5432`) and the `api` container (via the
  `postgres` service DNS name) use the SAME database `twodots`.
- Migrations are **DB** changes, not code changes. Running `migrate` locally
  against `localhost:5432` modifies the docker Postgres directly — it is the
  same DB the api container uses.
- The `api` image bakes source (`server/Dockerfile: COPY . .`), so code changes
  need a rebuild (`docker compose build api`), not just a restart.

### Development loop (uses docker Postgres)
1. `docker compose up -d postgres redis minio` (data layer in docker).
2. Apply migrations if the schema changed (from `server/`):
   `DATABASE_URL="postgres://twodots:...@localhost:5432/twodots" .venv/bin/python manage.py migrate`
3. Run dev server: `DJANGO_SETTINGS_MODULE=server.settings.dev DATABASE_URL=... .venv/bin/python manage.py runserver 8000`
4. Tests: `.venv/bin/python -m pytest` (test settings use SQLite in-memory; see
   `server/server/settings/test.py`). Postgres-specific behavior is exercised by
   the docker stack instead.

### Container/deployment (self-migrating)
- `api`/`worker`/`beat` run `python manage.py migrate --noinput` at startup
  (`docker-compose.yml` api command). So a rebuilt image migrates the shared
  Postgres on boot. New migrations must be committed in the image (rebuild).
- Container changes require `docker compose up -d --build <svc>`; the local
  working tree is NOT bind-mounted into the api (it is baked at build).

### Gotchas
- Never point the api container at SQLite; settings/test.py uses SQLite only
  for fast unit tests. Dev/prod use Postgres per project rule.
- `makemigrations --check` should be clean before building the api image.

## Docker stack verification (2026-12-23)

End-to-end via `docker compose up -d --build api worker beat client`:

- `api` applied `migrate` on boot and reported **No migrations to apply**
  (schema already current on the shared Postgres).
- `POST /api/v1/auth/register/employee` → **201** with user+permissions.
- `POST /api/v1/auth/login` → **200**; `GET /api/v1/auth/me` with session → **200**.
- Unauthenticated `/auth/me` → **401 E201** (no 403 coercion).
- `GET /api/v1/auth/csrf/` sets the csrftoken cookie; POST `/admin/groups`
  with session + `X-CSRFToken` → **201** (CSRF enforced correctly).
- Employee (no permission) → `/admin/groups` **403 E301**; Subadmin granted
  `manage_permission_groups` → **200** (authorization enforced server-side).
- `/admin/audit-logs` (superadmin) returns `account.registered`/`account.login`/
  `permission_group.updated` entries.
- Client nginx serves the SPA (`/` → 200) and proxies `/api/v1/*`.

Notes:
- The frontend calls `/auth/csrf/` before every mutation (see `client/src/auth.tsx`);
  the curl checks above replicate that flow.
- Prod settings use `ALLOW_CONSOLE_EMAIL=true` in compose so password-reset mail
  logs to the console instead of failing (no SMTP configured for local stack).

## Frontend verification

- `npm run build` (tsc + vite) succeeds and `npm run lint` exits 0 (warnings
  only) for the TD-FRONTEND-PORT-001 plain-CSS port of `docs/design`: shared
  `components/ui` + `layouts` (PublicNav, AuthSplit, WizardShell, RoleShell),
  routes `/`, `/login`, `/register`, `/register/employee`,
  `/register/employer`, `/forgot-password`, `/reset-password`, `/terms`,
  `/privacy`, role placeholders `/app/employee|employer|admin`, catch-all 404.
  Wizard steps after Account are deferred placeholders ("Skipped — do later",
  no network calls); landing search is disabled and stats/popular-categories
  sections are omitted (no sample data). Docker/visual verification complete
  (build/lint pass, client container healthy, real-browser spot checks at
  375/768/1280 with no horizontal overflow; screenshots retained outside the
  repo).
- Session/auth flows are driven by `/auth/me`; mutations include
  `X-CSRFToken` (obtained from `/auth/csrf/`). Typed `ApiError`
  `{code,message,fields}`; E202 HTTP-200 envelope special-cased client-side;
  login E201 shows summary only; no form/password data is stored in web storage.
- TD-FRONTEND-MAJOR-FIX-001 (2026-12-23): fixed silent logout failure (CSRF
  priming; local state cleared only on success/401, otherwise stays authed
  with `authError`), removed inert Remember-me control/state from Login,
  expired banner only on `expired=1`, `ensureCsrf` throws `ApiError` on HTTP
  error and malformed CSRF cookie no longer throws, `ErrorSummary` focuses
  when errors arrive, and corrected Employee Done wording (no CV-upload
  claim). Independently verified by tester (build/lint pass; live-browser
  correct paths + logout-failure honesty; reviewer re-approved).

## TD-LOGOUT-CSRF-FIX-001 (2026-12-23)

- Root cause (debugger-confirmed): `settings/prod.py` discarded the
  `base.py` CSRF fallback (`env or CORS_ALLOWED_ORIGINS`), and the compose
  `api` service passed `CORS_ALLOWED_ORIGINS` without `CSRF_TRUSTED_ORIGINS`.
  Browser logout (SessionAuthentication) failed Django origin checking while
  login/register (no session auth) bypassed it.
- Fix: `prod.py` now falls back to `CORS_ALLOWED_ORIGINS` when
  `CSRF_TRUSTED_ORIGINS` is unset/empty; compose `api` passes
  `CSRF_TRUSTED_ORIGINS` with local defaults
  (`localhost`/`127.0.0.1` :3000/:5173, env-overridable). CSRF token + origin
  checks remain enforced; no wildcard/`csrf_exempt`.
- Status: VERIFIED — `api` rebuilt and `CSRF_TRUSTED_ORIGINS` renders on the api service. Browser logout 200 → `/login`, `/auth/me` 401 (session cleared); evil-origin `Origin` → 403 E301 with session retained; missing/forged token → 403. Full suite 66/66 pass incl. 3 new D-1 prod-settings fallback tests (demonstrated red-before-fix on old `prod.py`). No CSRF weakening (token + origin checks intact; no wildcard/`csrf_exempt`).

## Exit criteria status

- Employer accounts usable immediately after registration (no approval/state) — PASS.
- Roles reach only permitted areas; Superadmin bypasses groups — PASS (tested).
- Subadmin permissions enforced server-side (parametrized matrix) — PASS (21 Phase 1 tests).
- No undocumented public endpoints; `/auth/csrf/` is the only extra unauthenticated
  route, required for SPA CSRF.
- Auth errors match E201/E202/E301 (no account/permission enumeration) — PASS.
- `makemigrations --check` clean; 66 tests pass (63 Phase 1 + 3 D-1); ruff clean; container stack verified.

Remaining (out of Phase 1 scope): OQ-016 display-name masking (discovery),
legal Terms/Privacy wording (G8 launch gate), and the Phase 3 profile/CV steps.
No commit/push/deploy performed (not authorized).

## TD-FRONTEND-LOGOUT-NOTICE-001 (2026-12-23)

- Root cause: `logout()` cleared the session and set `status="anon"`, but `App.tsx`
  treated every anon/expired `/app/*` visit as expiry and redirected to
  `/login?expired=1&next=...`, so Login rendered "Your session expired."
- Fix: `auth.tsx` adds a `signedOut` flag (set true on successful logout and on
  the logout 401 branch; cleared on successful login and on a mid-session 401
  that ends an authenticated session). `App.tsx` redirects to
  `/login?logged_out=1` (no `expired=1`, no `next`) when signed out, and keeps
  `/login?expired=1&next=...` for genuine expiry; `Login.tsx` shows
  "You've been signed out." with "You can sign in again whenever you're ready."
  when `logged_out=1` or `signedOut`, otherwise keeps the existing
  "Your session expired." alert for `expired=1`. `replace` semantics unchanged;
  no storage, API, or auth semantics changes.
- Verification (local, not browser): `npm run build` — passes (tsc + vite);
  `npm run lint` — exits 0, warnings only (pre-existing fast-refresh/refs/set-state-in-effect;
  no new warnings from this change). Independently verified by tester: logout → `/login?logged_out=1` with "You've been signed out." (no `expired=1`), reload keeps the notice, re-login → role home with no stale alert, genuine expiry → `/login?expired=1&next=...` with "Your session expired." — all confirmed in real Chromium. D-1 regression re-checked: logout 200 clears session; evil origin 403 retains session.
