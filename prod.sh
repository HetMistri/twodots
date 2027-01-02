#!/usr/bin/env bash
#
# prod.sh — server-side deploy for the Twodots backend on the EC2 host.
#
# Run ON THE SERVER as the ubuntu user, from any directory (the script resolves
# and cd's to APP_DIR itself):
#
#   /opt/twodots/prod.sh
#   /opt/twodots/prod.sh --sha <commit-sha>
#   /opt/twodots/prod.sh --allow-placeholders --no-upload
#
# Order (mirrors deploy.sh and the CI deploy job; 15 steps):
#   1 CONFIG -> 2 FETCH/CHECKOUT -> 3 UP_DB -> 4 PG_ISREADY -> 5 PG_DUMP
#   -> 6 PG_RESTORE -> 7 S3_CP -> 8 HEAD_OBJECT -> 9 BUILD -> 10 MIGRATE
#   -> 11 CHOWN -> 12 UP -> 13 HEALTH -> 14 CRON_INSTALL -> 15 INITIAL_BACKUP
#
# Every pre-migration check (steps 3-8) happens before BUILD/MIGRATE. A failure
# in any of them aborts before the database is migrated.
#
# Safety properties:
#   - Never edits, creates, or deletes .env contents. It may tighten the file
#     mode to 0600 and verify ownership (see check_env_permissions); that is
#     metadata only. It never prints environment values.
#   - Takes a non-blocking flock on a lock file (no stale flag file; the kernel
#     releases the lock when the process exits). See acquire_lock().
#   - Refuses to run when Razorpay/EMAIL settings are placeholders unless
#     --allow-placeholders is passed (then it warns that checkout, payments,
#     and email are non-functional). Missing DJANGO_SECRET_KEY, DEBUG != false,
#     missing/non-SMTP EMAIL_URL, and weak secrets are hard failures.
#   - Refuses to deploy with tracked modifications or unexplained untracked
#     files unless --allow-dirty is passed. Never runs `git clean`.
#   - Validates --sha is a commit reachable from origin/main.
#   - Takes a verified pre-migration dump (SHA-256, pg_restore -l listing, and
#     optional S3 checksum+size verification) BEFORE any migration and aborts
#     before build/migrate if the dump, its listing, or the S3 object is
#     missing or has the wrong size/checksum.
#   - pg_restore -l is an archive table-of-contents listing, NOT proof that the
#     dump restores or that the application works. A scheduled restore test
#     (scratch database -> restore -> smoke checks -> drop) is documented in
#     the failure output; it is never automated against production during
#     rollback.
#   - Resolves containers through `docker compose ps -q`; it never hard-codes
#     a container name (it uses the Compose service name only).
#   - Refuses to run if Compose defines a client/frontend service (the
#     frontend is Vercel-only) and requires the six backend services.
#   - Is safe to re-run: every run takes a fresh pre-migration dump.
#   - Build is skipped when the target commit is unchanged and the backend
#     containers/images already exist; --build forces a cache-enabled build.
#   - api/worker/beat are checked for a shared explicit image tag. If Compose
#     is build-only (no image:), prod.sh reports that Compose will derive
#     separate build tags; it does not edit docker-compose.prod.yml.
#
# Requirements on the host: bash 4+, git, docker + Compose v2 plugin, flock,
# coreutils (sha256sum/base64), awk/df, curl (unless --skip-public-health),
# and the AWS CLI v2 only when an S3 upload is enabled. Installing
# /usr/local/bin/twodots-db-backup and /etc/cron.d/twodots-db-backup requires
# root; the script uses sudo when the current user is not root and those paths
# are not writable. On the EC2 host, ubuntu normally has sudo access.
#
# Environment overrides (defaults are the production paths):
#   APP_DIR, COMPOSE_FILE, ENV_FILE, DB_SERVICE, API_SERVICE, BACKUP_BUCKET,
#   AWS_REGION, BACKUP_CRON, BIN_DIR, CRON_DIR, LOG_DIR, LOCK_FILE,
#   EXPECTED_PUBLIC_URL, EXPECTED_DUMP_MB, MIN_IMAGE_FREE_MB,
#   DUMP_RETENTION_DAYS, RETAIN_DAYS, RETAIN_COUNT, GITHUB_TOKEN.
# GITHUB_TOKEN is used only if a plain `git fetch origin main` fails and the
# repository is private (deploy.sh used an ephemeral token that is not stored
# on the host). It is passed to git through environment-controlled git config
# (not argv), never printed, and never written to disk.
#
# Backup/retention notes:
#   - The pre-migration dump key includes a UTC timestamp and the PID, so
#     concurrent/rapid runs cannot overwrite each other.
#   - Uploads use `aws s3 cp --checksum-algorithm SHA256`; the returned
#     ChecksumSHA256 is compared with the local SHA-256 (base64). If S3 returns
#     a composite multipart checksum (base64-N), the object is downloaded once
#     to verify the full SHA-256. ETag/MD5 is never treated as proof for
#     multipart objects.
#   - The local dump is kept after a successful deploy by default (rollback
#     aid). --delete-dump-after-success removes it only after a successful
#     upload+health. Old local dumps older than DUMP_RETENTION_DAYS (default 7)
#     are pruned at the start of a run; this is a conservative /tmp cleanup,
#     not a substitute for the S3 backup.
#   - The generated backup script applies a conservative retention after a
#     verified upload: keep the newest RETAIN_COUNT dumps (default 14) and all
#     dumps newer than RETAIN_DAYS (default 30). Deletion is best-effort and
#     logged; if the instance role lacks s3:DeleteObject/s3:ListBucket for
#     retention, the backup itself still succeeds and the failure is warned.
#     The bucket lifecycle policy remains an additional, separate control.
#
# Cron notes:
#   - Exactly five cron fields are accepted (six-field formats are rejected).
#   - /etc/cron.d/twodots-db-backup is installed root:root 0644; the backup
#     script is root:root 0700; the log is root:root 0600 (system paths).
#   - If BACKUP_BUCKET becomes unset, the obsolete cron job is disabled by
#     preserving its content to $LOG_DIR/twodots-db-backup.cron.disabled and
#     removing /etc/cron.d/twodots-db-backup, with verification.
#   - The cron job runs as root with the EC2 instance role (no static keys) and
#     receives the same ENV_FILE/COMPOSE_FILE as prod.sh.
#
# Restore-test procedure (run on a schedule, NOT during an automated rollback):
#   1. Stop/avoid traffic to the target environment or use a scratch environment.
#   2. Create an isolated scratch database (never production):
#        docker compose ... exec -T postgres sh -lc \
#          'dropdb --if-exists -U "$POSTGRES_USER" twodots_restore_test && createdb -U "$POSTGRES_USER" twodots_restore_test'
#   3. Restore the dump into the scratch DB and run application smoke checks
#      (e.g. `python manage.py check`, key queries, login/health).
#   4. dropdb the scratch database.
#   This script never restores production automatically; app rollback does not
#   reverse migrations, so DB recovery is a separate, deliberate operation.

set -Eeuo pipefail
IFS=$'\n\t'
umask 077

APP_DIR="${APP_DIR:-/opt/twodots}"
COMPOSE_FILE="${COMPOSE_FILE:-docker-compose.prod.yml}"
ENV_FILE="${ENV_FILE:-}"
DB_SERVICE="${DB_SERVICE:-postgres}"
API_SERVICE="${API_SERVICE:-api}"
BACKUP_BUCKET="${BACKUP_BUCKET:-}"
AWS_REGION="${AWS_REGION:-ap-south-1}"
BACKUP_CRON="${BACKUP_CRON:-17 2 * * *}"
BIN_DIR="${BIN_DIR:-/usr/local/bin}"
CRON_DIR="${CRON_DIR:-/etc/cron.d}"
LOG_DIR="${LOG_DIR:-/var/log/twodots}"
LOCK_FILE="${LOCK_FILE:-}"
EXPECTED_PUBLIC_URL="${EXPECTED_PUBLIC_URL:-https://api.twodots.careers/healthz}"
EXPECTED_DUMP_MB="${EXPECTED_DUMP_MB:-512}"
MIN_IMAGE_FREE_MB="${MIN_IMAGE_FREE_MB:-2048}"
DUMP_RETENTION_DAYS="${DUMP_RETENTION_DAYS:-7}"
RETAIN_DAYS="${RETAIN_DAYS:-30}"
RETAIN_COUNT="${RETAIN_COUNT:-14}"

ALLOW_PLACEHOLDERS=0
NO_UPLOAD=0
ALLOW_DIRTY=0
BUILD_IMAGES=0
REQUIRE_WORKER_BEAT=0
SKIP_PUBLIC_HEALTH=0
DELETE_DUMP_AFTER_SUCCESS=0
DEPLOY_SHA=""

# Report state is initialized before the lock/argument failures so any error
# path can produce a consistent (if minimal) report.
TOTAL_STEPS=15
CURRENT_STEP=0
CURRENT_STEP_DESC="pre-flight"
PREV_HEAD=""
NEW_HEAD=""
TARGET_DESC=""
DUMP_PATH=""
DUMP_SIZE=""
DUMP_SHA256=""
S3_KEY=""
UPLOAD_ENABLED=0
CRON_INSTALLED=0
MIGRATIONS_RAN=0
CONTAINERS_RESTARTED=0
PG_USER="twodots"
PG_DB="twodots"

# ------------------------------- Output ---------------------------------

if [[ -t 1 ]]; then
  C_RESET=$'\033[0m'; C_BOLD=$'\033[1m'; C_RED=$'\033[0;31m'; C_GREEN=$'\033[0;32m'
  C_YELLOW=$'\033[0;33m'; C_BLUE=$'\033[0;34m'; C_CYAN=$'\033[0;36m'
else
  C_RESET=''; C_BOLD=''; C_RED=''; C_GREEN=''; C_YELLOW=''; C_BLUE=''; C_CYAN=''
fi

log()  { printf '\n%s[%s]%s %s%s%s\n' "$C_BLUE" "$(date -Is)" "$C_RESET" "$C_BOLD" "$*" "$C_RESET"; }
warn() { printf '\n%s[WARN]%s %s\n' "$C_YELLOW" "$C_RESET" "$*" >&2; }
ok()   { printf '%s[ OK ]%s %s\n' "$C_GREEN" "$C_RESET" "$*"; }
die()  { printf '\n%s[ERROR]%s %s\n' "$C_RED" "$C_RESET" "$*" >&2; if declare -F print_rollback_hint >/dev/null 2>&1; then print_rollback_hint; fi; exit 1; }

usage() {
  cat <<'USAGE'
Usage: ./prod.sh [options]

Deploy the Twodots backend on this host. Run as ubuntu from any directory;
APP_DIR is resolved absolutely and the script cd's into it.

Options:
  (no options)              deploy origin/main
  --sha <sha>               fetch/check out that commit (must be reachable from origin/main); detached HEAD
  --allow-placeholders      proceed when Razorpay values (or an SMTP EMAIL_URL)
                           are placeholders/missing; prints a loud NON-FUNCTIONAL
                           warning. Never the default. Hard failures are NOT
                           overridden: DEBUG != false, missing/weak DJANGO_SECRET_KEY
                           (< 32 chars), and missing/non-SMTP EMAIL_URL still abort.
  --allow-dirty             deploy with tracked modifications/untracked files, warning
                           that local changes may be discarded (no git clean is run)
  --build                   force building backend images (otherwise skipped when the
                           target commit is unchanged and images/containers exist)
  --require-worker-beat     fail if worker/beat have no Docker healthcheck (liveness
                           cannot be verified otherwise); default: running state + warning
  --skip-public-health      skip the external HTTPS check (documented limitation; use
                           only when the public hostname is not wired yet)
  --no-upload               skip uploading this run's pre-migration dump to S3
                           (the separate initial backup still runs if BACKUP_BUCKET is set;
                           the local pre-migration dump is kept and printed)
  --delete-dump-after-success
                           remove the local pre-migration dump only after a successful
                           upload+health (default: keep it for rollback)
  -h, --help                show this help

Environment overrides: APP_DIR, COMPOSE_FILE, ENV_FILE, DB_SERVICE, API_SERVICE,
BACKUP_BUCKET, AWS_REGION, BACKUP_CRON, BIN_DIR, CRON_DIR, LOG_DIR, LOCK_FILE,
EXPECTED_PUBLIC_URL, EXPECTED_DUMP_MB, MIN_IMAGE_FREE_MB, DUMP_RETENTION_DAYS,
RETAIN_DAYS, RETAIN_COUNT, GITHUB_TOKEN.

Backup/retention: dumps are SHA-256 checked and uploaded with S3 SHA-256
checksums; pg_restore -l is only an archive listing, not proof of restorability.
A scheduled restore test (scratch DB -> restore -> smoke checks -> drop) is
required and is not automated here. See the deployment runbook.
USAGE
}

while (( $# > 0 )); do
  case "$1" in
    --sha)
      (( $# >= 2 )) || die "--sha requires a commit SHA"
      DEPLOY_SHA="$2"
      shift 2
      ;;
    --sha=*)
      DEPLOY_SHA="${1#*=}"
      shift
      ;;
    --allow-placeholders)
      ALLOW_PLACEHOLDERS=1
      shift
      ;;
    --allow-dirty)
      ALLOW_DIRTY=1
      shift
      ;;
    --build)
      BUILD_IMAGES=1
      shift
      ;;
    --require-worker-beat)
      REQUIRE_WORKER_BEAT=1
      shift
      ;;
    --skip-public-health)
      SKIP_PUBLIC_HEALTH=1
      shift
      ;;
    --no-upload)
      NO_UPLOAD=1
      shift
      ;;
    --delete-dump-after-success)
      DELETE_DUMP_AFTER_SUCCESS=1
      shift
      ;;
    -h|--help)
      usage
      exit 0
      ;;
    *)
      die "Unknown argument: $1 (try --help)"
      ;;
  esac
done

if [[ -n "$DEPLOY_SHA" ]]; then
  if [[ ! "$DEPLOY_SHA" =~ ^[0-9a-fA-F]{7,40}$ ]]; then
    die "--sha expects a commit SHA (7-40 hex characters), got: $DEPLOY_SHA"
  fi
fi

# Numeric operational settings: validate early so arithmetic below cannot fail
# mid-deployment (and so a typo fails before any system change).
for _v in EXPECTED_DUMP_MB MIN_IMAGE_FREE_MB DUMP_RETENTION_DAYS RETAIN_DAYS RETAIN_COUNT; do
  [[ "${!_v}" =~ ^[0-9]+$ ]] || die "${_v} must be a non-negative integer (got '${!_v}')"
done
unset _v

# ------------------- Resolve paths / working directory ---------------------

ORIG_PWD="$PWD"

# Resolve APP_DIR absolutely (relative to the caller's cwd) before cd.
case "$APP_DIR" in
  /*) ;;
  *) APP_DIR="$ORIG_PWD/$APP_DIR" ;;
esac
REQUESTED_APP_DIR="$APP_DIR"
APP_DIR="$(cd "$APP_DIR" 2>/dev/null && pwd -P)" \
  || die "Application directory not found: $REQUESTED_APP_DIR"
cd "$APP_DIR" || die "Cannot change directory to $APP_DIR"

# Capture the current HEAD early (best-effort, read-only) so even preflight or
# lock failures can report the previous commit. Step 2 re-reads it authoritatively.
if [[ -d "$APP_DIR/.git" ]] && command -v git >/dev/null 2>&1; then
  PREV_HEAD="$(git -C "$APP_DIR" rev-parse HEAD 2>/dev/null || true)"
fi

# Resolve COMPOSE_FILE/ENV_FILE absolutely (relative to APP_DIR).
case "$COMPOSE_FILE" in
  /*) COMPOSE_ABS="$COMPOSE_FILE" ;;
  *)  COMPOSE_ABS="$APP_DIR/$COMPOSE_FILE" ;;
esac
if [[ -z "$ENV_FILE" ]]; then
  ENV_FILE="$APP_DIR/.env"
  ENV_FILE_ABS="$ENV_FILE"
else
  case "$ENV_FILE" in
    /*) ENV_FILE_ABS="$ENV_FILE" ;;
    *)  ENV_FILE_ABS="$APP_DIR/$ENV_FILE" ;;
  esac
fi

# Lock path: explicit override, else /var/lock when writable (or root), else
# /tmp. The lock is advisory and kernel-released; no flag file is written.
if [[ -z "$LOCK_FILE" ]]; then
  if [[ $EUID -eq 0 || -w /var/lock ]]; then
    LOCK_FILE="/var/lock/twodots-prod.lock"
  else
    LOCK_FILE="/tmp/twodots-prod.lock"
    warn "/var/lock is not writable by $(id -un); using the /tmp lock $LOCK_FILE (still exclusive per host)."
  fi
fi
case "$LOCK_FILE" in
  /*) ;;
  *) LOCK_FILE="$ORIG_PWD/$LOCK_FILE" ;;
esac
LOCK_DIR="$(dirname "$LOCK_FILE")"
if [[ ! -d "$LOCK_DIR" ]]; then
  if [[ $EUID -eq 0 || -w "$(dirname "$LOCK_DIR")" ]]; then
    install -d -m 0755 "$LOCK_DIR"
  else
    die "Lock directory not found and not writable: $LOCK_DIR (set LOCK_FILE to a writable path)."
  fi
fi

# Lock acquisition itself is further below, after the state/report helpers are
# defined, so a lock failure can still print the full failure report.

# ------------------------------- State -----------------------------------

# PREV_HEAD may already have been captured right after cd (above); keep it so
# early failures report the previous commit. Step 2 re-reads it authoritatively.
NEW_HEAD=""
TARGET_DESC=""
DUMP_PATH=""
DUMP_SIZE=""
DUMP_SHA256=""
S3_KEY=""
UPLOAD_ENABLED=0
CRON_INSTALLED=0
MIGRATIONS_RAN=0
CONTAINERS_RESTARTED=0
CURRENT_STEP=0
CURRENT_STEP_DESC="unknown"
PG_USER="twodots"
PG_DB="twodots"
TMP_DIR="$(mktemp -d)"
BACKUP_SCRIPT_TMP=""

cleanup() {
  if [[ -n "${TMP_DIR:-}" && -d "${TMP_DIR:-}" ]]; then
    rm -rf "$TMP_DIR"
  fi
}
trap cleanup EXIT

print_rollback_hint() {
  local pg_user="${PG_USER:-twodots}" pg_db="${PG_DB:-twodots}"
  {
    printf '\n--- Failure / rollback report --------------------------------------\n'
    printf 'Failed stage:       %s (step %s/%s)\n' "$CURRENT_STEP_DESC" "$CURRENT_STEP" "$TOTAL_STEPS"
    printf 'Previous HEAD:      %s\n' "${PREV_HEAD:-<unknown>}"
    printf 'Current HEAD:       %s\n' "${NEW_HEAD:-<unknown>}"
    printf 'Target:             %s\n' "${TARGET_DESC:-<unknown>}"
    printf 'Migrations applied: %s\n' "$( [[ "${MIGRATIONS_RAN:-0}" == "1" ]] && echo yes || echo no )"
    printf 'Containers restarted: %s\n' "$( [[ "${CONTAINERS_RESTARTED:-0}" == "1" ]] && echo yes || echo no )"
    if [[ -n "${DUMP_PATH:-}" && -f "${DUMP_PATH:-}" ]]; then
      printf 'Pre-migration dump: %s (%s bytes, sha256 %s)\n' \
        "$DUMP_PATH" "${DUMP_SIZE:-unknown}" "${DUMP_SHA256:-unknown}"
      if [[ "${UPLOAD_ENABLED:-0}" == "1" && -n "${BACKUP_BUCKET:-}" && -n "${S3_KEY:-}" ]]; then
        printf 'Offsite copy:       s3://%s/%s\n' "$BACKUP_BUCKET" "$S3_KEY"
      else
        printf 'Offsite copy:       none for this run (--no-upload, no bucket, or upload failed)\n'
      fi
    else
      printf 'Pre-migration dump: none available for this run\n'
    fi
    cat <<'GUIDE'

Recovery guidance
-----------------
1) App rollback (code only) — redeploy the previous commit. This does NOT
   reverse database migrations:
     cd <APP_DIR> && ./prod.sh --sha <previous-sha>
   A fresh pre-migration dump is taken before that deploy's migration, but the
   old code may not work with the new schema.

2) Database recovery — a separate, deliberate operation. Restore the dump into
   a SCRATCH database first, validate, then switch. Never restore over production
   automatically and never treat app rollback as a DB rollback. Example shape
   (stop the API first; run inside the compose project):
     createdb twodots_rollback
     pg_restore -d twodots_rollback <dump>
     # run smoke checks / manage.py check against the scratch DB
     dropdb twodots_rollback
   The dump may be local at the path above or in S3 (download it first).

3) Integrity note: `pg_restore -l` only lists the archive TOC. It does NOT prove
   the dump restores, that row data is complete, or that the app works. A
   scheduled restore test is required:
     - create an isolated scratch database (never production),
     - restore the dump into it,
     - run smoke checks (manage.py check, key queries, login/health),
     - drop the scratch database.
   This script does not automate restoring production.

4) If the failure happened before any container was restarted, the previous
   containers may still be running the old code. Check `docker compose ps` and
   the logs before changing anything.
GUIDE
  } >&2
}

abort() {
  printf '\n%s[FAIL]%s %s\n' "$C_RED" "$C_RESET" "$*" >&2
  print_rollback_hint
  exit 1
}

TOTAL_STEPS=15

begin_step() {
  CURRENT_STEP="$1"
  CURRENT_STEP_DESC="$2"
  printf '\n%s=== STEP %d/%d: %s ===%s\n' "$C_CYAN" "$CURRENT_STEP" "$TOTAL_STEPS" "$2" "$C_RESET"
}

pass() { printf '%s[PASS]%s %s\n' "$C_GREEN" "$C_RESET" "$*"; }

on_err() {
  local rc=$?
  printf '\n%s[FAIL]%s unexpected error at line %s (step %s/%s: %s)\n' \
    "$C_RED" "$C_RESET" "${LINENO:-?}" "${CURRENT_STEP:-0}" "$TOTAL_STEPS" "${CURRENT_STEP_DESC:-unknown}" >&2
  print_rollback_hint
  exit "$rc"
}
trap on_err ERR

# ------------------------------- Locking ---------------------------------

# flock is held on fd 9 for the script's lifetime. The kernel releases it on
# exit/crash, so there is no "locked" flag file that can go stale. Acquisition
# is non-blocking: a second deployment fails fast instead of queueing.
lock_holders() {
  local lock="$1" p fd target fdno cmd
  for p in /proc/[0-9]*; do
    for fd in "$p"/fd/*; do
      [[ -L "$fd" ]] || continue
      target="$(readlink "$fd" 2>/dev/null || true)"
      [[ "$target" == "$lock" ]] || continue
      fdno="${fd##*/}"
      # Only report holders that actually hold an advisory flock (not just an open fd).
      if grep -q '^fl:' "$p/fdinfo/$fdno" 2>/dev/null; then
        cmd="$(tr '\0' ' ' < "$p/cmdline" 2>/dev/null || true)"
        printf 'pid=%s cmd=%s\n' "${p##*/}" "$cmd"
      fi
    done
  done
}

log "Acquiring deployment lock: $LOCK_FILE"
exec 9>"$LOCK_FILE" || die "Cannot open lock file: $LOCK_FILE"
if ! flock -n 9; then
  holder="$(lock_holders "$LOCK_FILE" 2>/dev/null || true)"
  die "Another deployment holds $LOCK_FILE.
Holder(s): ${holder:-<could not be determined; the lock may have just been released>}
Wait for the current deployment to finish, then rerun. The lock is advisory and
kernel-released; there is no stale flag file."
fi
ok "Deployment lock acquired (fd 9; auto-released on exit)"

# ---------------------------- Helpers -----------------------------------

compose() { docker compose --env-file "$ENV_FILE_ABS" -f "$COMPOSE_ABS" "$@"; }

aws_cmd() {
  if [[ -n "$AWS_REGION" ]]; then
    aws --region "$AWS_REGION" "$@"
  else
    aws "$@"
  fi
}

# Read one KEY=value from .env without evaluating it and without printing it.
# Trims whitespace, strips one layer of matching single/double quotes, and
# strips a trailing CR. Values are never logged.
env_get() {
  local key="$1" line value
  line="$(grep -E "^[[:space:]]*(export[[:space:]]+)?${key}=" "$ENV_FILE_ABS" 2>/dev/null | tail -n1 || true)"
  [[ -n "$line" ]] || return 1
  value="${line#*=}"
  value="${value%$'\r'}"
  # trim leading/trailing whitespace
  value="${value#"${value%%[![:space:]]*}"}"
  value="${value%"${value##*[![:space:]]}"}"
  # strip one layer of matching quotes
  if (( ${#value} >= 2 )); then
    if [[ "$value" == \"*\" && "$value" == *\" ]]; then
      value="${value:1:${#value}-2}"
    elif [[ "$value" == \'*\' && "$value" == *\' ]]; then
      value="${value:1:${#value}-2}"
    fi
  fi
  printf '%s' "$value"
}

# Convert a lowercase hex SHA-256 to the base64 of the raw 32 digest bytes.
# This is the form S3 returns as ChecksumSHA256. (Base64-encoding the hex
# *string* would produce a value that never matches S3.) Pure bash printf:
# the format string is built from \xHH escapes, then piped through base64.
sha256_hex_to_b64() {
  local hex="$1" fmt="" i
  for (( i = 0; i < ${#hex}; i += 2 )); do
    fmt+="\\x${hex:i:2}"
  done
  printf "$fmt" | base64 -w0
}

# Placeholder rule (documented, key-specific, case-insensitive after trimming
# and quote stripping):
#   - RAZORPAY_KEY_ID / RAZORPAY_KEY_SECRET / RAZORPAY_WEBHOOK_SECRET: the
#     literal token REPLACE (or "placeholder"/"changeme") anywhere in the value.
#     A real secret containing "REPLACE" as a substring would be flagged; this
#     is intentional for these credential keys and is overridden explicitly.
#   - EMAIL_URL: REPLACE, example.com/.org/.net, or "placeholder".
#   - DJANGO_SECRET_KEY: "django-insecure", "changeme", or REPLACE.
# We do NOT scan unrelated keys (e.g. a POSTGRES_PASSWORD containing REPLACE is
# not treated as a placeholder).
is_placeholder() {
  local key="$1" value lower
  value="$2"
  lower="${value,,}"
  case "$key" in
    RAZORPAY_KEY_ID|RAZORPAY_KEY_SECRET|RAZORPAY_WEBHOOK_SECRET)
      [[ "$lower" == *replace* || "$lower" == *placeholder* || "$lower" == *changeme* ]] && return 0
      ;;
    EMAIL_URL)
      [[ "$lower" == *replace* || "$lower" == *example.com* || "$lower" == *example.org* || "$lower" == *example.net* || "$lower" == *placeholder* ]] && return 0
      ;;
    DJANGO_SECRET_KEY)
      [[ "$lower" == *django-insecure* || "$lower" == *changeme* || "$lower" == *replace* ]] && return 0
      ;;
  esac
  return 1
}

# Fail closed on DEBUG/secret/placeholder problems. Prints variable names only,
# never values. Matrix:
#   Hard failures (not overridden by --allow-placeholders):
#     - missing/empty DJANGO_SECRET_KEY, shorter than 32 characters (threshold;
#       a 50+ character value from Django's get_random_secret_key() is the
#       recommended input), or a known weak/placeholder form
#     - DEBUG not false/0
#     - missing EMAIL_URL or an EMAIL_URL that is not smtp:// / smtps://
#   Overridable with --allow-placeholders (loud NON-FUNCTIONAL warning):
#     - missing/placeholder RAZORPAY_KEY_ID, RAZORPAY_KEY_SECRET,
#       RAZORPAY_WEBHOOK_SECRET, or placeholder EMAIL_URL
validate_env_guards() {
  local allow="$1" debug_value secret_key key value lower
  local -a violations=()
  local -a missing_override=()

  [[ -f "$ENV_FILE_ABS" ]] || die "Missing environment file: $ENV_FILE_ABS (prod.sh never creates or edits it)"
  [[ -r "$ENV_FILE_ABS" ]] || die "Environment file is not readable: $ENV_FILE_ABS"

  debug_value="$(env_get DEBUG || true)"
  case "${debug_value,,}" in
    false|0) ;;
    *) die "DEBUG must be false/0 in production in $ENV_FILE_ABS (value not printed)" ;;
  esac

  secret_key="$(env_get DJANGO_SECRET_KEY || true)"
  if [[ -z "$secret_key" ]]; then
    die "DJANGO_SECRET_KEY is missing or empty in $ENV_FILE_ABS (value not printed)"
  fi
  if (( ${#secret_key} < 32 )); then
    die "DJANGO_SECRET_KEY is too short (minimum 32 characters; a 50+ character value from Django's get_random_secret_key() is recommended) in $ENV_FILE_ABS"
  fi
  # Coarse weak-value checks. This is not a full entropy estimate; a real entropy
  # measurement would require reading/printing the secret, which we do not do.
  if [[ "$secret_key" =~ ^(.)\1+$ ]] || is_placeholder DJANGO_SECRET_KEY "$secret_key"; then
    die "DJANGO_SECRET_KEY looks weak/placeholder in $ENV_FILE_ABS (use a long random value; value not printed)"
  fi

  EMAIL_URL_VALUE="$(env_get EMAIL_URL || true)"
  if [[ -z "$EMAIL_URL_VALUE" ]]; then
    die "EMAIL_URL is missing or empty in $ENV_FILE_ABS (a production mail transport is required; console:// is refused)"
  fi
  lower="${EMAIL_URL_VALUE,,}"
  if [[ "$lower" != smtp://* && "$lower" != smtps://* ]]; then
    die "EMAIL_URL must use smtp:// or smtps:// in production (console:// and other schemes are refused) in $ENV_FILE_ABS"
  fi

  for key in RAZORPAY_KEY_ID RAZORPAY_KEY_SECRET RAZORPAY_WEBHOOK_SECRET; do
    value="$(env_get "$key" || true)"
    if [[ -z "$value" ]]; then
      missing_override+=("$key")
    elif is_placeholder "$key" "$value"; then
      violations+=("$key")
    fi
  done
  if [[ -n "$EMAIL_URL_VALUE" ]] && is_placeholder EMAIL_URL "$EMAIL_URL_VALUE"; then
    violations+=("EMAIL_URL")
  fi

  if (( ${#violations[@]} > 0 || ${#missing_override[@]} > 0 )); then
    if [[ "$allow" == "1" ]]; then
      warn "PLACEHOLDER / MISSING Razorpay values detected in: ${violations[*]-} ${missing_override[*]-}"
      warn "Proceeding because --allow-placeholders was passed."
      warn "=================================================================="
      warn " WARNING: checkout, Razorpay payments, and email are NON-FUNCTIONAL."
      warn " Set real RAZORPAY_KEY_ID/KEY_SECRET/WEBHOOK_SECRET and a real"
      warn " SMTP EMAIL_URL before accepting real traffic. Values are never printed."
      warn "=================================================================="
    else
      die "Refusing to deploy: missing/placeholder Razorpay values in: ${violations[*]-} ${missing_override[*]-}. Set real values in $ENV_FILE_ABS, or pass --allow-placeholders to proceed knowingly (payments/email will be non-functional)."
    fi
  fi
}

# Read a database-related variable from the process environment first (Compose
# interpolation gives shell environment precedence over --env-file) and then the
# host .env. Values are never printed by callers.
db_env_get() {
  local key="$1" value
  value="${!key-}"
  if [[ -n "$value" ]]; then printf '%s' "$value"; return 0; fi
  env_get "$key" || true
}

# Fail closed unless the host .env/environment provides exactly one usable
# database mechanism that the Compose api/worker/beat services will receive:
# complete POSTGRES_DB/POSTGRES_USER/POSTGRES_PASSWORD (canonical; base.py
# builds DATABASES from the parts) or DATABASE_URL (used when POSTGRES_DB and
# POSTGRES_USER are not both set). POSTGRES_PASSWORD is required either way
# because the postgres service needs it. POSTGRES_DB (not POSTGRES_NAME) is
# required because that is the name the postgres service and Compose anchor
# use. This runs before the backup/migrate steps so a mismatch fails with an
# explicit message instead of the confusing settings ValueError after a dump.
validate_database_config() {
  local db_url pg_db pg_user pg_pass
  db_url="$(db_env_get DATABASE_URL || true)"
  pg_db="$(db_env_get POSTGRES_DB || true)"
  pg_user="$(db_env_get POSTGRES_USER || true)"
  pg_pass="$(db_env_get POSTGRES_PASSWORD || true)"

  [[ -n "$pg_pass" ]] || die "POSTGRES_PASSWORD is missing/empty in $ENV_FILE_ABS (or the environment); the postgres service cannot start and the api cannot resolve a database. Set POSTGRES_PASSWORD or DATABASE_URL."

  if [[ -n "$pg_user" && -n "$pg_pass" && -n "$pg_db" ]]; then
    ok "Database config: complete POSTGRES_DB/POSTGRES_USER/POSTGRES_PASSWORD (canonical structured path)"
    return 0
  fi

  if [[ -n "$db_url" ]]; then
    ok "Database config: DATABASE_URL present (api will use it because POSTGRES_DB/POSTGRES_USER are not both set)"
    warn "Ensure DATABASE_URL targets the Compose postgres service (default database/user twodots/twodots at postgres:5432), or set POSTGRES_DB/POSTGRES_USER in $ENV_FILE_ABS."
    return 0
  fi

  die "No usable database configuration in $ENV_FILE_ABS: set complete POSTGRES_DB/POSTGRES_USER/POSTGRES_PASSWORD (canonical) or DATABASE_URL. Refusing to run migrations."
}

# Enforce .env permissions. Metadata only: contents are never modified.
# If group/other-readable: warn, chmod 0600 (sudo if needed), verify the mode,
# and verify ownership is ubuntu. If chmod/ownership cannot be done safely,
# fail closed with instructions. If the file is already 0600, verify ownership
# only when it is group/other-readable (i.e. not needed here).
check_env_permissions() {
  local perms owner
  [[ -f "$ENV_FILE_ABS" ]] || return 0
  perms="$(stat -c '%a' "$ENV_FILE_ABS" 2>/dev/null || true)"
  [[ "$perms" =~ ^[0-7]{3,4}$ ]] || return 0
  if (( (8#$perms & 8#077) == 0 )); then
    return 0
  fi

  warn "$ENV_FILE_ABS is readable by group/other (mode $perms). It contains secrets; tightening to 0600 (metadata only, content untouched)."
  if [[ ! -w "$ENV_FILE_ABS" ]]; then
    "${SUDO[@]}" chmod 0600 "$ENV_FILE_ABS" || die "Could not chmod 0600 $ENV_FILE_ABS. Fix ownership/permissions manually (e.g. sudo chown ubuntu:ubuntu && sudo chmod 0600) and rerun."
  else
    chmod 0600 "$ENV_FILE_ABS" || die "Could not chmod 0600 $ENV_FILE_ABS"
  fi
  perms="$(stat -c '%a' "$ENV_FILE_ABS" 2>/dev/null || true)"
  [[ "$perms" == "600" ]] || die "Could not verify $ENV_FILE_ABS is 0600 (now $perms)"
  owner="$(stat -c '%U' "$ENV_FILE_ABS" 2>/dev/null || true)"
  if [[ "$owner" != "ubuntu" ]]; then
    die "Refusing to deploy: $ENV_FILE_ABS is owned by '$owner', expected 'ubuntu'. Fix with: sudo chown ubuntu:ubuntu '$ENV_FILE_ABS' && sudo chmod 0600 '$ENV_FILE_ABS' (metadata only; contents are untouched)."
  fi
  ok "Environment permissions tightened/verified: $ENV_FILE_ABS is 0600 owned by ubuntu (content untouched)"
}

# Create a directory with a mode, using sudo only when needed.
ensure_dir() {
  local path="$1" mode="$2"
  if [[ -d "$path" ]]; then
    return 0
  fi
  if [[ $EUID -eq 0 || -w "$(dirname "$path")" ]]; then
    install -d -m "$mode" "$path"
  else
    "${SUDO[@]}" install -d -m "$mode" "$path"
  fi
}

# Install a file with a mode, using sudo only when the destination is not
# writable by the current user.
install_file() {
  local mode="$1" src="$2" dest="$3"
  if [[ -w "$(dirname "$dest")" && ( ! -e "$dest" || -w "$dest" ) ]]; then
    install -m "$mode" "$src" "$dest"
  else
    "${SUDO[@]}" install -m "$mode" "$src" "$dest"
  fi
}

ensure_file() {
  local path="$1" mode="$2"
  if [[ -e "$path" ]]; then
    if [[ -w "$path" ]]; then
      chmod "$mode" "$path"
    else
      "${SUDO[@]}" chmod "$mode" "$path"
    fi
  else
    install_file "$mode" /dev/null "$path"
  fi
}

# System paths whose files must be root-owned (cron security). Non-system
# override directories used for testing are mode-checked but not root-owned.
is_system_path() {
  case "$1" in
    /etc/cron.d|/usr/local/bin|/var/log/twodots) return 0 ;;
  esac
  return 1
}

# Install a root-owned file for system paths; for non-system paths, install with
# the current owner but still enforce the mode. Returns 0 on success.
install_root_file() {
  local mode="$1" src="$2" dest="$3" owner="${4:-root}" group="${5:-root}"
  if is_system_path "$(dirname "$dest")"; then
    if [[ $EUID -eq 0 ]]; then
      install -o "$owner" -g "$group" -m "$mode" "$src" "$dest"
    else
      "${SUDO[@]}" install -o "$owner" -g "$group" -m "$mode" "$src" "$dest"
    fi
  else
    install -m "$mode" "$src" "$dest"
  fi
}

verify_root_owned() {
  local path="$1" want_mode="$2" owner group perms stat_prefix=()
  perms="$(stat -c '%a' "$path" 2>/dev/null || true)"
  # The install may have used SUDO on a root-only system directory (e.g.
  # /var/log/twodots at 0750), so the deploy user cannot read metadata with a
  # plain stat. When the plain stat produced nothing, retry with the same
  # privilege used for the install and use it for every metadata read.
  if [[ -z "$perms" && $EUID -ne 0 && -n "${SUDO[0]:-}" ]] &&
     is_system_path "$(dirname "$path")"; then
    stat_prefix=("${SUDO[@]}")
    perms="$("${SUDO[@]}" stat -c '%a' "$path" 2>/dev/null || true)"
  fi
  [[ -n "$perms" ]] || die "Could not stat $path (permission denied?) — expected $want_mode"
  [[ "$perms" == "$want_mode" ]] || die "Permission check failed for $path: expected $want_mode, found $perms"
  if ! is_system_path "$(dirname "$path")" && [[ $EUID -ne 0 ]]; then
    warn "Non-system path $(dirname "$path"): skipping root:root ownership enforcement (mode $perms verified)."
    return 0
  fi
  owner="$("${stat_prefix[@]}" stat -c '%U' "$path" 2>/dev/null || true)"
  group="$("${stat_prefix[@]}" stat -c '%G' "$path" 2>/dev/null || true)"
  if [[ "$owner" != "root" || "$group" != "root" ]]; then
    die "Ownership check failed for $path: expected root:root, found ${owner}:${group}"
  fi
  ok "Verified $path is $want_mode root:root"
}

# Exactly five cron fields (minute hour day-of-month month day-of-week).
# Six-field formats (with a leading seconds field) are rejected explicitly.
# Validated in preflight (step 1) so a bad schedule fails before the app/DB are
# touched, and again at cron-install time (step 14) as a cheap re-check.
validate_backup_cron() {
  local -a fields=()
  local field
  # The script sets IFS=$'\n\t' globally, so split BACKUP_CRON on spaces with a
  # function-local IFS (a plain `read -a` would see the whole schedule as one field).
  local IFS=' '
  read -r -a fields <<< "$BACKUP_CRON" || true
  if (( ${#fields[@]} != 5 )); then
    die "Invalid BACKUP_CRON '${BACKUP_CRON}': expected exactly 5 fields (minute hour day-of-month month day-of-week); got ${#fields[@]}. Six-field formats are not accepted. Refusing to install $CRON_DIR/twodots-db-backup."
  fi
  for field in "${fields[@]}"; do
    [[ "$field" =~ ^[0-9*/A-Za-z,-]+$ ]] || die "Invalid BACKUP_CRON '${BACKUP_CRON}': field '${field}' contains unsupported characters. Refusing to install cron."
  done
}

# Privilege: root when we are root; sudo when system paths are not writable
# (production); no escalation when the test overrides point at writable dirs.
SUDO=()
if [[ $EUID -ne 0 ]]; then
  if [[ ! -w "$BIN_DIR" || ! -w "$CRON_DIR" || ! -w "$LOG_DIR" ]]; then
    SUDO=(sudo)
  fi
fi

# ------------------------------- Preflight -------------------------------

begin_step 1 "CONFIG"
log "APP_DIR: $APP_DIR"
log "Compose file: $COMPOSE_ABS"
log "Environment file: $ENV_FILE_ABS (contents are never read into logs)"
log "API service: $API_SERVICE | DB service: $DB_SERVICE"

[[ -d "$APP_DIR" ]] || die "Application directory not found: $APP_DIR"
[[ -f "$COMPOSE_ABS" ]] || die "Compose file not found: $COMPOSE_ABS"
[[ -f "$ENV_FILE_ABS" ]] || die "Environment file not found: $ENV_FILE_ABS (prod.sh never creates or edits it)"
[[ -r "$ENV_FILE_ABS" ]] || die "Environment file is not readable: $ENV_FILE_ABS"
check_env_permissions

for bin in docker git flock sha256sum base64 awk df; do
  command -v "$bin" >/dev/null 2>&1 || die "Required command not found: $bin"
done
if (( SKIP_PUBLIC_HEALTH == 0 )); then
  command -v curl >/dev/null 2>&1 || die "Required command not found: curl (use --skip-public-health only if the public hostname is intentionally not wired)"
fi
docker info >/dev/null 2>&1 || die "Docker daemon is not responsive ('docker info' failed)"
if docker compose version >/dev/null 2>&1; then
  :
elif command -v docker-compose >/dev/null 2>&1 && docker-compose version >/dev/null 2>&1; then
  die "Python docker-compose v1 detected. prod.sh requires the Compose v2 plugin ('docker compose'); install docker-compose-plugin and rerun."
else
  die "Docker Compose v2 plugin is not available ('docker compose version' failed)"
fi

# Compose v2 project config and service inventory.
SERVICES_FILE="$TMP_DIR/services"
if ! compose config --services >"$SERVICES_FILE" 2>"$TMP_DIR/services.err"; then
  die "Could not parse Compose services: $(cat "$TMP_DIR/services.err")"
fi
mapfile -t SERVICES <"$SERVICES_FILE"
(( ${#SERVICES[@]} > 0 )) || die "Compose file defines no services"

has_service() {
  local needle="$1" s
  for s in "${SERVICES[@]}"; do
    [[ "$s" == "$needle" ]] && return 0
  done
  return 1
}

# The six expected backend services. API_SERVICE/DB_SERVICE may be overridden;
# redis/worker/beat/caddy are the fixed backend set in docker-compose.prod.yml.
for required in "$API_SERVICE" "$DB_SERVICE" redis worker beat caddy; do
  has_service "$required" || die "Required service '$required' is not defined in $COMPOSE_ABS. Defined services: ${SERVICES[*]}"
done

# The frontend is Vercel-only. If a client/frontend service appears, fail closed
# instead of building/deploying it.
for svc in "${SERVICES[@]}"; do
  case "${svc,,}" in
    *client*|*frontend*|web|www|react|next|vite)
      die "Refusing to deploy: service '$svc' looks like a client/frontend service. The frontend is Vercel-only; $COMPOSE_ABS must contain only backend services."
      ;;
  esac
done

ok "Compose services: ${SERVICES[*]}"
ok "Using API_SERVICE=$API_SERVICE and DB_SERVICE=$DB_SERVICE (resolved from Compose; no hard-coded container names)"

# Disk space, with the formula and rationale in comments:
#   /tmp must hold the pre-migration dump plus pg_restore -l/temporary overhead.
#   EXPECTED_DUMP_MB is a planning estimate for this workload (default 512 MiB);
#   require max(2 x EXPECTED_DUMP_MB, 1024 MiB) free: 2x headroom for the dump
#   and restore-listing/temp work, with a 1 GiB floor so a small database still
#   cannot exhaust /tmp. Override EXPECTED_DUMP_MB for a larger database.
#   Docker storage must hold backend images/build cache: MIN_IMAGE_FREE_MB
#   (default 2048 MiB = 2 GiB) for api/worker/beat layers and build cache.
#   If BACKUP_TARGET is set and is a local directory, apply the same dump formula
#   there. For S3 there is no local target: bucket access is checked separately
#   (head-bucket) and S3 capacity is managed by AWS; staging is /tmp.
require_free_mb() {
  local path="$1" min_mb="$2" label="$3" avail_kb
  avail_kb="$(df -Pk "$path" 2>/dev/null | awk 'NR==2 {print $4}')" || true
  [[ "$avail_kb" =~ ^[0-9]+$ ]] || die "Could not determine free space for $label ($path)"
  if (( avail_kb < min_mb * 1024 )); then
    die "Low disk space for $label: ${path} has $((avail_kb / 1024)) MiB free, need at least ${min_mb} MiB."
  fi
}

TMP_MIN_MB=$(( EXPECTED_DUMP_MB * 2 ))
(( TMP_MIN_MB < 1024 )) && TMP_MIN_MB=1024
require_free_mb /tmp "$TMP_MIN_MB" "pre-migration dumps/tmp"

DOCKER_ROOT="$(docker info --format '{{.DockerRootDir}}' 2>/dev/null || true)"
if [[ -n "$DOCKER_ROOT" && -d "$DOCKER_ROOT" ]]; then
  require_free_mb "$DOCKER_ROOT" "$MIN_IMAGE_FREE_MB" "Docker storage/images"
else
  warn "Could not determine Docker root directory; skipping the Docker image-space check."
fi

if [[ -n "${BACKUP_TARGET:-}" && -d "${BACKUP_TARGET}" ]]; then
  require_free_mb "$BACKUP_TARGET" "$TMP_MIN_MB" "backup target"
elif [[ -n "${BACKUP_TARGET:-}" ]]; then
  warn "BACKUP_TARGET is set but is not a directory: $BACKUP_TARGET (ignoring for the local-space check)"
fi

# BACKUP_BUCKET is normally exported by the operator. If it is not set in the
# environment, fall back to a non-secret value in .env (read-only; .env is
# never modified). An empty value still means "local-only backups".
if [[ -z "$BACKUP_BUCKET" ]]; then
  backup_bucket_from_env="$(env_get BACKUP_BUCKET || true)"
  if [[ -n "$backup_bucket_from_env" ]]; then
    BACKUP_BUCKET="$backup_bucket_from_env"
    log "BACKUP_BUCKET read from $ENV_FILE_ABS"
  fi
fi

# Upload is enabled for the pre-migration dump only when S3 is requested and
# not disabled by --no-upload. The separate initial backup (step 15) still runs
# whenever BACKUP_BUCKET is set, so AWS requirements below cover any S3 upload.
if [[ "$NO_UPLOAD" -eq 0 && -n "$BACKUP_BUCKET" ]]; then
  UPLOAD_ENABLED=1
else
  UPLOAD_ENABLED=0
fi
ANY_S3_ENABLED=0
if [[ -n "$BACKUP_BUCKET" ]]; then
  ANY_S3_ENABLED=1
fi

validate_env_guards "$ALLOW_PLACEHOLDERS"
validate_database_config
validate_backup_cron

# Required host directories for later steps (backup bin/cron/log under
# BIN_DIR/CRON_DIR/LOG_DIR, dump staging under /tmp). These are checked here,
# before git checkout or any container/DB work: each must already exist or be
# creatable (parent writable, root, or sudo available). Step 14 creates them.
[[ -d /tmp ]] || die "Required directory /tmp does not exist (pre-migration dumps are staged there)"
for _req_dir in "$BIN_DIR" "$CRON_DIR" "$LOG_DIR"; do
  if [[ ! -d "$_req_dir" ]]; then
    _req_parent="$(dirname "$_req_dir")"
    [[ -d "$_req_parent" ]] || die "Required directory parent does not exist: $_req_parent (needed for $_req_dir)"
    if [[ $EUID -ne 0 && ! -w "$_req_parent" && ${#SUDO[@]} -eq 0 ]]; then
      die "Cannot create required directory $_req_dir: parent $_req_parent is not writable and sudo is unavailable. Create it manually (e.g. sudo install -d -m 0755 $_req_dir) and rerun."
    fi
  fi
done
unset _req_dir _req_parent

if (( ANY_S3_ENABLED == 1 )); then
  command -v aws >/dev/null 2>&1 || die "AWS CLI not found, but BACKUP_BUCKET is set and upload is enabled. Install AWS CLI v2 or pass --no-upload for local-only backups."
  aws_cmd sts get-caller-identity >/dev/null 2>&1 \
    || die "AWS credentials/identity check failed ('aws sts get-caller-identity'). Configure the EC2 instance role or credentials and rerun."
  # Least-privilege read/access check. head-bucket is non-destructive; it verifies
  # bucket existence/access with the caller's permissions. Write permission is
  # verified by the actual upload (step 7) — no destructive test is performed.
  aws_cmd s3api head-bucket --bucket "$BACKUP_BUCKET" >/dev/null 2>&1 \
    || die "Cannot access S3 bucket '$BACKUP_BUCKET' (head-bucket failed). Check the bucket name, region, and the instance role's S3 permissions. Write is verified at upload; no destructive test is performed."
  ok "AWS identity and bucket access verified (head-bucket); upload/write is verified by the S3 upload"
else
  warn "S3 upload is disabled (--no-upload or BACKUP_BUCKET unset): the pre-migration dump is local-only at /tmp."
fi

ok "Config and preflight passed (DEBUG=false, strong DJANGO_SECRET_KEY, SMTP EMAIL_URL, no blocking placeholders/secret gaps)"

# --------------------------- Fetch / checkout ----------------------------

begin_step 2 "FETCH/CHECKOUT"
[[ -d "$APP_DIR/.git" ]] || die "$APP_DIR is not a git working tree (no .git)"
PREV_HEAD="$(git -C "$APP_DIR" rev-parse HEAD 2>/dev/null)" || die "Cannot read the current HEAD in $APP_DIR"
log "Previous HEAD: $PREV_HEAD"

# prod.sh must never modify .env. If it is tracked, reset/checkout could
# overwrite it, so refuse before touching the working tree.
if git -C "$APP_DIR" ls-files --error-unmatch .env >/dev/null 2>&1; then
  die "Refusing to continue: .env is tracked by git. prod.sh must not modify .env; move it out of the repository (or stop tracking it) and rerun."
fi

# Runtime/generated paths that must not block a deploy. Ignored files do not
# appear in git status anyway; this covers untracked runtime/output files and
# generated graphify caches (expected to be dirty). Everything else is treated
# as unexplained and blocks deployment by default.
is_runtime_path() {
  local p="$1"
  case "$p" in
    .env|*.log|logs/*|logs|media/*|media|staticfiles/*|staticfiles|.cache/*|.cache|graphify-out/*|graphify-out) return 0 ;;
  esac
  # Only the exact ".env" runtime file is excluded (handled above). Files such
  # as ".env.production.example" or ".envrc" are real repo files: changes to
  # them must block deployment like any other tracked modification.
  case "$p" in
    .pytest_cache/*|.pytest_cache|.ruff_cache/*|.ruff_cache|node_modules/*|node_modules) return 0 ;;
  esac
  return 1
}

TRACKED_MODS_ALL="$(git -C "$APP_DIR" status --porcelain --untracked-files=no)"
TRACKED_MODS=""
while IFS= read -r line; do
  [[ -n "$line" ]] || continue
  status="${line:0:2}"
  path="${line:3}"
  # Renames/copies show the new path after " -> "; use that for the allowlist.
  if [[ "$status" == *R* || "$status" == *C* ]]; then path="${path#* -> }"; fi
  if [[ "$path" == \"*\" && "$path" == *\" ]]; then path="${path:1:${#path}-2}"; fi
  if is_runtime_path "$path"; then
    continue
  fi
  TRACKED_MODS+="${line}"$'\n'
done <<< "$TRACKED_MODS_ALL"
TRACKED_MODS="${TRACKED_MODS%$'\n'}"
UNEXPLAINED_UNTRACKED=()
while IFS= read -r line; do
  [[ -n "$line" ]] || continue
  [[ "${line:0:2}" == "??" ]] || continue
  path="${line:3}"
  # git quotes paths with special characters; strip surrounding quotes for the allowlist.
  if [[ "$path" == \"*\" && "$path" == *\" ]]; then path="${path:1:${#path}-2}"; fi
  if is_runtime_path "$path"; then
    continue
  fi
  UNEXPLAINED_UNTRACKED+=("$path")
done < <(git -C "$APP_DIR" status --porcelain --untracked-files=all)

if [[ -n "$TRACKED_MODS" || ${#UNEXPLAINED_UNTRACKED[@]} -gt 0 ]]; then
  if [[ "$ALLOW_DIRTY" -eq 0 ]]; then
    {
      printf 'Refusing to deploy with a dirty working tree.\n'
      if [[ -n "$TRACKED_MODS" ]]; then
        printf 'Tracked modifications:\n%s\n' "$TRACKED_MODS"
      fi
      if (( ${#UNEXPLAINED_UNTRACKED[@]} > 0 )); then
        printf 'Unexplained untracked files:\n'
        printf '  %s\n' "${UNEXPLAINED_UNTRACKED[@]}"
      fi
      printf 'Commit/stash/remove them, or pass --allow-dirty to deploy anyway.\n'
      printf 'With --allow-dirty, local changes may be overwritten/lost by reset/checkout and are NOT backed up.\n'
      printf 'This script never runs `git clean -fdx`.\n'
    } >&2
    print_rollback_hint
    exit 1
  else
    warn "Deploying with a dirty working tree (--allow-dirty). Tracked modifications may be discarded by reset/checkout; untracked files are not part of the deployment. No git clean is run."
  fi
fi

# Fetch. If the private repo needs credentials, retry with an ephemeral token.
# The token is passed through environment-controlled git config (not argv, not
# disk) and is never printed. No verbose (-v) output is used.
GIT_TERMINAL_PROMPT=0
git_fetch() {
  GIT_TERMINAL_PROMPT=0 git -C "$APP_DIR" fetch "$@"
}

git_fetch_with_token() {
  local b64
  b64="$(printf 'x-access-token:%s' "$GITHUB_TOKEN" | base64 -w0)"
  GIT_CONFIG_COUNT=1 \
  GIT_CONFIG_KEY_0='http.https://github.com/.extraheader' \
  GIT_CONFIG_VALUE_0="AUTHORIZATION: basic ${b64}" \
  GIT_TERMINAL_PROMPT=0 \
    git -C "$APP_DIR" fetch "$@"
}

if ! git_fetch origin main; then
  if [[ -n "${GITHUB_TOKEN:-}" ]]; then
    warn "Plain 'git fetch origin main' failed; retrying once with an ephemeral read-only token (not written to disk or logged)."
    git_fetch_with_token origin main \
      || die "git fetch origin main failed with and without GITHUB_TOKEN. If the repository is private, authenticate it (credential helper) or export GITHUB_TOKEN (read-only) before running."
  else
    die "git fetch origin main failed. If the repository is private, authenticate it (credential helper) or export GITHUB_TOKEN (read-only) before running. deploy.sh used an ephemeral token that is not stored on the host."
  fi
fi
unset GITHUB_TOKEN || true

if [[ -n "$DEPLOY_SHA" ]]; then
  git -C "$APP_DIR" rev-parse --verify "${DEPLOY_SHA}^{commit}" >/dev/null 2>&1 \
    || die "Commit $DEPLOY_SHA does not exist locally after fetch."
  # Reject commits outside origin/main history; do not deploy arbitrary SHAs.
  if ! git -C "$APP_DIR" merge-base --is-ancestor "$DEPLOY_SHA" origin/main 2>/dev/null; then
    die "Commit $DEPLOY_SHA is not reachable from origin/main. Refusing to deploy a commit outside the deployed branch history."
  fi
  DEPLOY_SHA_FULL="$(git -C "$APP_DIR" rev-parse "${DEPLOY_SHA}^{commit}")"
  git -C "$APP_DIR" checkout --detach "$DEPLOY_SHA_FULL" || die "git checkout --detach $DEPLOY_SHA_FULL failed"
  TARGET_DESC="$DEPLOY_SHA_FULL"
else
  git -C "$APP_DIR" reset --hard "origin/main" || die "git reset --hard origin/main failed"
  TARGET_DESC="origin/main"
fi

NEW_HEAD="$(git -C "$APP_DIR" rev-parse HEAD)"
log "Target: $TARGET_DESC -> $NEW_HEAD"
if [[ "$NEW_HEAD" == "$PREV_HEAD" ]]; then
  warn "HEAD is unchanged ($NEW_HEAD); re-running backup/migrate/up is still safe."
fi

# Re-verify the live .env after the checkout (it must be untouched).
validate_env_guards "$ALLOW_PLACEHOLDERS"
validate_database_config
ok "Checked out $TARGET_DESC ($NEW_HEAD); .env untouched and re-validated"

# --------------------------- Pre-migration backup ------------------------

begin_step 3 "UP_DB"
compose up -d "$DB_SERVICE" || abort "Could not start $DB_SERVICE; migration not run."
ok "$DB_SERVICE is running"

begin_step 4 "PG_ISREADY"
ready=0
for _ in $(seq 1 60); do
  if compose exec -T "$DB_SERVICE" sh -lc 'pg_isready -U "${POSTGRES_USER:?}" -d "${POSTGRES_DB:?}"' >/dev/null 2>&1; then
    ready=1
    break
  fi
  sleep 2
done
(( ready == 1 )) || abort "$DB_SERVICE did not accept connections within 120s; migration not run."
ok "PostgreSQL is ready (pg_isready)"

begin_step 5 "PG_DUMP"
# Conservative local retention: remove only old pre-migration dumps from /tmp.
# The current dump is never removed here. This is not a substitute for S3.
while IFS= read -r old_dump; do
  [[ -n "$old_dump" ]] || continue
  log "Removing local pre-migration dump older than ${DUMP_RETENTION_DAYS} day(s): $old_dump"
  rm -f -- "$old_dump" || warn "Could not remove old dump: $old_dump"
done < <(find /tmp -maxdepth 1 -type f -name 'twodots-pre-migration-*.dump' -mtime "+${DUMP_RETENTION_DAYS}" -print 2>/dev/null || true)

# Unique key/filename: UTC timestamp + PID, so rapid/concurrent runs (even if a
# lock were somehow bypassed) cannot overwrite each other.
RUN_ID="$(date -u +%Y%m%dT%H%M%SZ)-$$"
DUMP_PATH="/tmp/twodots-pre-migration-${RUN_ID}.dump"
rm -f "$DUMP_PATH"
if ! compose exec -T "$DB_SERVICE" sh -lc 'exec pg_dump -Fc -U "${POSTGRES_USER:?}" -d "${POSTGRES_DB:?}"' >"$DUMP_PATH"; then
  rm -f "$DUMP_PATH"
  abort "pg_dump failed; migration not run."
fi
if [[ ! -s "$DUMP_PATH" ]]; then
  rm -f "$DUMP_PATH"
  abort "pg_dump produced an empty dump; migration not run."
fi
DUMP_SIZE="$(wc -c <"$DUMP_PATH" | tr -d '[:space:]')"
DUMP_SHA256="$(sha256sum "$DUMP_PATH" | awk '{print $1}')"
log "Dump: $DUMP_PATH ($DUMP_SIZE bytes, sha256 $DUMP_SHA256)"
ok "Pre-migration dump created (a dump of a fresh/empty database is still a valid pg_dump archive)"

begin_step 6 "PG_RESTORE"
# IMPORTANT: `pg_restore -l` only lists the archive table of contents. It is a
# syntax/listing check, NOT proof that the dump restores or that the app works.
if ! compose run --rm -v "${DUMP_PATH}:/tmp/pre-migration.dump:ro" "$DB_SERVICE" pg_restore -l /tmp/pre-migration.dump >/dev/null; then
  abort "Dump failed pg_restore -l listing validation; migration not run. The dump is kept at $DUMP_PATH for debugging. (Note: pg_restore -l is not a restore test.)"
fi
ok "Dump archive listing validated (pg_restore -l; not proof of restorability)"

# ----------------------------- S3 upload ---------------------------------

begin_step 7 "S3_CP"
S3_KEY=""
if [[ "$NO_UPLOAD" -eq 1 ]]; then
  warn "--no-upload: skipping the S3 upload of the pre-migration dump. Local copy kept at $DUMP_PATH ($DUMP_SIZE bytes, sha256 $DUMP_SHA256)."
  UPLOAD_ENABLED=0
elif [[ -z "$BACKUP_BUCKET" ]]; then
  warn "BACKUP_BUCKET is not set: skipping the S3 upload. The pre-migration dump is local-only at $DUMP_PATH ($DUMP_SIZE bytes, sha256 $DUMP_SHA256). Set BACKUP_BUCKET for offsite backups."
  UPLOAD_ENABLED=0
else
  UPLOAD_ENABLED=1
  S3_KEY="postgres/pre-migration/${RUN_ID}.dump"
  log "Uploading s3://${BACKUP_BUCKET}/${S3_KEY} (sha256 $DUMP_SHA256)"
  # AWS CLI v2 with an explicit SHA-256 object checksum. We do not fall back to
  # ETag/MD5: for multipart uploads ETag is not the object content hash.
  if ! aws_cmd s3 cp "$DUMP_PATH" "s3://${BACKUP_BUCKET}/${S3_KEY}" \
        --sse AES256 --checksum-algorithm SHA256; then
    abort "S3 upload failed; migration not run. Local dump kept at $DUMP_PATH."
  fi
  ok "Uploaded s3://${BACKUP_BUCKET}/${S3_KEY} (${DUMP_SIZE} bytes, SSE AES256, SHA-256 checksum requested)"
fi

begin_step 8 "HEAD_OBJECT"
if (( UPLOAD_ENABLED == 0 )); then
  ok "S3 verification skipped (upload disabled)"
else
  REMOTE_SIZE="$(aws_cmd s3api head-object --bucket "$BACKUP_BUCKET" --key "$S3_KEY" \
    --query ContentLength --output text 2>/dev/null || true)"
  # --checksum-mode Enabled makes S3 return the object's ChecksumSHA256 even
  # when the object was not uploaded with a stored checksum. Without it,
  # `aws --query ChecksumSHA256` has no member to select and prints "None".
  REMOTE_SHA256_B64="$(aws_cmd s3api head-object --bucket "$BACKUP_BUCKET" --key "$S3_KEY" \
    --checksum-mode Enabled --query ChecksumSHA256 --output text 2>/dev/null || true)"
  # `aws --query` prints the literal "None" when the response has no such
  # member; normalize it so the missing-checksum abort is reachable.
  if [[ "$REMOTE_SHA256_B64" == "None" ]]; then
    REMOTE_SHA256_B64=""
  fi
  LOCAL_SHA256_B64="$(sha256_hex_to_b64 "$DUMP_SHA256")"

  if [[ -z "$REMOTE_SIZE" || "$REMOTE_SIZE" != "$DUMP_SIZE" ]]; then
    abort "S3 size verification failed (remote=${REMOTE_SIZE:-unknown}, local=$DUMP_SIZE); migration not run. Local dump kept at $DUMP_PATH."
  fi
  if [[ -z "$REMOTE_SHA256_B64" ]]; then
    abort "S3 did not return ChecksumSHA256 for $S3_KEY; refusing to treat size/ETag as proof of content. Migration not run. Local dump kept at $DUMP_PATH. Use AWS CLI v2 with --checksum-algorithm SHA256."
  fi
  if [[ "$REMOTE_SHA256_B64" != "$LOCAL_SHA256_B64" ]]; then
    if [[ "$REMOTE_SHA256_B64" =~ ^[A-Za-z0-9+/=]+-[0-9]+$ ]]; then
      # Composite multipart checksum: the full-object SHA-256 is not directly
      # comparable. Download once and verify the local hash (bounded to this object).
      warn "S3 returned a composite multipart checksum; downloading $S3_KEY once to verify the full SHA-256."
      VERIFY_TMP="$(mktemp /tmp/twodots-verify.XXXXXX)"
      if aws_cmd s3 cp "s3://${BACKUP_BUCKET}/${S3_KEY}" "$VERIFY_TMP" >/dev/null 2>&1 \
         && [[ "$(sha256sum "$VERIFY_TMP" | awk '{print $1}')" == "$DUMP_SHA256" ]]; then
        rm -f "$VERIFY_TMP"
        ok "S3 content verified by full download SHA-256 (composite multipart checksum)"
      else
        rm -f "$VERIFY_TMP" 2>/dev/null || true
        abort "S3 content verification failed (full-download SHA-256 mismatch); migration not run. Local dump kept at $DUMP_PATH."
      fi
    else
      abort "S3 checksum mismatch (remote=${REMOTE_SHA256_B64} local=${LOCAL_SHA256_B64}); migration not run. Local dump kept at $DUMP_PATH."
    fi
  fi
  ok "Verified S3 object size and SHA-256 checksum (${DUMP_SIZE} bytes)"
fi

# ------------------------------- Build -----------------------------------

begin_step 9 "BUILD"
# Image consistency: api/worker/beat must share one explicit image tag when all
# three declare image:. If Compose is build-only (no image:), it will derive
# separate build tags; report that rather than editing the Compose file.
service_image() {
  local svc="$1"
  compose config | awk -v want="$svc" '
    $0 == "  " want ":" { insvc=1; next }
    /^[^[:space:]]/ { insvc=0; next }
    insvc && /^  [A-Za-z0-9][A-Za-z0-9_.-]*:/ { insvc=0; next }
    insvc && /^    image:/ {
      line=$0
      sub(/^    image:[ ]*/, "", line)
      gsub(/^"|"$/, "", line)
      if (line == "null") line=""
      print line
      exit
    }
  '
}

API_IMAGE="$(service_image "$API_SERVICE")"
WORKER_IMAGE="$(service_image worker)"
BEAT_IMAGE="$(service_image beat)"

if [[ -n "$API_IMAGE$WORKER_IMAGE$BEAT_IMAGE" ]]; then
  if [[ -n "$API_IMAGE" && "$API_IMAGE" == "$WORKER_IMAGE" && "$API_IMAGE" == "$BEAT_IMAGE" ]]; then
    ok "api/worker/beat share image tag: $API_IMAGE"
  else
    die "api/worker/beat image references differ (api='${API_IMAGE:-<build-only>}', worker='${WORKER_IMAGE:-<build-only>}', beat='${BEAT_IMAGE:-<build-only>}'). Align the image tags in docker-compose.prod.yml (prod.sh does not edit Compose) and rerun."
  fi
else
  warn "api/worker/beat are build-only (no explicit image: in Compose); Compose will derive separate build tags. They share the build context/Dockerfile in docker-compose.prod.yml. Coordinate with the Compose owner if a single shared tag is required; prod.sh does not edit Compose."
fi

# Build only when requested, the target commit changed, or backend images are
# missing. A cache-enabled build is otherwise unnecessary on an idempotent re-run.
BACKENDS_READY=1
for svc in "$API_SERVICE" worker beat; do
  cid="$(compose ps -aq "$svc" 2>/dev/null | head -n1 || true)"
  if [[ -z "$cid" ]]; then BACKENDS_READY=0; break; fi
  img="$(docker inspect --format '{{.Config.Image}}' "$cid" 2>/dev/null || true)"
  [[ -n "$img" ]] || BACKENDS_READY=0
done

BUILD_NEEDED=0
if (( BUILD_IMAGES == 1 )); then
  BUILD_NEEDED=1
  log "--build requested: rebuilding backend images (cache-enabled)"
elif [[ "$NEW_HEAD" != "$PREV_HEAD" ]]; then
  BUILD_NEEDED=1
  log "Target commit changed ($PREV_HEAD -> $NEW_HEAD): building backend images (cache-enabled)"
elif (( BACKENDS_READY == 0 )); then
  BUILD_NEEDED=1
  log "Backend containers/images not all present for $NEW_HEAD: building (cache-enabled)"
else
  ok "Skipping build: HEAD unchanged and backend containers/images exist (use --build to force)"
fi

if (( BUILD_NEEDED == 1 )); then
  compose build || abort "docker compose build failed; migration not run. Pre-migration dump: $DUMP_PATH"
  ok "Build complete"
fi

# ------------------------------ Migrate ----------------------------------

begin_step 10 "MIGRATE"
# Heuristic only: report whether migration files changed in this deployment.
# prod.sh cannot reliably detect whether the new migrations are backward
# compatible with the running old workers; that is a documented operational
# requirement, not an automated guarantee.
MIG_FILES=()
if [[ -n "$PREV_HEAD" && "$PREV_HEAD" != "$NEW_HEAD" ]]; then
  mapfile -t MIG_FILES < <(git -C "$APP_DIR" diff --name-only "$PREV_HEAD" "$NEW_HEAD" -- '**/migrations/*.py' 2>/dev/null || true)
fi
if (( ${#MIG_FILES[@]} > 0 )); then
  log "Migration files changed in this deployment (${#MIG_FILES[@]} file(s)); review expand/contract compatibility:"
  printf '  %s\n' "${MIG_FILES[@]}"
else
  log "No migration files changed in this deployment (or HEAD is unchanged)."
fi

cat >&2 <<'WARN'
WARNING: Migrations run while the old api/worker/beat containers may still be running.
  - This deploy does NOT stop all services before migrating.
  - Old workers may execute against the new schema. Use expand/contract migrations:
    add nullable/new columns first, deploy code that writes both, backfill, then
    remove old columns in a later release.
  - Destructive migrations (drop column/type change, non-backfilled rewrites)
    require a maintenance window and a tested restore path.
  - This script cannot reliably detect whether new migrations are backward
    compatible with old workers; review the migration diff and coordinate worker
    lifecycle (rolling/one-at-a-time restarts) manually.
  - App rollback does NOT reverse migrations. Database recovery is a separate
    restore into a scratch database (see the failure report/runbook).
WARN

# Verify the exact environment the migrate one-shot receives before running
# migrations. This fails fast with the settings error (missing DATABASE_URL or
# incomplete POSTGRES_*) instead of after a successful dump, and catches a
# stale/incomplete service environment. It loads settings only: it does not
# connect to the database or apply anything.
compose run --rm --no-deps "$API_SERVICE" python -c "import server.settings.prod" \
  || abort "API settings failed to load with the deployed environment; migrations not run. Pre-migration dump: $DUMP_PATH"

compose run --rm "$API_SERVICE" python manage.py migrate --noinput \
  || abort "Migrations failed; the stack was not restarted. Pre-migration dump: $DUMP_PATH"
MIGRATIONS_RAN=1
ok "Migrations applied"

# --------------------------- Model cache ---------------------------------

begin_step 11 "CHOWN"
compose run --rm --user root "$API_SERVICE" chown -R appuser:appuser /app/.cache/huggingface \
  || abort "Model cache chown failed; stack not started. Pre-migration dump: $DUMP_PATH"
ok "Model cache ownership corrected (appuser:appuser)"

# ------------------------------- Start -----------------------------------

begin_step 12 "UP"
compose up -d --remove-orphans || abort "docker compose up failed; pre-migration dump: $DUMP_PATH"
CONTAINERS_RESTARTED=1
ok "Stack started (api/worker/beat/postgres/redis/caddy per Compose)"

# ------------------------------- Health -----------------------------------

# Container helpers. "running" != "healthy" != "functional"; the report below
# distinguishes them. A missing healthcheck is a documented limitation unless
# --require-worker-beat is set.
container_id() {
  compose ps -q "$1" 2>/dev/null | head -n1 || true
}

container_has_healthcheck() {
  local cid="$1" hc
  hc="$(docker inspect --format '{{if .Config.Healthcheck}}yes{{else}}no{{end}}' "$cid" 2>/dev/null || true)"
  [[ "$hc" == "yes" ]]
}

container_health_status() {
  docker inspect --format '{{if .State.Health}}{{.State.Health.Status}}{{else}}none{{end}}' "$1" 2>/dev/null || true
}

container_state() {
  docker inspect --format '{{.State.Status}}' "$1" 2>/dev/null || true
}

# Wait for a service with a healthcheck to be healthy, or (no healthcheck) to be
# running. Bounded by timeout seconds.
wait_healthy_or_running() {
  local svc="$1" timeout_s="$2" cid deadline
  deadline=$((SECONDS + timeout_s))
  while (( SECONDS < deadline )); do
    cid="$(container_id "$svc")"
    if [[ -n "$cid" ]]; then
      if container_has_healthcheck "$cid"; then
        [[ "$(container_health_status "$cid")" == "healthy" ]] && return 0
      else
        [[ "$(container_state "$cid")" == "running" ]] && return 0
      fi
    fi
    sleep 2
  done
  return 1
}

# Wait for a container to be in "running" state only, ignoring any
# (possibly image-inherited, non-authoritative) healthcheck. Used for services
# with no Compose-declared healthcheck: a legitimate non-HTTP scheduler such as
# Celery Beat must not be held hostage by a probe that can never pass.
wait_running_only() {
  local svc="$1" timeout_s="$2" cid deadline
  deadline=$((SECONDS + timeout_s))
  while (( SECONDS < deadline )); do
    cid="$(container_id "$svc")"
    [[ -n "$cid" && "$(container_state "$cid")" == "running" ]] && return 0
    sleep 2
  done
  return 1
}

# Wait for the API to be functional: prefer the container healthcheck (which in
# docker-compose.prod.yml hits /healthz); if there is no healthcheck, exec the
# app's real /healthz inside the container (port 8000 is the compose API port).
wait_api_functional() {
  local timeout_s="${1:-300}" cid deadline
  deadline=$((SECONDS + timeout_s))
  while (( SECONDS < deadline )); do
    cid="$(container_id "$API_SERVICE")"
    if [[ -n "$cid" ]]; then
      if container_has_healthcheck "$cid"; then
        [[ "$(container_health_status "$cid")" == "healthy" ]] && return 0
      elif [[ "$(container_state "$cid")" == "running" ]] && \
           compose exec -T "$API_SERVICE" python -c \
             "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/healthz', timeout=4)" >/dev/null 2>&1; then
        return 0
      fi
    fi
    sleep 3
  done
  return 1
}

# Verify postgres/redis readiness after the stack restart: compose healthcheck if
# present, else the real in-container readiness command (bounded).
wait_service_ready() {
  local svc="$1" check_cmd="$2" timeout_s="${3:-120}" cid deadline
  deadline=$((SECONDS + timeout_s))
  while (( SECONDS < deadline )); do
    cid="$(container_id "$svc")"
    if [[ -n "$cid" ]]; then
      if container_has_healthcheck "$cid"; then
        [[ "$(container_health_status "$cid")" == "healthy" ]] && return 0
      elif compose exec -T "$svc" sh -lc "$check_cmd" >/dev/null 2>&1; then
        return 0
      fi
    fi
    sleep 2
  done
  return 1
}

begin_step 13 "HEALTH"
HEALTH_PROBLEMS=()

if wait_service_ready "$DB_SERVICE" 'pg_isready -U "${POSTGRES_USER:?}" -d "${POSTGRES_DB:?}"' 120; then
  ok "PostgreSQL ready (compose health or pg_isready)"
else
  HEALTH_PROBLEMS+=("$DB_SERVICE not ready")
fi

if wait_service_ready redis 'redis-cli ping | grep -q PONG' 120; then
  ok "Redis ready (compose health or redis-cli ping)"
else
  HEALTH_PROBLEMS+=("redis not ready")
fi

if wait_api_functional 300; then
  ok "API functional (/healthz via container healthcheck or in-container request)"
else
  HEALTH_PROBLEMS+=("$API_SERVICE not functional (/healthz)")
  compose ps || true
  compose logs --tail=150 || true
fi

# Does the Compose service definition itself declare a healthcheck? Only Compose
# configuration counts: the Dockerfile has an image-level HEALTHCHECK that every
# service built from it inherits, but for beat that probe targets :8000, which
# Celery Beat does not listen on, so it can never be an honest liveness signal.
service_has_healthcheck() {
  local svc="$1"
  compose config | awk -v want="$svc" '
    $0 == "  " want ":" { insvc=1; next }
    /^[^[:space:]]/ { insvc=0; next }
    insvc && /^  [A-Za-z0-9][A-Za-z0-9_.-]*:/ { insvc=0; next }
    insvc && /^    healthcheck:[[:space:]]*$/ { found=1; exit }
    END { exit found ? 0 : 1 }
  '
}

# Worker/beat liveness: use healthchecks when present. When absent, default to
# bounded running-state plus a documented limitation; --require-worker-beat turns
# the missing-healthcheck case into a hard failure (no fake commands invented).
# Beat is a scheduler, not a worker: it serves no HTTP on :8000, so the
# image-inherited HEALTHCHECK is not authoritative for it and only a healthcheck
# declared on the beat service in Compose is enforced strictly. Worker keeps its
# container healthcheck. When neither service has an authoritative healthcheck,
# wait for running state ONLY (wait_running_only): the strict
# wait_healthy_or_running would see the image-inherited :8000 probe on beat,
# which can never become healthy, and would report a running container as
# failed. --require-worker-beat keeps the hard failure.
for svc in worker beat; do
  cid="$(container_id "$svc")"
  if [[ -z "$cid" ]]; then
    HEALTH_PROBLEMS+=("$svc container not found")
    continue
  fi
  svc_has_healthcheck=0
  if [[ "$svc" == "beat" ]]; then
    if service_has_healthcheck "$svc"; then
      svc_has_healthcheck=1
    fi
  elif container_has_healthcheck "$cid"; then
    svc_has_healthcheck=1
  fi
  if (( svc_has_healthcheck == 1 )); then
    if wait_healthy_or_running "$svc" 180; then
      ok "$svc healthy (Docker healthcheck)"
    else
      HEALTH_PROBLEMS+=("$svc unhealthy (Docker healthcheck: $(container_health_status "$cid"))")
    fi
  else
    if (( REQUIRE_WORKER_BEAT == 1 )); then
      HEALTH_PROBLEMS+=("$svc has no Docker healthcheck; --require-worker-beat cannot verify liveness")
    else
      warn "$svc has no Docker healthcheck; liveness limited to bounded container running-state checks (add a healthcheck or use --require-worker-beat to enforce it)."
      # No authoritative healthcheck: the container's own state is the only honest
      # signal. Do not call wait_healthy_or_running here — beat's container
      # carries the image-inherited :8000 probe, so that helper would wait for
      # "healthy" forever while Beat legitimately runs.
      if ! wait_running_only "$svc" 60; then
        HEALTH_PROBLEMS+=("$svc not running within 60s (no healthcheck; running-state only)")
      fi
    fi
  fi
done

# Caddy: healthcheck if present; otherwise a /health route if the Caddyfile
# defines one; otherwise a documented limitation (the checked-in Caddyfile has
# no /health route, so running state is the only available signal).
CID="$(container_id caddy)"
if [[ -n "$CID" ]] && container_has_healthcheck "$CID"; then
  if wait_healthy_or_running caddy 120; then
    ok "Caddy healthy (Docker healthcheck)"
  else
    HEALTH_PROBLEMS+=("caddy unhealthy (Docker healthcheck: $(container_health_status "$CID"))")
  fi
elif [[ -f "$(dirname "$COMPOSE_ABS")/Caddyfile" ]] && grep -q '/health' "$(dirname "$COMPOSE_ABS")/Caddyfile" 2>/dev/null; then
  if curl -fsS --max-time 3 http://127.0.0.1/health >/dev/null 2>&1; then
    ok "Caddy /health OK"
  else
    HEALTH_PROBLEMS+=("Caddy /health endpoint is configured but failing")
  fi
else
  warn "Caddy has no Docker healthcheck and the Caddyfile defines no /health route; relying on bounded container running-state checks (documented limitation)."
  if ! wait_healthy_or_running caddy 60; then
    HEALTH_PROBLEMS+=("caddy not running within 60s (no healthcheck//health route; running-state only)")
  fi
fi

# External HTTPS check (bounded retries). Fail closed by default; the documented
# escape hatch is --skip-public-health for environments where the public
# hostname is not wired yet.
if (( SKIP_PUBLIC_HEALTH == 1 )); then
  warn "Skipping external HTTPS check for $EXPECTED_PUBLIC_URL (--skip-public-health). This is a documented limitation, not proof of public availability."
elif command -v curl >/dev/null 2>&1; then
  public_ok=0
  for _ in $(seq 1 10); do
    if curl -fsS --max-time 10 -o /dev/null "$EXPECTED_PUBLIC_URL"; then
      public_ok=1
      break
    fi
    sleep 3
  done
  if (( public_ok == 1 )); then
    ok "External HTTPS OK: $EXPECTED_PUBLIC_URL"
  else
    HEALTH_PROBLEMS+=("external HTTPS check failed: $EXPECTED_PUBLIC_URL")
  fi
else
  HEALTH_PROBLEMS+=("curl not found; cannot run external HTTPS check for $EXPECTED_PUBLIC_URL")
fi

if (( ${#HEALTH_PROBLEMS[@]} > 0 )); then
  printf '\nHealth results (running != healthy != functional):\n' >&2
  printf '  %s\n' "${HEALTH_PROBLEMS[@]}" >&2
  abort "Health check failed: ${HEALTH_PROBLEMS[*]}. Pre-migration dump: $DUMP_PATH (sha256 $DUMP_SHA256)."
fi
ok "All configured health checks passed (API functional, DB/Redis ready, worker/beat/Caddy as verifiable)"

# -------------------------------- Cron -----------------------------------

begin_step 14 "CRON_INSTALL"

# Re-validate (also done in preflight, step 1): exactly five fields, six rejected.
validate_backup_cron

ensure_dir "$BIN_DIR" 0755
ensure_dir "$CRON_DIR" 0755
ensure_dir "$LOG_DIR" 0750

# Render the generated backup script from a template. The template is quoted so
# no value is expanded at generation time; placeholders are replaced with bash
# parameter expansion (no sed escaping issues). The script supports ENV_FILE,
# takes a flock, validates the archive with pg_restore -l before upload, uploads
# with an S3 SHA-256 checksum, verifies size+checksum after upload, logs failures
# explicitly, and applies a conservative best-effort retention after a verified
# upload (keep newest RETAIN_COUNT and everything newer than RETAIN_DAYS).
render_backup_script() {
  local src="$1" dst="$2" content
  content="$(cat "$src")"
  content="${content//__APP_DIR__/$APP_DIR}"
  content="${content//__COMPOSE_FILE__/$COMPOSE_ABS}"
  content="${content//__ENV_FILE__/$ENV_FILE_ABS}"
  content="${content//__BACKUP_BUCKET__/$BACKUP_BUCKET}"
  content="${content//__REGION__/$AWS_REGION}"
  content="${content//__DB_SERVICE__/$DB_SERVICE}"
  content="${content//__RETAIN_DAYS__/$RETAIN_DAYS}"
  content="${content//__RETAIN_COUNT__/$RETAIN_COUNT}"
  printf '%s\n' "$content" > "$dst"
}

BACKUP_SCRIPT_TMP="$TMP_DIR/twodots-db-backup"
cat > "$BACKUP_SCRIPT_TMP" <<'BACKUP'
#!/usr/bin/env bash
set -Eeuo pipefail
umask 077
APP_DIR="__APP_DIR__"
COMPOSE_FILE="__COMPOSE_FILE__"
ENV_FILE="__ENV_FILE__"
BACKUP_BUCKET="__BACKUP_BUCKET__"
REGION="__REGION__"
DB_SERVICE="__DB_SERVICE__"
RETAIN_DAYS="__RETAIN_DAYS__"
RETAIN_COUNT="__RETAIN_COUNT__"

log()  { printf '[%s] %s\n' "$(date -Is)" "$*"; }
warn() { printf '[%s] WARN: %s\n' "$(date -Is)" "$*" >&2; }
die()  { printf '[%s] ERROR: %s\n' "$(date -Is)" "$*" >&2; exit 1; }
trap 'rc=$?; if (( rc != 0 )); then log "ERROR: backup failed at line $LINENO (exit $rc)"; fi' ERR

# Hex SHA-256 -> base64 of the raw digest bytes (the form S3 returns as
# ChecksumSHA256; base64 of the hex string would never match).
sha256_hex_to_b64() {
  local hex="$1" fmt="" i
  for (( i = 0; i < ${#hex}; i += 2 )); do
    fmt+="\\x${hex:i:2}"
  done
  printf "$fmt" | base64 -w0
}

# Prevent overlapping runs: a concurrent backup is not a second copy, it is two
# writers. The kernel releases the lock when this process exits.
LOCK_FILE="${BACKUP_LOCK_FILE:-/var/lock/twodots-db-backup.lock}"
if ! exec 9>"$LOCK_FILE" 2>/dev/null; then
  LOCK_FILE="/tmp/twodots-db-backup.lock"
  exec 9>"$LOCK_FILE" || die "Cannot open backup lock file (tried /var/lock and /tmp)"
  log "Warning: using $LOCK_FILE (could not open /var/lock/twodots-db-backup.lock)"
fi
if ! flock -n 9; then
  log "Another backup holds $LOCK_FILE; skipping this run."
  exit 0
fi

[[ -n "$BACKUP_BUCKET" ]] || die "BACKUP_BUCKET is empty; refusing to upload to an empty target."
command -v flock >/dev/null 2>&1 || die "flock not found (cannot take the backup lock; refusing to run unlocked)"
command -v aws >/dev/null 2>&1 || die "aws CLI not found"
command -v sha256sum >/dev/null 2>&1 || die "sha256sum not found"

STAMP="$(date -u +%Y%m%dT%H%M%SZ)-$$"
TMP="$(mktemp /tmp/twodots-db-backup.XXXXXX.dump)"
trap 'rm -f "$TMP"' EXIT
log "Starting backup (key postgres/${STAMP}.dump)"

cd "$APP_DIR" || die "APP_DIR not found: $APP_DIR"
docker compose --env-file "$ENV_FILE" -f "$COMPOSE_FILE" exec -T "$DB_SERVICE" sh -lc '
  : "${POSTGRES_USER:?POSTGRES_USER is not set}"
  : "${POSTGRES_DB:?POSTGRES_DB is not set}"
  exec pg_dump -Fc -U "$POSTGRES_USER" -d "$POSTGRES_DB"
' > "$TMP" || die "pg_dump failed"
[[ -s "$TMP" ]] || die "pg_dump produced an empty dump"
LOCAL_SIZE="$(wc -c <"$TMP" | tr -d '[:space:]')"
LOCAL_SHA256="$(sha256sum "$TMP" | awk '{print $1}')"
log "Dump: $LOCAL_SIZE bytes sha256=$LOCAL_SHA256"

# Archive listing only: NOT proof of restorability. The scheduled restore test
# is a separate operation (scratch DB -> restore -> smoke checks -> drop).
docker compose --env-file "$ENV_FILE" -f "$COMPOSE_FILE" run --rm \
  -v "$TMP:/tmp/backup.dump:ro" "$DB_SERVICE" pg_restore -l /tmp/backup.dump >/dev/null \
  || die "pg_restore -l rejected the dump archive (listing only, not a restore test)"

KEY="postgres/${STAMP}.dump"
# AWS CLI v2 SHA-256 object checksum. No ETag/MD5 fallback.
aws --region "$REGION" s3 cp "$TMP" "s3://${BACKUP_BUCKET}/${KEY}" \
  --sse AES256 --checksum-algorithm SHA256 || die "S3 upload failed"

REMOTE_SIZE="$(aws --region "$REGION" s3api head-object --bucket "$BACKUP_BUCKET" --key "$KEY" --query ContentLength --output text 2>/dev/null || true)"
# --checksum-mode Enabled makes S3 return the object's ChecksumSHA256 even
# when the object was not uploaded with a stored checksum. Without it,
# `aws --query ChecksumSHA256` has no member to select and prints "None".
REMOTE_SHA256_B64="$(aws --region "$REGION" s3api head-object --bucket "$BACKUP_BUCKET" --key "$KEY" --checksum-mode Enabled --query ChecksumSHA256 --output text 2>/dev/null || true)"
# `aws --query` prints the literal "None" when the response has no such
# member; normalize it so the missing-checksum abort is reachable.
if [[ "$REMOTE_SHA256_B64" == "None" ]]; then
  REMOTE_SHA256_B64=""
fi
LOCAL_SHA256_B64="$(sha256_hex_to_b64 "$LOCAL_SHA256")"

if [[ -z "$REMOTE_SIZE" || "$REMOTE_SIZE" != "$LOCAL_SIZE" ]]; then
  die "S3 size verification failed (remote=${REMOTE_SIZE:-unknown} local=$LOCAL_SIZE)"
fi
if [[ -z "$REMOTE_SHA256_B64" ]]; then
  die "S3 ChecksumSHA256 missing; refusing to treat size/ETag as proof of content"
fi
if [[ "$REMOTE_SHA256_B64" != "$LOCAL_SHA256_B64" ]]; then
  if [[ "$REMOTE_SHA256_B64" =~ ^[A-Za-z0-9+/=]+-[0-9]+$ ]]; then
    log "Composite multipart checksum; downloading object once for full SHA-256 verification"
    VERIFY_TMP="$(mktemp /tmp/twodots-verify.XXXXXX)"
    if aws --region "$REGION" s3 cp "s3://${BACKUP_BUCKET}/${KEY}" "$VERIFY_TMP" >/dev/null 2>&1 \
       && [[ "$(sha256sum "$VERIFY_TMP" | awk '{print $1}')" == "$LOCAL_SHA256" ]]; then
      rm -f "$VERIFY_TMP"
    else
      rm -f "$VERIFY_TMP" 2>/dev/null || true
      die "S3 content verification failed (full-download SHA-256 mismatch)"
    fi
  else
    die "S3 checksum mismatch (remote=${REMOTE_SHA256_B64} local=${LOCAL_SHA256_B64})"
  fi
fi
log "Uploaded and verified s3://${BACKUP_BUCKET}/${KEY} (${LOCAL_SIZE} bytes sha256=${LOCAL_SHA256})"

# Conservative retention, best-effort and after a verified upload. Keep the
# newest RETAIN_COUNT dumps and every dump newer than RETAIN_DAYS. Only keys
# under postgres/ ending in .dump are considered; noncurrent versions and other
# prefixes are untouched. If list/delete is not permitted (IAM), log and continue:
# the verified upload is the primary result.
if [[ "$RETAIN_DAYS" =~ ^[0-9]+$ && "$RETAIN_DAYS" -gt 0 && "$RETAIN_COUNT" =~ ^[0-9]+$ ]]; then
  CUTOFF="$(date -u -d "-${RETAIN_DAYS} days" +%Y%m%dT%H%M%SZ)"
  KEYS=()
  if RETENTION_LIST="$(aws --region "$REGION" s3api list-objects-v2 --bucket "$BACKUP_BUCKET" \
      --prefix "postgres/" --query "Contents[?ends_with(Key, '.dump')].Key" --output text 2>/dev/null)"; then
    if [[ -n "$RETENTION_LIST" ]]; then
      mapfile -t KEYS < <(printf '%s\n' "$RETENTION_LIST" | tr '\t' '\n' | sort)
    fi
  else
    warn "Retention listing failed (IAM may lack s3:ListBucket); the verified upload is intact and no old dumps were deleted."
  fi
  TOTAL="${#KEYS[@]}"
  IDX=0
  for key in "${KEYS[@]}"; do
    [[ -n "$key" ]] || continue
    IDX=$((IDX + 1))
    if [[ "$key" < "postgres/${CUTOFF}" ]]; then
      REMAINING=$((TOTAL - IDX + 1))
      if (( REMAINING > RETAIN_COUNT )); then
        log "Retention: deleting old backup $key (keep newest ${RETAIN_COUNT}, retain ${RETAIN_DAYS} days)"
        aws --region "$REGION" s3api delete-object --bucket "$BACKUP_BUCKET" --key "$key" >/dev/null 2>&1 \
          || warn "Retention delete failed for $key (IAM may lack s3:DeleteObject); the verified upload is intact."
      fi
    fi
  done
else
  warn "Retention not enabled (RETAIN_DAYS/RETAIN_COUNT must be positive integers); old dumps are not deleted automatically."
fi
log "Backup complete: s3://${BACKUP_BUCKET}/${KEY}"
BACKUP

render_backup_script "$BACKUP_SCRIPT_TMP" "${BACKUP_SCRIPT_TMP}.rendered"
chmod 0700 "${BACKUP_SCRIPT_TMP}.rendered"
bash -n "${BACKUP_SCRIPT_TMP}.rendered" || die "Generated backup script failed syntax validation"
BACKUP_SCRIPT_TMP="${BACKUP_SCRIPT_TMP}.rendered"

CRON_NAME="$CRON_DIR/twodots-db-backup"

if [[ -z "$BACKUP_BUCKET" ]]; then
  # Reconcile: if an obsolete job exists, preserve its content, remove it, and
  # verify removal. Do not leave a cron job that would fail or use a stale bucket.
  if [[ -f "$CRON_NAME" ]]; then
    disabled_copy="$LOG_DIR/twodots-db-backup.cron.disabled"
    install_file 0600 "$CRON_NAME" "$disabled_copy" \
      || die "Could not preserve the obsolete cron file to $disabled_copy"
    if [[ -w "$CRON_DIR" ]]; then
      rm -f "$CRON_NAME" || die "Could not remove obsolete cron job $CRON_NAME"
    else
      "${SUDO[@]}" rm -f "$CRON_NAME" || die "Could not remove obsolete cron job $CRON_NAME (permissions?); fix manually and rerun."
    fi
    [[ ! -e "$CRON_NAME" ]] || die "Obsolete cron job $CRON_NAME still exists after removal"
    warn "BACKUP_BUCKET is unset: removed obsolete cron job $CRON_NAME (content preserved at $disabled_copy)."
  else
    ok "No BACKUP_BUCKET and no cron job installed; nothing to reconcile"
  fi
  CRON_INSTALLED=0
else
  CRON_TMP="$TMP_DIR/twodots-db-backup.cron"
  printf '%s root %s/twodots-db-backup >> %s/db-backup.log 2>&1\n' \
    "$BACKUP_CRON" "$BIN_DIR" "$LOG_DIR" >"$CRON_TMP"

  # Install the new backup script and stage the cron.d entry, verify it, then
  # atomically replace the old entry only after the new content/mode/ownership
  # verify. This avoids leaving an unverified cron job active.
  install_root_file 0700 "$BACKUP_SCRIPT_TMP" "$BIN_DIR/twodots-db-backup" root root
  # The installed script is root:root 0700 by contract; a non-root deploy
  # user cannot read it, so validate the installed copy with root privileges.
  "${SUDO[@]}" bash -n "$BIN_DIR/twodots-db-backup" || die "Installed backup script failed syntax validation: $BIN_DIR/twodots-db-backup"
  "${SUDO[@]}" grep -Fq "BACKUP_BUCKET=\"$BACKUP_BUCKET\"" "$BIN_DIR/twodots-db-backup" \
    || die "Installed backup script does not contain the expected BACKUP_BUCKET"
  ensure_file "$LOG_DIR/db-backup.log" 0600
  if is_system_path "$LOG_DIR"; then
    "${SUDO[@]}" chown root:root "$LOG_DIR/db-backup.log" 2>/dev/null || true
  fi

  STAGE_CRON="$CRON_DIR/.twodots-db-backup.new"
  install_root_file 0644 "$CRON_TMP" "$STAGE_CRON" root root
  grep -Fq "$BACKUP_CRON root $BIN_DIR/twodots-db-backup >> $LOG_DIR/db-backup.log" "$STAGE_CRON" \
    || die "Staged cron file content verification failed: $STAGE_CRON"
  verify_root_owned "$STAGE_CRON" 644
  if [[ -w "$CRON_DIR" ]]; then
    mv -f "$STAGE_CRON" "$CRON_NAME" || die "Could not atomically replace $CRON_NAME"
  else
    "${SUDO[@]}" mv -f "$STAGE_CRON" "$CRON_NAME" || die "Could not atomically replace $CRON_NAME"
  fi
  grep -Fq "$BACKUP_CRON root $BIN_DIR/twodots-db-backup >> $LOG_DIR/db-backup.log" "$CRON_NAME" \
    || die "Cron file content verification failed after install: $CRON_NAME"
  verify_root_owned "$CRON_NAME" 644
  verify_root_owned "$BIN_DIR/twodots-db-backup" 700
  if is_system_path "$LOG_DIR"; then
    verify_root_owned "$LOG_DIR/db-backup.log" 600
  else
    perms="$(stat -c '%a' "$LOG_DIR/db-backup.log")"
    [[ "$perms" == "600" ]] || die "Could not verify $LOG_DIR/db-backup.log is 0600 (now $perms)"
  fi

  "${SUDO[@]}" systemctl enable --now cron || die "Could not enable/start cron"
  CRON_INSTALLED=1
  ok "Installed $BIN_DIR/twodots-db-backup (0700) and $CRON_NAME (0644, schedule $BACKUP_CRON, 5 fields); cron enabled"
  warn "The backup script uses the EC2 instance role (root cron). Retention needs s3:ListBucket/s3:DeleteObject; the deploy.sh instance policy may need s3:DeleteObject added. Retention failures are warned, not fatal, after a verified upload."
fi

# ---------------------------- Initial backup -----------------------------

begin_step 15 "INITIAL_BACKUP"
if [[ -z "$BACKUP_BUCKET" ]]; then
  warn "Skipping the initial backup: BACKUP_BUCKET is not set (no offsite backup configured)."
  ok "Initial backup skipped (no bucket)"
elif ! "${SUDO[@]}" test -x "$BIN_DIR/twodots-db-backup"; then
  abort "Backup script missing/not executable: $BIN_DIR/twodots-db-backup (cron install did not complete)"
else
  "${SUDO[@]}" "$BIN_DIR/twodots-db-backup" \
    || abort "Initial backup failed; the daily cron job is installed but the first run failed. Check $LOG_DIR/db-backup.log. Pre-migration dump: $DUMP_PATH (sha256 $DUMP_SHA256)."
  ok "Initial backup uploaded and verified via $BIN_DIR/twodots-db-backup"
fi

# ------------------------------ Summary ----------------------------------

log "Deployment summary"
printf '  Previous HEAD: %s\n' "$PREV_HEAD"
printf '  New HEAD:      %s\n' "$NEW_HEAD"
printf '  Target:        %s\n' "$TARGET_DESC"
printf '  Pre-migration dump: %s (%s bytes, sha256 %s)\n' "$DUMP_PATH" "$DUMP_SIZE" "$DUMP_SHA256"
if (( UPLOAD_ENABLED == 1 )); then
  printf '  Offsite copy:       s3://%s/%s (pre-migration size+SHA-256 verified)\n' "$BACKUP_BUCKET" "$S3_KEY"
elif [[ "$NO_UPLOAD" -eq 1 && -n "$BACKUP_BUCKET" ]]; then
  printf '  Offsite copy:       pre-migration upload skipped (--no-upload); the separate initial backup may still run\n'
else
  printf '  Offsite copy:       none for this run (BACKUP_BUCKET unset)\n'
fi
if (( CRON_INSTALLED == 1 )); then
  printf '  Daily cron:       %s (schedule %s, 5 fields)\n' "$BIN_DIR/twodots-db-backup" "$BACKUP_CRON"
else
  printf '  Daily cron:       not installed/active (BACKUP_BUCKET unset)\n'
fi
if (( BUILD_IMAGES == 1 )); then
  BUILD_DESC="forced (--build)"
elif [[ "$NEW_HEAD" != "$PREV_HEAD" ]]; then
  BUILD_DESC="built (target commit changed)"
elif (( BACKENDS_READY == 1 )); then
  BUILD_DESC="skipped (HEAD unchanged, backend images present)"
else
  BUILD_DESC="built (backend images missing)"
fi
printf '  Build:            %s\n' "$BUILD_DESC"
printf '  Migrations applied: %s\n' "$([[ "$MIGRATIONS_RAN" == "1" ]] && echo yes || echo no)"
printf '  Containers restarted: %s\n' "$([[ "$CONTAINERS_RESTARTED" == "1" ]] && echo yes || echo no)"
cat <<'NOTE'

Integrity / restore notes
  - pg_restore -l is an archive TOC listing, NOT proof of restorability.
  - A scheduled restore test (scratch DB -> restore -> smoke checks -> drop) is
    required. This script never restores production automatically.
  - App rollback does NOT reverse migrations; DB recovery is separate.
NOTE

if (( DELETE_DUMP_AFTER_SUCCESS == 1 )); then
  if (( UPLOAD_ENABLED == 1 )); then
    rm -f -- "$DUMP_PATH" && ok "Local pre-migration dump removed after successful upload+health (--delete-dump-after-success)"
  else
    warn "--delete-dump-after-success ignored: no S3 upload this run; local dump kept at $DUMP_PATH"
  fi
else
  ok "Local pre-migration dump retained for rollback: $DUMP_PATH ($DUMP_SIZE bytes, sha256 $DUMP_SHA256)"
fi

ok "Deployment complete: $NEW_HEAD is healthy."
