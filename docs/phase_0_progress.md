# Phase 0 Progress Log

Scope: Phase 0 of `docs/IMPLEMENTATION_PLAN.md` (§4) — Foundation and governance.
Last updated: 2026-12-15.

This is a temporary run log. Do not commit unless explicitly requested.

## Task status

| # | Task | Status | Notes |
|---|---|---|---|
| 0.1 | git baseline | done | No commit/push (not requested). |
| 0.2 | pinned server dependency manifests incl. Razorpay SDK | done | `requirements.txt` (core), `requirements-dev.txt`, `requirements-ml.txt` pinned to installed versions; Razorpay 2.0.1 included. |
| 0.3 | split settings into base/dev/prod/test | done | `server/server/settings/` package; env-driven; DB/email fixes below. |
| 0.4 | `.env.example` | done | Covers Django, Postgres/DATABASE_URL, Redis/Celery, MinIO, Razorpay, ML, email; no real secrets; CORS empty by default. |
| 0.5 | docker/compose (Postgres 16, Redis, MinIO, API, worker, beat, client) | done | Full stack verified 2026-12-15: `docker compose up -d --build` starts all services healthy (see follow-up section). |
| 0.6 | S3/MinIO adapter, private buckets, presigned URLs | done | `apps/core/storage.py`; `STORAGES` uses S3Boto3Storage, private ACL, querystring auth; `minio-init` creates the bucket via `manage.py ensure_bucket` (boto3, no `mc` image). |
| 0.7 | `client/vercel.json` | done | `/api/*` rewrite placeholder, SPA fallback, security headers. |
| 0.8 | custom `accounts.User` + `AUTH_USER_MODEL` | done | Email login, role, active flags; migration `accounts/0001_initial`; admin registered. |
| 0.9 | core primitives | done | TimeStampedModel, paise helpers, storage validators, permission helpers, audit helper, error envelope. |
| 0.10 | DRF wiring, /api/v1, error envelope, /healthz, CORS off | done | DRF API root + `/api/v1/healthz`; envelope in `apps/core/exceptions.py`; CORS empty by default. |
| 0.11 | Celery app + no-op task | done | `server/celery.py`, `apps/core/tasks.py`; beat schedule uses verified task names. |
| 0.12 | lint/format/test tooling + baseline test | done | `pytest.ini`, `ruff.toml`, `requirements-dev.txt`; ruff clean; 23 tests pass. |
| 0.13 | seed command (categories, skills, sample prices, admin accounts, demo users; no package) | done | `manage.py seed` is idempotent; verified on SQLite and Postgres. |
| 0.14 | docs sync | done | ARCHITECTURE structure tree, permissions helper path, IMPLEMENTATION_PLAN status/next action updated. |

## Exit criteria verification

| Criterion | Result |
|---|---|
| `docker compose up` starts stack with no committed secrets | PASS (2026-12-15 follow-up): full stack up and healthy; `/healthz` 200; S3 round-trip verified. Earlier "blocked by MinIO image pull" was caused by upstream discontinuation, not local config (see follow-up). No secrets committed. |
| `manage.py check`, migrations, baseline tests pass | PASS: dev + test settings checks clean; migrations apply on SQLite and Postgres 16; 23 pytest tests pass. |
| Production settings fail fast on missing config | PASS: `test_prod_settings_fail_fast` (missing `DJANGO_SECRET_KEY` raises). |
| `AUTH_USER_MODEL` set and superuser can log into Django admin | PASS: `AUTH_USER_MODEL=accounts.User`; `test_superuser_can_log_into_admin`. |
| `/healthz` returns 200 and Celery task completes | PASS: healthz 200 against SQLite and Postgres; eager task tests pass. |

## Issues found and fixed

1. `connect_timeout` was applied to all DATABASES OPTIONS; SQLite rejected it. Now applied only for the postgresql engine.
2. Django 6.1 deprecates `EMAIL_BACKEND`; replaced with `MAILERS` (console default, SMTP via `EMAIL_URL`).
3. Test settings created a `test_db.sqlite3` artifact; now in-memory SQLite (`:memory:`).
4. `psycopg-binary` alone does not provide the `psycopg` module; `requirements.txt` uses `psycopg[binary]`.
5. Stale local `.env` enabled CORS; synced with the new `.env.example` (CORS empty).
6. Ruff findings fixed (imports, long lines); migrations excluded from lint.
7. Obsolete compose `version:` attribute removed.

## Verification commands run

- `python manage.py check` (dev) — no issues.
- `DJANGO_SETTINGS_MODULE=server.settings.test python manage.py check` — no issues.
- `python manage.py makemigrations --check --dry-run` — no changes detected.
- `python -m pytest` — 23 passed.
- `ruff check apps server tests manage.py` — all checks passed.
- `docker compose config` — valid.
- Migrations + seed on SQLite (`DATABASE_URL=sqlite:////tmp/...`).
- Migrations + seed + `/healthz` on Postgres 16 (`DATABASE_URL=postgres://...@localhost:5432/twodots`).
- Seed is idempotent (second run reports existing rows).

## Limitations / notes

- ~~Full `docker compose up` could not be verified here because the environment cannot pull `minio/minio` and `minio/mc` images.~~ **Superseded 2026-12-15:** root cause was MinIO discontinuing official community images (Docker Hub repo returns 404; GitHub repo archived Apr 2026); fixed with a pinned community `alpine/minio` build for local dev only and verified end-to-end. See follow-up section below.
- `requirements-ml.txt` pins are inherited from the original manifest and were not installed/verified (torch/transformers stack).
- `.env` is local/gitignored; `.env.example` is the committed template.
- No commit, push, or deployment was performed.

## 2026-12-15 — audit and fixes

Scope: full Phase 0 code audit (bugs found by execution, lint, config resolution, and docs comparison). All fixes below are applied; no commit/push (not requested).

### Fixed in this pass

1. `docker-compose.yml`: `worker` and `beat` were missing `ALLOWED_HOSTS`; `server.settings.prod` fails fast without it, so those containers would crash at startup. Added `ALLOWED_HOSTS=${ALLOWED_HOSTS:-localhost,127.0.0.1,api}` to both.
2. `docker-compose.yml`: `minio-init` ran `mc policy set public ...` and `mc anonymous set public ...`, creating a public bucket policy. Removed (docs require "No public media URLs"). Also replaced the `$$` shell escaping in the minio-init entrypoint with compose interpolation so the entrypoint is verifiable via `docker compose config`.
3. `server/apps/core/exceptions.py`: the error envelope produced broken payloads for common cases (verified): DRF field errors → `message` was a Python dict repr; `Http404` → `message` was an `ErrorDetail` object; `fields` leaked `ErrorDetail` objects. Added `_detail_message` / `_normalize_fields`; messages are now human-readable and field values are plain strings.
4. `server/apps/core/validators.py`: `validate_file_size(5, None)` raised `TypeError`. Now raises `ValidationError("max_bytes is required.")`. Also moved `import os` and `import magic` to module top.
5. `server/apps/core/money.py`: `format_inr_paise(-5)` returned `"INR -0.05"`; negative paise is now rejected. `rupees_to_paise("abc")` raised `decimal.InvalidOperation`; now raises a clear `ValueError`. `NaN`/`Infinity` inputs are rejected.
6. `server/apps/core/apps.py`: removed the dead `ready()` hook that imported a nonexistent `.signals` module (silently swallowed by `try/except ImportError`).
7. `server/apps/core/views.py`: healthz DB probe now also catches `InterfaceError`, not just `OperationalError`.
8. `server/apps/accounts/management/commands/seed.py`: "Created sample price for Category object (1)" → now uses the slug (e.g. `engineering`).
9. `client/nginx.conf`: `X-Frame-Options` aligned with `vercel.json` (`DENY` instead of `SAMEORIGIN`); the `/health` location now proxies to the Django `/healthz` endpoint instead of returning a canned string.
10. `server/server/celery.py`: removed the unused `debug_task` (printed the request; never scheduled, never referenced).

### Known remaining issues (tracked, not fixed in this pass)

1. **Resolved 2026-12-15 (follow-up 2).** `Category.clean()` / `Skill.clean()` / `Subcategory.clean()` emit duplicate/conflicting messages when `full_clean()` runs (e.g. "This field cannot be blank." plus "Name is required."). The model clean checks partly duplicate field-level validation.
2. **Resolved 2026-12-15 (follow-up 2).** `.env.example` ships `EMAIL_URL=console://`, so a production deployment without a real SMTP `EMAIL_URL` would use the console backend (Django deploy check flags `mail.E001`).
3. **Resolved 2026-12-15 (follow-up 2).** `seed` does `User.objects.get(email="subadmin@twodots.local")` and will crash with `DoesNotExist` if that user is missing.
4. **Resolved 2026-12-15 (follow-up 2).** `server/settings/test.py` overrides storage to a `BASE_DIR/test_media` path that does not exist (only matters if file storage is used in tests).
5. ~~Full `docker compose up` still cannot be executed in this environment (no Docker daemon; image pulls blocked).~~ **Resolved 2026-12-15:** Docker daemon was available; the blocker was upstream MinIO image discontinuation. Full stack now verified (see follow-up section).

### Documentation updates

- `docs/ARCHITECTURE.md` §13.2 rewritten to match the actually implemented environment variables.
- `docs/ARCHITECTURE.md` §13.5 added: environment selection (`dev` / `prod` / `test`), what selects each, and the required variables per environment.

## Verification after fixes

- `pytest` — 23 passed.
- `ruff check apps server tests manage.py` — all checks passed.
- `python -m compileall apps server` — OK.
- `python manage.py check` — no issues.
- `docker compose config` — valid; worker/beat now resolve `ALLOWED_HOSTS`; minio-init entrypoint resolves real values.

## 2026-12-15 follow-up — MinIO discontinuation and full Compose verification

### Root cause (evidence)

- `minio/minio` on Docker Hub returns `404 object not found` via the Hub API; `docker pull` fails with "pull access denied ... repository does not exist" on any machine, logged in or not. This is not a local network, login, or registry-proxy problem.
- Upstream `github.com/minio/minio` was archived on 2026-04-25. Its README states the community edition is now "source-only" and no longer distributes prebuilt binaries or container images; the successor product is AIStor (license-key download from min.io / subnet.min.io).
- Correction to an earlier suggestion in this session: switching to `quay.io/minio/minio:RELEASE.2024-12-13...` did not work (401) because those public Quay repos/tags do not exist. Registry-switching cannot fix an upstream discontinuation. That suggestion was wrong and has been superseded by this section.

### Decision (local development only)

- `docker-compose.yml` `minio` service now uses `alpine/minio:RELEASE.2025-10-15T17-29-55Z` pinned by digest (`sha256:cf23643a...`), a community build compiled from the last release source (multi-arch). It is used only for local development with synthetic data.
- Production storage is unchanged: AWS S3 via the same settings (`MINIO_ENDPOINT`/`MINIO_ACCESS_KEY`/`MINIO_SECRET_KEY`/`MINIO_BUCKET`). No application code changes were needed because the interface is S3 via boto3/django-storages.
- Rejected alternatives, for the record:
  - Build MinIO from source in Compose: possible (archived repo, `go install`), but slow to build, still unmaintained upstream, and adds build complexity for a dev-only service.
  - AIStor Free / `quay.io/minio/aistor/minio`: requires requesting a license key (subnet.min.io) and uses a commercial registry; adopting a new licensed dependency needs explicit approval (AGENTS.md §2.2). Revisit only if the team wants it.
  - Other S3 servers (SeaweedFS/Garage/LocalStack): presigned-POST compatibility differs; switching the dev storage engine for a discontinuation that does not affect production S3 is unnecessary churn.
- Risks accepted for local dev only: third-party image maintainer; binary reports `DEVELOPMENT.GOGET` (built from source at that release); upstream archived so no security updates — mitigated by dev-only/synthetic-data use, digest pinning, and production remaining on AWS S3. Revisit at Phase 8 hardening.

### Additional fixes in this follow-up

1. `minio-init` no longer needs the `mc` image: it now runs the server image with `python manage.py ensure_bucket` (`apps/core/management/commands/ensure_bucket.py`, new) using boto3; idempotent, waits for the server, creates the bucket only if missing.
2. MinIO healthcheck uses busybox `wget` (the community image has no `curl`): `wget -q -O /dev/null http://localhost:9000/minio/health/live`.
3. MinIO service runs as `user: root` locally: the community image's non-root `minio` user cannot write to a fresh root-owned named volume ("file access denied" on `/data/.minio.sys`). Local dev only.
4. `client/Dockerfile` healthcheck fixed: was `wget --spider http://localhost/` — busybox `wget` lacks GNU flags and `localhost` resolves to IPv6 `::1` where nginx does not listen, so the container was permanently `unhealthy` despite serving traffic. Now `wget -q -O /dev/null http://127.0.0.1/`.
5. Phase 1 scaffolding cleanup: `employees`/`employers` models existed but were unregistered dead code with invented fields (`location`, `is_visible`, `is_profile_confirmed`). Models were aligned to `docs/ARCHITECTURE.md` §6.2/§6.3 minimal shells, apps registered in `INSTALLED_APPS`, migrations generated and applied (`employees/0001_initial`, `employers/0001_initial`). Registration endpoints (Phase 1 task 1.1) are NOT yet implemented.

### Verification (executed 2026-12-15)

- `docker compose up -d --build` — full stack up: postgres/redis/minio/client healthy; api/worker/beat running; `minio-init` created bucket `twodots`.
- `curl http://localhost:8000/healthz` → 200 `{"status": "ok", "database": "ok", "debug": false}`; same via client nginx `/api/v1/healthz`; client root `/` → 200; MinIO `/minio/health/live` → 200.
- S3 round-trip against local MinIO (boto3): list buckets shows `twodots`; PUT/GET object OK; presigned POST upload → HTTP 204; presigned GET download OK. (Smoke objects deleted afterwards.)
- `pytest` — 23 passed. `ruff check apps server tests manage.py` — all checks passed. `manage.py check` — no issues. `makemigrations --check` — no changes detected. Migrations for employees/employers applied (verified via `showmigrations` in the api container).

### Discrepancies corrected in this follow-up

| # | Discrepancy | Resolution |
|---|---|---|
| D1 | Assumed `minio/minio` / `minio/mc` (and later Quay tags) were pullable; upstream discontinued them | Pinned community `alpine/minio` for local dev; documented in ARCHITECTURE §10/§18.1 |
| D2 | `minio-init` depended on the discontinued `mc` image | Replaced with `manage.py ensure_bucket` on the server image |
| D3 | Healthchecks assumed GNU `curl`/`wget --spider` and IPv4 `localhost` | busybox-compatible `wget` on `127.0.0.1` (minio + client) |
| D4 | MinIO non-root user vs root-owned fresh volume | `user: root` for local-dev MinIO service only |
| D5 | ARCHITECTURE §18.1 listed a `db` service and omitted `minio-init` | Corrected service list |
| D6 | ARCHITECTURE §5 layout presented target tree as current | Added implementation-status note (Phase 0 done; Phase 1 shells; placeholders) |
| D7 | Unregistered `employees`/`employers` scaffolds with invented fields | Aligned to ARCHITECTURE §6.2/§6.3 shells, registered, migrated |

## 2026-12-15 follow-up 2 — remaining Phase 0 clean-up completed

All four previously tracked issues (see "Known remaining issues" items 1–4) are now fixed. Phase 1 remains parked until explicitly requested.

### Fixes

1. **Model `clean()` message duplication** (`apps/catalog/models.py`, `apps/pricing/models.py`):
   - Catalog models now share a `_check_name()` helper that rejects only whitespace-only names — the one case field validation (`blank=False`) misses. Empty name/slug/category errors come solely from fields, so `full_clean()` no longer emits duplicate messages.
   - `ProfilePrice.clean()` now enforces only business rules fields cannot express: scope consistency (unchanged), price > 0 (zero check; negatives are field errors), INR-only currency (non-empty check). The duplicated "effective from is required" check was removed (field handles it).
2. **Console email in production** (`server/server/settings/prod.py`, `docker-compose.yml`, `.env.example`):
   - `prod` settings now fail fast unless `EMAIL_URL` has an `smtp*` scheme, unless `ALLOW_CONSOLE_EMAIL=true` is set explicitly. Local Compose (`api`/`worker`/`beat`) sets that flag for the local-only stack; real deployments must provide an SMTP URL. This prevents silently dropped password-reset mail (previously Django deploy check `mail.E001`).
3. **Seed robustness** (`apps/accounts/management/commands/seed.py`): the user loop now keeps created/existing users in a dict; the separate `User.objects.get(email="subadmin@twodots.local")` (crash-prone) was removed.
4. **Test media path** (`server/server/settings/test.py`, `.gitignore`): settings now create `BASE_DIR/test_media` at import (`mkdir(parents=True, exist_ok=True)`) and reference it via `TEST_MEDIA_ROOT`; `server/test_media/` added to `.gitignore`.

### Tests added (+7, now 30 passing)

- `test_prod_settings_reject_console_email`, `test_prod_settings_allow_console_email_when_flagged` (subprocess, mirroring the existing fail-fast test).
- `test_seed_command_idempotent` — runs `seed` twice, asserts no duplicate users/categories/skills.
- `test_category_blank_name_field_message_only`, `test_category_whitespace_name_rejected_by_clean`, `test_subcategory_without_category_field_message_only`, `test_profile_price_zero_and_negative_messages` — assert single, correct messages (note: FK missing-value message is "This field cannot be null.").

### Verification (executed 2026-12-15)

- Manual prod checks: without the flag, `django.setup()` under `server.settings.prod` with `EMAIL_URL=console://` raises `ValueError: EMAIL_URL must be an SMTP URL in production...`; with `ALLOW_CONSOLE_EMAIL=true` it succeeds.
- `pytest` — **30 passed**. `ruff check apps server tests manage.py` — all checks passed.
- `docker compose up -d --build api worker beat` — recreated with the new settings/env; all services up (`/healthz` 200, beat started cleanly, confirming the opt-in env reaches every Python service); client/minio/postgres/redis remain healthy.

### Documentation updated

- `docs/ARCHITECTURE.md` §13.2 (`EMAIL_URL` row) and §13.5 (`prod` row): fail-fast now covers non-SMTP email unless `ALLOW_CONSOLE_EMAIL=true` (local Compose only).
- `docs/IMPLEMENTATION_PLAN.md` §16 item 5: clean-up completion noted.
- `.env.example`: `ALLOW_CONSOLE_EMAIL=false` documented under Email.
- This file: issues 1–4 marked resolved.

## 2026-12-17 — Phase 0 remediation

Scope: the A1-A11 drift audit follow-up. All applicable items were fixed;
future-phase models/endpoints were explicitly not implemented.

### Fixed in this pass

1. **FK `on_delete` behavior (A1-1):** `Subcategory.category` is now
   nullable with a custom `on_delete` (`deactivate_subcategories_on_category_delete`)
   that deactivates (not deletes) referencing `Subcategory` rows
   (`is_active=False`) and severs their `category` FK (set to `NULL`).
2. **FK `on_delete=PROTECT`:** `ProfilePrice.category`, `ProfilePrice.subcategory`,
   `SubadminProfile.user`, `EmployeeProfile.user`, `EmployerProfile.user`.
3. **DB-level constraints (A9-3, partial):** `CheckConstraint`s on
   `ProfilePrice` (scope_type valid; `price_paise > 0`; `currency = 'INR'`;
   scope/references consistency) and on
   `EmployeeProfile.expected_salary_paise`
   (null or > 0).
4. **Pagination (A6-2):** `apps.core.pagination.TwodotsPagination`
   (default 20, max 50, `?page_size=` clamped to 50).
5. **JWT removal (A8-1, E-15):** SimpleJWT removed from
   `INSTALLED_APPS`, `DEFAULT_AUTHENTICATION_CLASSES`, settings
   (`SIMPLE_JWT` block removed), and `server/requirements.txt`.
6. **Dependency/config hygiene (A9-1, A9-2, E-14, E-17):** `django-health-check`
   removed from requirements; `default_app_config` removed from
   `apps/accounts/__init__.py` and `apps/core/__init__.py`.
7. **Duplicate health endpoint (A7-2, E-13):** `/api/v1/healthz` route and
   `ApiHealthzView` removed; `/healthz` is canonical; `client/vercel.json`
   gained a `/healthz` rewrite.
8. **Vestigial media settings (A9-3):** `MEDIA_URL`/`MEDIA_ROOT` removed
   from `server/server/settings/base.py`.
9. **Local `.env` sync (A9-4, E-18):** added `USE_LOCAL_CACHE`,
   `CELERY_TASK_ALWAYS_EAGER`, `CSRF_TRUSTED_ORIGINS`, `ALLOW_CONSOLE_EMAIL`.
10. **0-byte `server/db.sqlite3` removed (A9-5); accounts migration header
    normalized to Django 6.1.4.

### Tests

- New `server/tests/test_phase0_remediation.py` (13 tests): subcategory
  nullable + category-delete deactivation; `ProtectedError` for
  `ProfilePrice` scope FKs and user FKs; DB constraint violations
  (zero price, non-INR currency, scope/reference mismatch, zero salary);
  pagination default/max; `/api/v1/healthz` now 404.
- `test_api_healthz` removed; `test_subcategory_without_category_field_message_only`
  replaced by `test_subcategory_without_category_is_valid` (category is
  now nullable by design).

### Verification (executed 2026-12-17)

- `pytest` — **42 passed**.
- `manage.py check` — no issues.
- `makemigrations --check --dry-run` — no changes detected.
- `ruff check apps server tests manage.py` — all checks passed.

### Documentation updated

- `docs/ENGINEERING_CONTEXT.md` — rewritten/updated (remediation audit,
  known drift, Phase 1 readiness decisions, OQ decisions, task
  prerequisites, AuditLog design, updated issue register).
- `docs/ARCHITECTURE.md` — §6.4 resolved-behavior note; §11.1 cookie/CSRF
  note; §5 implementation status; §6.1 SubadminProfile note.
- `docs/IMPLEMENTATION_PLAN.md` — Phase 0 remediation subsection.
- `docs/OPEN_QUESTIONS.md` — decision log entries (2026-12-17).
- `client/vercel.json` — `/healthz` rewrite.
