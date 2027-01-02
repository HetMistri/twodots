# Twodots — Production Compose and Deployment Runbook

**Scope:** the six-service Docker Compose runtime on a single EC2 host
(`docker-compose.prod.yml`, `prod.sh`, `deploy.sh`) and the environment
contract behind it.

**Relationship to other docs:** this runbook covers the Compose/deploy runtime.
AWS provisioning, IAM, buckets, networking, and the long-range architecture
plan remain in `docs/infra/twodots-aws-production-ap-south-1.md` and
`docs/ARCHITECTURE.md`. This document does not replace them.

**Status:** configuration and documentation only. No deployment, production
migration, container build/start, or AWS change was performed for this update.
All values below are operational guidance, not evidence that a live deployment
has been verified.

---

## 1. Topology and exposed ports

### Production Compose (`docker-compose.prod.yml`)

```
Internet / Vercel SPA
      |
   Caddy :80/:443 (public; 443/udp for HTTP/3)
      |  internal Compose network
 +----+----+----+----+----+
 |api |worker|beat|postgres|redis|
 +----+----+----+----+----+
      |
  S3 (EC2 instance profile)
```

* Services: `postgres`, `redis`, `api`, `worker`, `beat`, `caddy` — exactly six.
* The frontend is hosted on Vercel and is **not** a Compose service in either
  compose file. Do not add a client/frontend service.
* Vercel rewrites `/api/*` to the API origin. Trailing-slash API paths need
  explicit rewrites (`/api/v1/auth/csrf/`, `/api/v1/tickets/`) ahead of the
  general `/api/:path*` rule; follow that pattern when adding new
  trailing-slash endpoints.
* Only Caddy publishes host ports (`80/tcp`, `443/tcp`, `443/udp`). API,
  worker, beat, Postgres, and Redis have no host ports.
* API listens on `0.0.0.0:8000` inside the Compose network; Caddy proxies to
  `api:8000`.
* Static files are collected to the named `staticfiles` volume and mounted
  read-only into Caddy at `/srv/static`; the Caddyfile serves them via
  `handle_path /static/*` (see §6).

### Development Compose (`docker-compose.yml`)

* Services: `postgres:16-alpine`, `redis:7-alpine`, `minio`, `api`, `worker`,
  `beat` — six long-running services — plus a one-shot `minio-init` container
  (`manage.py ensure_bucket`) that seeds MinIO buckets on startup. No Caddy,
  no frontend service.
* MinIO replaces Caddy as the local object-storage service in development.

---

## 2. Environment contract (who reads what)

`docker-compose.prod.yml` uses one shared backend environment for `api`,
`worker`, and `beat`. The production example (`.env.production.example`) is the
template for the host `.env` (or the SSM parameter consumed by `deploy.sh`).

| Variable | Consumed by | Notes |
|---|---|---|
| `DJANGO_SECRET_KEY` | Compose → `prod.py` | Required; fail fast if missing. |
| `DEBUG` | Compose (`${DEBUG:-false}`) + `prod.sh` validation | Compose passes it; `prod.py` forces `False`. `prod.sh` requires `.env` to contain `DEBUG=false`. |
| `ALLOWED_HOSTS` | Compose → `prod.py` | Default `api.twodots.careers,127.0.0.1`. **`127.0.0.1` is required**: the api healthcheck (and `prod.sh`'s in-container fallback probe) requests `http://127.0.0.1:8000/healthz`; without it Django returns 400 DisallowedHost, the api never becomes healthy, and Caddy (`depends_on: service_healthy`) never starts. The probe now sends `X-Forwarded-Proto: https` to avoid a 301 redirect from `SECURE_SSL_REDIRECT=true` + `SECURE_PROXY_SSL_HEADER`: without that header, Django returns 301 to `https://127.0.0.1:8000/healthz`, which fails against Gunicorn's plain HTTP port with `ssl.SSLError: WRONG_VERSION_NUMBER`. A host `.env` that sets `ALLOWED_HOSTS` must include `127.0.0.1` — check the live `/opt/twodots/.env` on the server before deploying (it is not a secret value, but do not print the rest of that file). |
| `CORS_ALLOWED_ORIGINS` | Compose → `prod.py` | Required by `prod.py` (or `VERCEL_ORIGIN`). Comma-separated exact origins (`https://twodots.careers`). |
| `CSRF_TRUSTED_ORIGINS`, `VERCEL_ORIGIN` | Compose pass-through → `base.py`/`prod.py` | Optional; Compose passes them through empty by default. Empty CSRF list falls back to `CORS_ALLOWED_ORIGINS`; `VERCEL_ORIGIN`, when set, is appended to both lists. |
| `POSTGRES_DB/USER/PASSWORD` | Postgres service + Compose | Compose builds `DATABASE_URL` from these. The password must be **URL-safe** (letters, digits, `- _ . ~`); Compose does not percent-encode it. See §3. |
| `REDIS_PASSWORD` | Compose | Compose derives `REDIS_URL` (cache, DB 0), `CELERY_BROKER_URL` (broker, DB 0), and `CELERY_RESULT_BACKEND` (results, DB 1). All three are read by `base.py`; do not remove any. Broker and results must stay on different DBs. The password must likewise be **URL-safe** (same rule as PostgreSQL; see §3). |
| `S3_BUCKET_NAME` | Compose | Canonical bucket input. Compose maps it to `AWS_STORAGE_BUCKET_NAME` and `MINIO_BUCKET` (the names `settings.py` reads). Use a globally unique name. |
| `AWS_REGION` | Compose + boto3/CLI + `prod.sh`/`deploy.sh`/CI | **Single canonical source.** Compose derives `AWS_DEFAULT_REGION` (boto3/CLI) and `AWS_S3_REGION_NAME` (Django storage; `base.py` precedence is `AWS_S3_REGION_NAME` > `AWS_REGION` > `AWS_DEFAULT_REGION`) from it, so all three match. A legacy host `.env` setting only `AWS_DEFAULT_REGION` still works via the nested fallback, but new deployments set only `AWS_REGION`; never set both to different values. |
| `MINIO_ENDPOINT`, `MINIO_PUBLIC_ENDPOINT`, `MINIO_ACCESS_KEY`, `MINIO_SECRET_KEY`, `MINIO_USE_SSL` | Compose → settings | Optional. Empty endpoint means AWS S3 via the instance profile. MinIO is supported by `server/apps/core/storage.py` when an endpoint is set. Current settings force TLS for S3 and honor `MINIO_USE_SSL` only for an explicit MinIO endpoint. |
| `EMAIL_URL`, `DEFAULT_FROM_EMAIL`, `SUPPORT_EMAIL`, `FRONTEND_URL` | Compose → `base.py`/`prod.py` | Required email settings. `prod.py` fails fast unless `EMAIL_URL` is `smtp://...` (or console mode, which Compose forces off). API, worker, and beat all receive them. |
| `RAZORPAY_KEY_ID/SECRET/WEBHOOK_SECRET` | Compose → settings | Server-side only. |
| `ML_MODEL_NAME`, `ML_MODEL_CACHE_DIR` | Compose → settings | Model cache is the shared `model_cache` volume. |
| `DJANGO_SETTINGS_MODULE`, `SECURE_SSL_REDIRECT`, `ALLOW_CONSOLE_EMAIL` | Compose (fixed) | Do not rely on overrides in `.env`; Compose hardcodes the production values. Note: `SECURE_SSL_REDIRECT=true` combined with `SECURE_PROXY_SSL_HEADER` causes plain-HTTP healthcheck requests (without `X-Forwarded-Proto: https`) to receive a 301 redirect to the HTTPS URL, which fails against Gunicorn's plain HTTP port. The healthcheck probe now includes the `X-Forwarded-Proto: https` header to avoid this. |

Secrets: keep `.env` at mode `0600`, owned by the deploy user. Anyone with
Docker socket/root access can read container environment via `docker inspect`,
so treat Docker access as root-equivalent and prefer SSM Parameter Store
(SecureString) or Secrets Manager for secrets where the deployment model allows.
Do not put secrets in images, Compose files, or logs.

> A local, git-ignored `.env.production` exists in the working tree. `prod.sh`
> and `deploy.sh` use `.env`; I did not read or modify `.env.production`.
> Confirm which file is authoritative and remove/rotate any stale copy that
> might be deployed accidentally.

---

## 3. Database URL and password encoding

`DATABASE_URL` is built by Compose as:

```
postgres://${POSTGRES_USER}:${POSTGRES_PASSWORD}@postgres:5432/${POSTGRES_DB}
```

`django-environ` parses this URL. A raw password containing `@`, `/`, `:`, `?`,
or `#` changes the userinfo/host/port/path and breaks authentication (verified:
`@`/`/` produce host/port parse errors; `%40`/`%3A` decode correctly with
django-environ). Compose has no percent-encoding function, so the reliable
current rule is:

1. Generate a URL-safe password, e.g.:
   `openssl rand -base64 32 | tr -dc 'A-Za-z0-9' | head -c 32`
2. Or, if a reserved character is unavoidable, use the recommended settings
   change: build `DATABASES["default"]` from `POSTGRES_HOST/PORT/NAME/USER/
   PASSWORD` in `base.py` instead of a URL. That removes interpolation entirely
   and is the preferred long-term fix (backend owner).

`DATABASE_URL` is intentionally not present in `.env.production.example`;
Compose owns it. If you run `manage.py` outside Compose, set `DATABASE_URL`
yourself and percent-encode the password (django-environ decodes `%XX`).

The current `base.py` still consumes `DATABASE_URL`; the settings-level fix
above is a follow-up, not applied in this infrastructure change.

The same raw-interpolation rule applies to Redis: Compose builds
`redis://:${REDIS_PASSWORD}@redis:6379/{0,1}` URLs for the cache, broker, and
result backend, and does not percent-encode the password. A `REDIS_PASSWORD`
containing `@`, `/`, `:`, `?`, or `#` corrupts those URLs (the `redis-server
--requirepass` value itself would accept them, but Django/Celery could not
parse the result). Generate it the same URL-safe way as the PostgreSQL
password. (The SMTP password inside `EMAIL_URL` is different: there you
percent-encode reserved characters yourself, because `django-environ`
decodes `%XX` when parsing the URL.)

---

## 4. Deploy order and `collectstatic`

Current `prod.sh` order (as read): preflight → fetch/checkout → start Postgres
→ `pg_isready` → `pg_dump -Fc` → `pg_restore -l` validation → optional S3
upload/size check → build → `migrate` (one-shot API) → chown model cache →
`up -d` → API health → cron install → initial backup.

**Static assets:** the API command currently runs
`python manage.py collectstatic --noinput` before starting Gunicorn, on every
API container start, writing to the shared `staticfiles` volume that Caddy
mounts read-only. This is intentional for now because `prod.sh` has no
collectstatic step and Caddy must serve the same files. `collectstatic` is
idempotent, but it re-walks static on each API start.

If the `prod.sh` owner wants to move it to the deploy step, the exact order is:

```
build -> migrate -> chown model cache -> collectstatic (one-shot api)
       -> up -d -> health
```

with the one-shot command:

```
docker compose --env-file .env -f docker-compose.prod.yml \
  run --rm --no-deps api python manage.py collectstatic --noinput
```

and removal of the `collectstatic` line from the API command. Two caveats:

* Extend the chown step to `/app/staticfiles` as well as
  `/app/.cache/huggingface` (current step 11 chowns only the model cache), or
  ensure the named volume is owned by `appuser`, otherwise a root-owned volume
  can make `collectstatic`/Gunicorn fail with permission denied.
* The one-shot uses the same image and default `appuser`, so the static volume
  ownership matches the long-running API.

If this is not changed, keeping `collectstatic` in the API command is correct
and guarantees static assets exist before Gunicorn accepts traffic and before
Caddy starts (Caddy `depends_on: api: service_healthy`).

No production migration was run for this change.

---

## 5. Services, healthchecks, and operational notes

| Service | Runtime | Healthcheck | Notes |
|---|---|---|---|
| `postgres` | `postgres:16-alpine`, named volume | `pg_isready -U $POSTGRES_USER -d $POSTGRES_DB` | No host port. `restart: unless-stopped`. `base.py` sets `CONN_MAX_AGE=60` and `connect_timeout=10`; no arbitrary pool/limits added. Named volume is not a backup. |
| `redis` | `redis:7-alpine`, AOF on, `--requirepass`, `--maxmemory 256mb --maxmemory-policy noeviction` | Authenticated `redis-cli -a "$REDISCLI_AUTH" --no-auth-warning ping` | No host port. `noeviction` is intentional: eviction can drop Celery broker/result messages. If memory fills, writes fail rather than evict; alert and measure before raising `maxmemory`. Do not switch the broker to `allkeys-lru/lfu`. |
| `api` | Build `./server`; collectstatic + Gunicorn | `GET http://127.0.0.1:8000/healthz` with `X-Forwarded-Proto: https` (PostgreSQL only) | 3 sync workers, `--timeout 90`, `--graceful-timeout 30`, `stop_grace_period 40s`, `start_period 60s` (collectstatic runs first). No host port. `/healthz` checks DB only, not Redis, to avoid restarting the API on a transient Redis blip; worker/beat probes cover the broker. **The probe's Host is `127.0.0.1`, so `ALLOWED_HOSTS` must contain `127.0.0.1`** (compose default and `.env.production.example` do); otherwise Django returns 400 DisallowedHost and the api never becomes healthy, which also blocks Caddy. The probe must include the `X-Forwarded-Proto: https` header because `SECURE_SSL_REDIRECT=true` + `SECURE_PROXY_SSL_HEADER` would otherwise return a 301 redirect to the HTTPS URL, which fails against Gunicorn's plain HTTP port with `ssl.SSLError: WRONG_VERSION_NUMBER`. `127.0.0.1` is now unconditionally appended to `ALLOWED_HOSTS` (compose line 97) rather than relying on the default, so a host `.env` value cannot accidentally drop it. |
| `worker` | Celery worker, `--concurrency=2`, `--max-tasks-per-child=1000` | `celery -A server inspect ping` | Shared `model_cache` volume. Concurrency 2 is intentional (ML inference is memory-heavy); do not raise without profiling. Warm shutdown allowed 60s. |
| `beat` | Celery beat, schedule in `beat_data` | **None (intentional)** | Beat is not a worker and does not answer `inspect ping`; a PID check would be liveness-only and with `init: true` PID 1 is the init wrapper. Monitor logs/Celery events and enforce exactly one beat container. Do not scale beat: duplicate schedulers duplicate periodic tasks. `stop_grace_period 30s`. |
| `caddy` | `caddy:2`, ports 80/443/443-udp | Docker/DNS/HTTPS checks externally | Depends on API healthy. Mounts `Caddyfile` (ro), `staticfiles` (ro), `caddy_data`, `caddy_config`. Only public entry point. |

**Redis/Celery notes**

* AOF is enabled; expect it to grow with the dataset and be truncated/rewritten
  by Redis. Results have a Celery default expiry (typically 1 day; verify in
  settings/worker if changed), so DB 1 should not grow forever, but monitor it.
* `noeviction` protects the broker. Memory pressure manifests as write errors,
  not silent message loss. Alert on memory usage approaching `maxmemory` and
  on `evicted_keys` (should be zero for the broker).
* Worker concurrency and beat scheduling are not increased arbitrarily. Scale
  the worker only after profiling; scale the EC2 instance as a whole before
  adding containers.

**Healthcheck limitation:** the Redis probe was not live-tested in this
environment (`redis-cli`/`redis-server` are not installed here, and container
start/exec was not authorized). Verify on the first real deploy with:

```
docker compose exec redis redis-cli -a "$REDISCLI_AUTH" --no-auth-warning ping
```

using the host's `REDIS_PASSWORD` without printing it, e.g. read it into the
shell environment rather than the command line.

---

## 6. Static files and Caddy

* `collectstatic` writes to `/app/staticfiles` (named `staticfiles` volume).
  Caddy mounts the same volume at `/srv/static` read-only.
* **The Caddyfile now serves `/static/` from `/srv/static`.** Verified in the
  current `Caddyfile` (Caddy workstream; not modified by this
  infrastructure change):

  ```caddyfile
  handle_path /static/* {
      root * /srv/static
      file_server
  }
  ```

  inside the `api.twodots.careers` site block, with everything else in a
  `handle { reverse_proxy api:8000 ... }` block. `handle_path` strips the
  `/static` prefix, so `/static/admin/css/base.css` is served from
  `/srv/static/admin/css/base.css`. This route is required: with
  `DEBUG=False`, Django/gunicorn do not serve static files, so without it
  admin and static assets would 404. Keep this route and the compose
  `staticfiles:/srv/static:ro` mount in sync if either changes. (The Caddy
  workstream reported `caddy validate`/`adapt` PASS for this file; that was
  not re-run as part of this compose/env/docs change.)
* `server/server/settings/base.py` currently sets `STATIC_URL = "static/"`
  (relative) in the working tree. Django's `{% static %}` would then emit a
  relative URL that resolves incorrectly under paths like `/admin/login/`.
  It should be `"/static/"`. This is server settings (backend owner); `base.py`
  is being modified concurrently, so verify the final value before shipping.
  Even with `"/static/"`, the Caddy static route above is still required.
* If static serving is later added to the API (for example WhiteNoise), remove
  or coordinate the Caddy route to avoid duplicate/conflicting handlers. Not
  done here.

---

## 7. Resources, monitoring, and logging

### Resources (no arbitrary limits)

No per-service `deploy.resources` limits are set on purpose. The EC2 instance
type was not confirmed. Starting assumption:

* **t3.large / 8 GiB** is the practical minimum for the full stack with the ML
  worker; **t3.medium / 4 GiB** is tight. Measure before changing.
* Rough RSS assumptions (not guarantees): API 3 Gunicorn workers ~150–300 MB
  each; worker with MiniLM/torch ~0.8–1.5 GB; beat ~100–200 MB; Postgres
  ~200–500 MB plus working set; Redis up to 256 MB `maxmemory` plus overhead;
  Docker/daemon/OS ~0.5–1 GB. The sum can approach 4–6 GB, which is why 8 GiB
  of headroom is assumed. CV/ML spikes and page cache matter; use swap only as
  a safety net, not as a substitute for RAM.
* Disk: EBS for Postgres data, Docker images/layers/build cache, bounded
  json-file logs, `staticfiles`, and `model_cache`. Monitor disk/inodes. Host
  builds can consume significant space; prune only with approval and after
  confirming no active build.

### Monitoring recommendations

* Host: CPU, memory, disk/inodes, load, and (for T-family) CPU credit balance.
* Docker: container restarts, health status, and log volume.
* API: error rate, latency, timeouts, and application exceptions.
* PostgreSQL: connections, storage growth, slow queries, backup health.
* Redis: memory vs `maxmemory`, `evicted_keys` (expect zero), keys per DB.
* Celery: queue depth, worker heartbeat/health, failed/retried tasks; beat log
  execution and any duplicate-scheduler signs.
* Backups: job success/failure and age of the last successful dump; restore-drill
  evidence separately.
* AWS: billing budget/alarms and ALB-free single-instance status checks.
* Do not invent SLOs; use approved requirements. Alert on Redis memory
  approaching the limit and on any broker evictions.

### Logging and sensitive data

* All six services use the `x-logging` anchor: `json-file`, `max-size: 10m`,
  `max-file: 3`. Keep the anchor when adding services.
* Do not log secrets, Razorpay secrets/payment payloads, CV contents, presigned
  URLs, or unnecessary personal data. Caddy redacts some auth headers but not
  query strings; never put secrets or presigned URLs in query strings.
* `docker inspect` exposes container environment variables (including secrets)
  to Docker/root users. Restrict Docker group/socket access, prefer SSM, keep
  `.env` at `0600`, and move secrets to SSM/Secrets Manager where feasible.
* Application logs should not contain full CV contents or presigned URLs.

---

## 8. Backups, restore, and rollback

* `prod.sh` takes a verified pre-migration `pg_dump -Fc` (local, optionally
  uploaded to S3 with size verification) before running migrations. A daily cron
  dumps to S3 only when `BACKUP_BUCKET` is set; otherwise the cron is not
  installed. Named volumes are not backups.
* Restore drills are not part of this task and must be performed separately
  against a scratch database. A logical dump and an EBS snapshot protect
  different failure modes; neither replaces the other.
* Rollback: redeploy the previous commit (`prod.sh --sha <previous-sha>`) after
  the pre-migration dump is available. Schema rollback is not automatic; restore
  into a scratch database and validate before switching traffic. No production
  migration was run for this change.

---

## 9. Validation performed and limitations

Validated with synthetic values in `/tmp` (no real secrets; Compose was given
only the synthetic env file, and the Django check in step 4 exported the exact
resolved environment so settings' `read_env` could not substitute values from
any other `.env` file):

1. `docker compose --env-file /tmp/opencode/twodots-prod-synthetic.env -f
   docker-compose.prod.yml config -q` → exit 0.
2. `... config --services` → exactly `api beat caddy postgres redis worker`
   (six; no client/frontend).
3. Resolved-environment checks via `docker compose config --format json`
   (assertions on the rendered JSON; secret values were checked by boolean
   membership only and are not reproduced here):
   * `EMAIL_URL` and `DEFAULT_FROM_EMAIL` present on api/worker/beat.
   * `AWS_REGION` = `AWS_DEFAULT_REGION` = `AWS_S3_REGION_NAME` = `ap-south-1`
     (all derived from the single `AWS_REGION` input);
     `AWS_STORAGE_BUCKET_NAME` = `MINIO_BUCKET` = the synthetic bucket; no
     static AWS keys anywhere.
   * Region precedence variants: with only legacy `AWS_DEFAULT_REGION` set,
     all three render to that value; with both set to different values,
     `AWS_REGION` wins for all three; with neither set, all three default to
     `ap-south-1`. With `ALLOWED_HOSTS` unset, the rendered default is
     `api.twodots.careers,127.0.0.1`.
   * `MINIO_ENDPOINT`/`MINIO_PUBLIC_ENDPOINT` empty (S3 via instance profile).
   * `DATABASE_URL` renders to the `postgres` service host/DB from the
     `POSTGRES_*` parts; Redis URLs use DB 0 for cache/broker and DB 1 for
     results, all carrying the synthetic password.
   * `ALLOWED_HOSTS` on api/worker/beat contains both `api.twodots.careers`
     and `127.0.0.1` (the healthcheck requirement, §5).
   * `CSRF_TRUSTED_ORIGINS` and `VERCEL_ORIGIN` render empty (pass-through
     defaults, §2).
   * No host ports except Caddy 80/443 TCP and 443 UDP.
   * All six services use `json-file` 10m × 3.
   * `postgres` uses `pg_isready`, `redis` an authenticated ping, `api` the
     `127.0.0.1:8000/healthz` probe, `worker` Celery ping; `beat` has **no**
     healthcheck (documented, §5); Caddy depends on a healthy api.
   * `postgres:16*`, `redis:7*` with AOF + `noeviction`; worker
     `--concurrency=2` unchanged; api Gunicorn `--workers 3 --timeout 90`.
   * Missing `EMAIL_URL` → `config -q` exit 1 with a clear interpolation
     error naming the variable (likewise `S3_BUCKET_NAME`/`DEFAULT_FROM_EMAIL`
     are required interpolations).
4. `manage.py check --settings=server.settings.prod` (repo venv) using the
   exact resolved API environment from step 3 — with only two deviations
   needed to run without services: `DATABASE_URL` overridden to SQLite under
   `/tmp`, and the Redis host rewritten to `localhost` in the three Redis
   URLs → exit 0, "System check identified no issues". Resolved settings
   printed (non-secret): `ALLOWED_HOSTS=['api.twodots.careers',
   '127.0.0.1']`, `CORS_ALLOWED_ORIGINS=['https://twodots.careers']`,
   `CSRF_TRUSTED_ORIGINS=['https://twodots.careers']` (empty pass-through
   correctly falls back to CORS), `AWS_S3_REGION_NAME='ap-south-1'`,
   `STORAGE_BUCKET` = synthetic bucket, `MINIO_ENDPOINT=None`,
   `MINIO_USE_SSL=True`, SMTP mailer host parsed from `EMAIL_URL`. This
   validates settings/email/CORS/S3 shape, not a live deploy. (Note: with a
   partial environment instead of the exact resolved one, `base.py`'s
   `read_env` can fill gaps such as `MINIO_ENDPOINT` from the repo-root dev
   `.env` — another reason to deploy with the full compose-resolved env.)
5. django-environ parsing: raw `@`/`/` in a PostgreSQL password produce host/port
   parse errors; `%40`/`%3A` decode correctly. This supports the URL-safe
   password rule. Also verified: an empty `CSRF_TRUSTED_ORIGINS` parses to
   `[]` (then falls back to CORS), and the nested
   `${AWS_REGION:-${AWS_DEFAULT_REGION:-ap-south-1}}` interpolation behaves
   as documented in step 3.
6. `docker compose --env-file .env.example -f docker-compose.yml config -q`
   → exit 0 (the dev example remains a valid env file after the additions;
   the dev compose file itself was not modified), and the production compose
   file parses as YAML.

Not verified (requires approval/authorized environment): real EC2/ECS/ASG
(there is no such target here), AWS IAM/buckets, Caddy TLS/routes (the Caddy
owner reported `caddy validate`/`adapt` PASS for the current Caddyfile; not
re-run here), real SMTP delivery, a live Redis healthcheck (no
`redis-cli`/`redis-server` in the sandbox and container execution not
authorized), a live api healthcheck against a running container (the
`ALLOWED_HOSTS`/`127.0.0.1` and `X-Forwarded-Proto`/301 fix is verified at config +
settings level only, see steps 3–4), image builds/`up`, production migrations, and restore drills.
The live host `/opt/twodots/.env` was not read: whether its `ALLOWED_HOSTS`
already includes `127.0.0.1` and whether its region is set via `AWS_REGION`
must be checked on the server before deploying (§10).

Also note: the working tree contains concurrent edits by other owners to
`server/server/settings/base.py`, `Caddyfile`, `prod.sh`, `deploy.sh`, and
`.github/workflows/ci.yml`. This runbook reports their current state; it does not
modify those files. In particular, the `Caddyfile` now includes the `/static/`
route described in §6, while `base.py` still shows `STATIC_URL = "static/"` at
the time of writing — the latter still needs its owner (see §10).

---

## 10. Required changes in files owned by others (for routing)

* **Caddyfile** (Caddy owner): **done — no change required.** The `/static/`
  route serving `/srv/static` via `handle_path` is present (see §6). Only
  keep it in sync with the compose `staticfiles:/srv/static:ro` mount.
* **`server/server/settings/base.py`** (backend owner): set `STATIC_URL` to
  `"/static/"` (currently relative `"static/"`). Prefer building
  `DATABASES["default"]` from `POSTGRES_HOST/PORT/NAME/USER/PASSWORD` to
  remove the URL-encoding constraint (§3). Keep `AWS_REGION` as the single
  canonical region input: current code resolves
  `AWS_S3_REGION_NAME` > `AWS_REGION` > `AWS_DEFAULT_REGION`, and Compose now
  derives all three from `AWS_REGION`, so do not introduce a conflicting
  region variable.
* **`prod.sh`** (other owner): optional pre-up `collectstatic` step and command
  if it is removed from the API command (§4); extend step 11 to chown
  `/app/staticfiles` as well as `/app/.cache/huggingface`. If collectstatic stays
  in the API command, no change is required for correctness. Two further
  interactions to keep honest: (a) its in-container API fallback probe also
  requests `http://127.0.0.1:8000/healthz`, so it depends on the same
  `ALLOWED_HOSTS` containing `127.0.0.1` (§2/§5) — now satisfied by the
  documented example/default; the fallback probe also needs the `X-Forwarded-Proto: https` header to avoid the same 301/SSL issue; (b) `--require-worker-beat` will fail by design
  while `beat` has no Docker healthcheck (§5) — do not pass that flag unless
  an honest beat liveness check is added, as the default warn-only path
  intends.
* **`deploy.sh`** (other owner): **region now aligned — no change required
  for AWS.** It appends `AWS_REGION=$REGION`, which is exactly the canonical
  variable Compose now reads (deriving `AWS_DEFAULT_REGION` and
  `AWS_S3_REGION_NAME` from it). It also appends `S3_BUCKET_NAME` and
  `MINIO_BUCKET` with the same value; Compose requires `S3_BUCKET_NAME` and
  derives both settings names from it, so the appended `MINIO_BUCKET` is
  redundant but harmless. One pre-deploy check remains on the server (see
  next bullet): the host `.env`'s `ALLOWED_HOSTS` must include `127.0.0.1`.
* **CI** (other owner): comments referencing `AWS_STORAGE_BUCKET_NAME` as the
  Compose-required name are stale; Compose requires `S3_BUCKET_NAME` and derives
  the settings names. CI already ensures `S3_BUCKET_NAME`.
* **Local `.env.production`** (not read/modified): confirm `prod.sh`/`deploy.sh`
  use `.env`; remove/rotate any stale or secret-bearing copy that could be
  deployed accidentally.
* **Live host `.env` on the server** (`/opt/twodots/.env`, not read here):
  before the next deploy, confirm (without printing secrets) that
  `ALLOWED_HOSTS` includes `127.0.0.1` (required by the api healthcheck and
  `prod.sh` fallback probe, §5) — now enforced by compose, which unconditionally appends `127.0.0.1` — and that the healthcheck probe sends `X-Forwarded-Proto: https` to avoid the 301/SSL issue. Also confirm that `AWS_REGION` — not only a legacy
  `AWS_DEFAULT_REGION` — is the region set, or that both agree. `deploy.sh`
  appends `AWS_REGION` on each run; a stale `ALLOWED_HOSTS` line that sets
  only `api.twodots.careers` would silently override the compose default.