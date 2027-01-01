#!/usr/bin/env bash
#
# prod.sh — server-side deploy for the Twodots backend on the EC2 host.
#
# Run ON THE SERVER as the ubuntu user, from /opt/twodots:
#
#   cd /opt/twodots && ./prod.sh
#   cd /opt/twodots && ./prod.sh --sha <commit-sha>
#   cd /opt/twodots && ./prod.sh --allow-placeholders
#
# Order (mirrors deploy.sh and the CI deploy job):
#   preflight -> fetch/checkout -> start DB -> pg_isready -> pg_dump -Fc
#   -> pg_restore -l validation -> optional S3 upload + size check -> build
#   -> migrate -> model-cache chown -> up -d -> health -> cron install
#   -> initial backup.
#
# Safety properties:
#   - Never edits, creates, or deletes .env.
#   - Refuses to run when Razorpay/EMAIL settings are placeholders unless
#     --allow-placeholders is passed (then it warns that checkout, payments,
#     and email are non-functional).
#   - Takes a verified pre-migration dump BEFORE any migration and aborts
#     before build/migrate if the dump, its archive validation, or the S3
#     object (when enabled) is missing or has the wrong size.
#   - Resolves containers through `docker compose ps -q`; it never hard-codes
#     a container name (it uses the Compose service name only).
#   - Refuses to run if Compose defines a client/frontend service (the
#     frontend is Vercel-only).
#   - Is safe to re-run: every run takes a fresh pre-migration dump.
#
# Requirements on the host: bash 4+, git, docker + Compose plugin, and the
# AWS CLI only when a pre-migration backup is uploaded to S3. Installing
# /usr/local/bin/twodots-db-backup and /etc/cron.d/twodots-db-backup requires
# root; the script uses sudo when the current user is not root and those
# paths are not writable. On the EC2 host, ubuntu normally has sudo access.
#
# Environment overrides (defaults are the production paths):
#   APP_DIR, COMPOSE_FILE, ENV_FILE, DB_SERVICE, API_SERVICE, BACKUP_BUCKET,
#   AWS_REGION, BACKUP_CRON, BIN_DIR, CRON_DIR, LOG_DIR, GITHUB_TOKEN.
# GITHUB_TOKEN is used only if a plain `git fetch origin main` fails and the
# repository is private (deploy.sh used an ephemeral token that is not stored
# on the host). It is never printed or written to disk.
#
set -Eeuo pipefail
IFS=$'\n\t'
umask 077

APP_DIR="${APP_DIR:-/opt/twodots}"
COMPOSE_FILE="${COMPOSE_FILE:-docker-compose.prod.yml}"
ENV_FILE="${ENV_FILE:-$APP_DIR/.env}"
DB_SERVICE="${DB_SERVICE:-postgres}"
API_SERVICE="${API_SERVICE:-api}"
BACKUP_BUCKET="${BACKUP_BUCKET:-}"
AWS_REGION="${AWS_REGION:-ap-south-1}"
BACKUP_CRON="${BACKUP_CRON:-17 2 * * *}"
BIN_DIR="${BIN_DIR:-/usr/local/bin}"
CRON_DIR="${CRON_DIR:-/etc/cron.d}"
LOG_DIR="${LOG_DIR:-/var/log/twodots}"

ALLOW_PLACEHOLDERS=0
NO_UPLOAD=0
DEPLOY_SHA=""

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
die()  { printf '\n%s[ERROR]%s %s\n' "$C_RED" "$C_RESET" "$*" >&2; exit 1; }
fail() { printf '\n%s[FAIL]%s %s\n' "$C_RED" "$C_RESET" "$*" >&2; exit 1; }

usage() {
  cat <<'USAGE'
Usage: ./prod.sh [--sha <commit-sha>] [--allow-placeholders] [--no-upload]

Deploy the Twodots backend on this host (run as ubuntu from /opt/twodots).

  (no options)           deploy origin/main
  --sha <sha>            fetch and check out that commit (detached HEAD)
  --allow-placeholders   proceed even when Razorpay/EMAIL_URL values are
                         placeholders; warns that checkout/payments/email are
                         non-functional
  --no-upload            skip uploading this run's pre-migration dump to S3
                         (the local dump is kept and printed)

Environment overrides: APP_DIR, COMPOSE_FILE, ENV_FILE, DB_SERVICE,
API_SERVICE, BACKUP_BUCKET, AWS_REGION, BACKUP_CRON, BIN_DIR, CRON_DIR,
LOG_DIR, GITHUB_TOKEN.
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
    --no-upload)
      NO_UPLOAD=1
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


TOTAL_STEPS=15
CURRENT_STEP=0
begin_step() {
  CURRENT_STEP="$1"
  printf '\n%s=== STEP %d/%d: %s ===%s\n' "$C_CYAN" "$CURRENT_STEP" "$TOTAL_STEPS" "$2" "$C_RESET"
}
pass() { printf '%s[PASS]%s %s\n' "$C_GREEN" "$C_RESET" "$*"; }

# ------------------------------ State -----------------------------------

PREV_HEAD=""
NEW_HEAD=""
TARGET_DESC=""
DUMP_PATH=""
DUMP_SIZE=""
S3_KEY=""
UPLOAD_ENABLED=0
CRON_INSTALLED=0
PG_USER="twodots"
PG_DB="twodots"
TMP_DIR="$(mktemp -d)"

cleanup() {
  if [[ -n "${TMP_DIR:-}" && -d "${TMP_DIR:-}" ]]; then
    rm -rf "$TMP_DIR"
  fi
}
trap cleanup EXIT

print_rollback_hint() {
  local pg_user="${PG_USER:-twodots}" pg_db="${PG_DB:-twodots}"
  {
    printf '\n--- Rollback ------------------------------------------------\n'
    printf 'Previous HEAD: %s\n' "${PREV_HEAD:-<unknown>}"
    printf 'Current HEAD:  %s\n' "${NEW_HEAD:-<unknown>}"
    if [[ -n "${DUMP_PATH:-}" && -f "${DUMP_PATH:-}" ]]; then
      printf 'Pre-migration dump: %s (%s bytes)\n' "$DUMP_PATH" "${DUMP_SIZE:-unknown}"
      if [[ "${UPLOAD_ENABLED:-0}" == "1" && -n "${BACKUP_BUCKET:-}" && -n "${S3_KEY:-}" ]]; then
        printf 'Offsite copy:       s3://%s/%s\n' "$BACKUP_BUCKET" "$S3_KEY"
      fi
      printf '\nFastest rollback: redeploy the previous commit (prod.sh takes a fresh\n'
      printf 'pre-migration backup before migrating):\n'
      printf '  cd %s && ./prod.sh --sha %s\n' "$APP_DIR" "${PREV_HEAD:-<sha>}"
      printf '\nDatabase rollback (scratch database, then switch; stop the API first):\n'
      printf '  cd %s\n' "$APP_DIR"
      printf "  docker compose --env-file .env -f %s exec -T %s sh -lc '\n" "$COMPOSE_FILE" "$DB_SERVICE"
      printf "    'dropdb --if-exists -U %s %s_rollback && createdb -U %s %s_rollback'\n" \
        "$pg_user" "$pg_db" "$pg_user" "$pg_db"
      printf '  docker compose --env-file .env -f %s exec -T %s pg_restore -U %s -d %s_rollback < %s\n' \
        "$COMPOSE_FILE" "$DB_SERVICE" "$pg_user" "$pg_db" "${DUMP_PATH:-<dump>}"
      printf '\nNote: schema rollback is not automatic. Restore into a scratch database\n'
      printf 'and validate the app before switching production traffic.\n'
    else
      printf 'No pre-migration dump is available for this run.\n'
    fi
  } >&2
}

abort() {
  printf '\n%s[FAIL]%s %s\n' "$C_RED" "$C_RESET" "$*" >&2
  print_rollback_hint
  exit 1
}

on_err() {
  local rc=$?
  printf '\n%s[FAIL]%s unexpected error at line %s (step %s/%s)\n' \
    "$C_RED" "$C_RESET" "${LINENO:-?}" "${CURRENT_STEP:-0}" "$TOTAL_STEPS" >&2
  print_rollback_hint
  exit "$rc"
}
trap on_err ERR

# ---------------------------- Helpers -----------------------------------

compose() { docker compose --env-file "$ENV_FILE" -f "$COMPOSE_FILE" "$@"; }

aws_cmd() {
  if [[ -n "$AWS_REGION" ]]; then
    aws --region "$AWS_REGION" "$@"
  else
    aws "$@"
  fi
}

# Read one KEY=value from .env without evaluating it and without printing it.
# Strips one layer of matching quotes and a trailing CR.
env_get() {
  local key="$1" line value
  line="$(grep -E "^[[:space:]]*(export[[:space:]]+)?${key}=" "$ENV_FILE" 2>/dev/null | tail -n1 || true)"
  [[ -n "$line" ]] || return 1
  value="${line#*=}"
  value="${value%$'\r'}"
  if (( ${#value} >= 2 )); then
    if [[ "$value" == \"*\" && "$value" == *\" ]]; then
      value="${value:1:${#value}-2}"
    elif [[ "$value" == \'*\' && "$value" == *\' ]]; then
      value="${value:1:${#value}-2}"
    fi
  fi
  printf '%s' "$value"
}

check_env_permissions() {
  local perms
  perms="$(stat -c '%a' "$ENV_FILE" 2>/dev/null || true)"
  [[ "$perms" =~ ^[0-7]{3,4}$ ]] || return 0
  if (( (8#$perms & 8#077) != 0 )); then
    warn "$ENV_FILE is readable by group/other (mode $perms). It contains secrets; tighten it to 0600."
  fi
}

# Fail closed on DEBUG/secret/placeholder problems. Prints variable names
# only, never values.
validate_env_guards() {
  local allow="$1" debug_value secret_key key value lower
  local -a violations=()

  [[ -f "$ENV_FILE" ]] || die "Missing environment file: $ENV_FILE (prod.sh never creates or edits it)"
  [[ -r "$ENV_FILE" ]] || die "Environment file is not readable: $ENV_FILE"

  debug_value="$(env_get DEBUG || true)"
  case "${debug_value,,}" in
    false|0) ;;
    *) die "DEBUG must be False in production (found: '${debug_value:-<missing>}') in $ENV_FILE" ;;
  esac

  secret_key="$(env_get DJANGO_SECRET_KEY || true)"
  [[ -n "$secret_key" ]] || die "DJANGO_SECRET_KEY is missing or empty in $ENV_FILE"

  for key in RAZORPAY_KEY_ID RAZORPAY_KEY_SECRET RAZORPAY_WEBHOOK_SECRET EMAIL_URL; do
    value="$(env_get "$key" || true)"
    [[ -n "$value" ]] || continue
    # Mirror deploy.sh: the token is upper-case REPLACE. EMAIL_URL domains are
    # matched case-insensitively because DNS is case-insensitive.
    if [[ "$value" == *REPLACE* ]]; then
      violations+=("$key")
    elif [[ "$key" == "EMAIL_URL" && "${value,,}" == *example.com* ]]; then
      violations+=("$key")
    fi
  done

  if (( ${#violations[@]} > 0 )); then
    if [[ "$allow" == "1" ]]; then
      warn "PLACEHOLDER VALUES DETECTED in: ${violations[*]}"
      warn "Proceeding because --allow-placeholders was passed."
      warn "=================================================================="
      warn " WARNING: checkout, Razorpay payments, and email are NON-FUNCTIONAL."
      warn " Set real RAZORPAY_KEY_ID/KEY_SECRET/WEBHOOK_SECRET and EMAIL_URL"
      warn " before accepting real traffic. Values are never printed."
      warn "=================================================================="
    else
      die "Refusing to deploy: placeholder values in: ${violations[*]}. Set real values in $ENV_FILE, or pass --allow-placeholders to proceed knowingly (payments/email will be non-functional)."
    fi
  fi

  for key in RAZORPAY_KEY_ID RAZORPAY_KEY_SECRET RAZORPAY_WEBHOOK_SECRET; do
    if [[ -z "$(env_get "$key" || true)" ]]; then
      warn "$key is empty in $ENV_FILE; Razorpay checkout/payments will fail."
    fi
  done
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
log "Compose file: $COMPOSE_FILE"
log "API service: $API_SERVICE | DB service: $DB_SERVICE"

[[ -d "$APP_DIR" ]] || die "Application directory not found: $APP_DIR"
[[ -f "$APP_DIR/$COMPOSE_FILE" ]] || die "Compose file not found: $APP_DIR/$COMPOSE_FILE"
[[ -f "$ENV_FILE" ]] || die "Environment file not found: $ENV_FILE (prod.sh never creates or edits it)"
[[ -r "$ENV_FILE" ]] || die "Environment file is not readable: $ENV_FILE"
check_env_permissions

for bin in docker git; do
  command -v "$bin" >/dev/null 2>&1 || die "Required command not found: $bin"
done
docker compose version >/dev/null 2>&1 || die "Docker Compose v2 plugin is not available ('docker compose version' failed)"

SERVICES_FILE="$TMP_DIR/services"
if ! docker compose --env-file "$ENV_FILE" -f "$COMPOSE_FILE" config --services \
    >"$SERVICES_FILE" 2>"$TMP_DIR/services.err"; then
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

has_service "$API_SERVICE" || die "API service '$API_SERVICE' is not defined in $COMPOSE_FILE. Defined services: ${SERVICES[*]}"
has_service "$DB_SERVICE" || die "Database service '$DB_SERVICE' is not defined in $COMPOSE_FILE. Defined services: ${SERVICES[*]}"

# The frontend is Vercel-only. If a client/frontend service appears in the
# Compose file, fail closed instead of building/deploying it.
for svc in "${SERVICES[@]}"; do
  case "${svc,,}" in
    *client*|*frontend*|web)
      die "Refusing to deploy: service '$svc' looks like a client/frontend service. The frontend is Vercel-only; $COMPOSE_FILE must contain only backend services."
      ;;
  esac
done

ok "Compose services: ${SERVICES[*]}"
ok "Using API_SERVICE=$API_SERVICE and DB_SERVICE=$DB_SERVICE (resolved from Compose; no hard-coded container names)"

PG_USER="$(env_get POSTGRES_USER || true)"; PG_USER="${PG_USER:-twodots}"
PG_DB="$(env_get POSTGRES_DB || true)"; PG_DB="${PG_DB:-twodots}"

# BACKUP_BUCKET is normally exported by the operator. If it is not set in the
# environment, fall back to a non-secret value in .env (read-only; .env is
# never modified). An empty value still means "local-only backups".
if [[ -z "$BACKUP_BUCKET" ]]; then
  backup_bucket_from_env="$(env_get BACKUP_BUCKET || true)"
  if [[ -n "$backup_bucket_from_env" ]]; then
    BACKUP_BUCKET="$backup_bucket_from_env"
    log "BACKUP_BUCKET read from $ENV_FILE"
  fi
fi

validate_env_guards "$ALLOW_PLACEHOLDERS"
ok "Config and preflight passed (DEBUG=False, DJANGO_SECRET_KEY set, no blocking placeholders)"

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

if [[ -n "$(git -C "$APP_DIR" status --porcelain --untracked-files=no)" ]]; then
  warn "Tracked local modifications exist; 'reset --hard origin/main' will discard them."
fi

# Try the normal fetch first. If the private repo needs credentials, retry
# with an ephemeral header (mirrors deploy.sh); the token is never printed
# or written to disk.
git_fetch() {
  if git -C "$APP_DIR" fetch "$@"; then
    return 0
  fi
  if [[ -n "${GITHUB_TOKEN:-}" ]]; then
    local b64
    b64="$(printf 'x-access-token:%s' "$GITHUB_TOKEN" | base64 -w0)"
    git -C "$APP_DIR" -c "http.https://github.com/.extraheader=AUTHORIZATION: basic ${b64}" fetch "$@"
  else
    return 1
  fi
}

if ! git_fetch origin main; then
  die "git fetch origin main failed. If the repository is private, authenticate it (credential helper) or export GITHUB_TOKEN (read-only) before running. deploy.sh used an ephemeral token that is not stored on the host."
fi

if [[ -n "$DEPLOY_SHA" ]]; then
  if ! git -C "$APP_DIR" cat-file -e "${DEPLOY_SHA}^{commit}" 2>/dev/null; then
    git_fetch origin "$DEPLOY_SHA" || die "Could not fetch commit $DEPLOY_SHA from origin."
    git -C "$APP_DIR" cat-file -e "${DEPLOY_SHA}^{commit}" 2>/dev/null \
      || die "Commit $DEPLOY_SHA is not available from origin (use a commit reachable from the remote)."
  fi
  git -C "$APP_DIR" checkout --detach "$DEPLOY_SHA" || die "git checkout --detach $DEPLOY_SHA failed"
  TARGET_DESC="$DEPLOY_SHA"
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
STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
DUMP_PATH="/tmp/twodots-pre-migration-${STAMP}.dump"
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
log "Dump: $DUMP_PATH ($DUMP_SIZE bytes)"
ok "Pre-migration dump created (a dump of a fresh/empty database is still a valid pg_dump archive)"

begin_step 6 "PG_RESTORE"
if ! compose run --rm -v "${DUMP_PATH}:/tmp/pre-migration.dump:ro" "$DB_SERVICE" pg_restore -l /tmp/pre-migration.dump >/dev/null; then
  abort "Dump failed pg_restore -l validation; migration not run. The dump is kept at $DUMP_PATH for debugging."
fi
ok "Dump archive validated (pg_restore -l)"

# ----------------------------- S3 upload ---------------------------------

begin_step 7 "S3_CP"
S3_KEY=""
if [[ "$NO_UPLOAD" -eq 1 ]]; then
  warn "--no-upload: skipping the S3 upload of the pre-migration dump. Local copy kept at $DUMP_PATH ($DUMP_SIZE bytes)."
  UPLOAD_ENABLED=0
elif [[ -z "$BACKUP_BUCKET" ]]; then
  warn "BACKUP_BUCKET is not set: skipping the S3 upload. The pre-migration dump is local-only at $DUMP_PATH ($DUMP_SIZE bytes). Set BACKUP_BUCKET for offsite backups."
  UPLOAD_ENABLED=0
else
  UPLOAD_ENABLED=1
  S3_KEY="postgres/pre-migration/${STAMP}.dump"
  log "Uploading s3://${BACKUP_BUCKET}/${S3_KEY}"
  if ! aws_cmd s3 cp "$DUMP_PATH" "s3://${BACKUP_BUCKET}/${S3_KEY}" --sse AES256; then
    abort "S3 upload failed; migration not run. Local dump kept at $DUMP_PATH."
  fi
  ok "Uploaded s3://${BACKUP_BUCKET}/${S3_KEY} (${DUMP_SIZE} bytes, SSE AES256)"
fi

begin_step 8 "HEAD_OBJECT"
if (( UPLOAD_ENABLED == 0 )); then
  ok "S3 verification skipped (upload disabled)"
else
  REMOTE_SIZE="$(aws_cmd s3api head-object --bucket "$BACKUP_BUCKET" --key "$S3_KEY" \
    --query ContentLength --output text 2>/dev/null || true)"
  if [[ -z "$REMOTE_SIZE" || "$REMOTE_SIZE" != "$DUMP_SIZE" ]]; then
    abort "S3 size verification failed (remote=${REMOTE_SIZE:-unknown}, local=$DUMP_SIZE); migration not run. Local dump kept at $DUMP_PATH."
  fi
  ok "Verified S3 object size matches the local dump (${REMOTE_SIZE} bytes)"
fi

# ------------------------------- Build -----------------------------------

begin_step 9 "BUILD"
log "Building backend images (api/worker/beat). No client/frontend service exists in $COMPOSE_FILE."
compose build || abort "docker compose build failed; migration not run."
ok "Build complete"

# ------------------------------ Migrate ----------------------------------

begin_step 10 "MIGRATE"
compose run --rm "$API_SERVICE" python manage.py migrate --noinput \
  || abort "Migrations failed; the stack was not restarted. Pre-migration dump: $DUMP_PATH"
ok "Migrations applied"

# --------------------------- Model cache ---------------------------------

begin_step 11 "CHOWN"
compose run --rm --user root "$API_SERVICE" chown -R appuser:appuser /app/.cache/huggingface \
  || abort "Model cache chown failed; stack not started. Pre-migration dump: $DUMP_PATH"
ok "Model cache ownership corrected (appuser:appuser)"

# ------------------------------- Start -----------------------------------

begin_step 12 "UP"
compose up -d --remove-orphans || abort "docker compose up failed; pre-migration dump: $DUMP_PATH"
ok "Stack started (api/worker/beat/postgres/redis/caddy per Compose)"

# ------------------------------ Health -----------------------------------

begin_step 13 "HEALTH"
HEALTHY=0
HEALTH_CID=""
HEALTH_STATUS="none"
for _ in $(seq 1 60); do
  HEALTH_CID="$(compose ps -q "$API_SERVICE" 2>/dev/null | head -n1 || true)"
  if [[ -n "$HEALTH_CID" ]]; then
    HEALTH_STATUS="$(docker inspect --format '{{if .State.Health}}{{.State.Health.Status}}{{else}}none{{end}}' "$HEALTH_CID" 2>/dev/null || true)"
  else
    HEALTH_STATUS="none"
  fi
  if [[ "$HEALTH_STATUS" == "healthy" ]]; then
    HEALTHY=1
    break
  fi
  sleep 5
done
if (( HEALTHY != 1 )); then
  compose ps || true
  compose logs --tail=150 || true
  abort "API did not become healthy within 300s (last status: ${HEALTH_STATUS:-none}, container: ${HEALTH_CID:-none})."
fi
ok "API container healthy (container: ${HEALTH_CID})"

# -------------------------------- Cron -----------------------------------

begin_step 14 "CRON_INSTALL"
if [[ ! "$BACKUP_CRON" =~ ^[0-9*/A-Za-z,-]+( [0-9*/A-Za-z,-]+){4,5}$ ]]; then
  die "Invalid BACKUP_CRON '${BACKUP_CRON}': expected 5-6 cron fields. Refusing to install /etc/cron.d/twodots-db-backup."
fi

ensure_dir "$BIN_DIR" 0755
ensure_dir "$CRON_DIR" 0755
ensure_dir "$LOG_DIR" 0750

BACKUP_SCRIPT_TMP="$TMP_DIR/twodots-db-backup"
cat > "$BACKUP_SCRIPT_TMP" <<'BACKUP'
#!/usr/bin/env bash
set -Eeuo pipefail
APP_DIR="__APP_DIR__"
COMPOSE_FILE="__COMPOSE_FILE__"
BACKUP_BUCKET="__BACKUP_BUCKET__"
REGION="__REGION__"
DB_SERVICE="__DB_SERVICE__"
STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
TMP="$(mktemp)"
trap 'rm -f "$TMP"' EXIT
cd "$APP_DIR"
docker compose --env-file .env -f "$COMPOSE_FILE" exec -T "$DB_SERVICE" sh -lc '
  : "${POSTGRES_USER:?POSTGRES_USER is not set}"
  : "${POSTGRES_DB:?POSTGRES_DB is not set}"
  exec pg_dump -Fc -U "$POSTGRES_USER" -d "$POSTGRES_DB"
' > "$TMP"
test -s "$TMP"
aws s3 cp "$TMP" "s3://${BACKUP_BUCKET}/postgres/${STAMP}.dump"   --region "$REGION" --sse AES256
BACKUP

sed -e "s|__APP_DIR__|$APP_DIR|g" \
    -e "s|__COMPOSE_FILE__|$COMPOSE_FILE|g" \
    -e "s|__BACKUP_BUCKET__|$BACKUP_BUCKET|g" \
    -e "s|__REGION__|$AWS_REGION|g" \
    -e "s|__DB_SERVICE__|$DB_SERVICE|g" \
    "$BACKUP_SCRIPT_TMP" > "${BACKUP_SCRIPT_TMP}.new"
mv "${BACKUP_SCRIPT_TMP}.new" "$BACKUP_SCRIPT_TMP"

if [[ -z "$BACKUP_BUCKET" ]]; then
  warn "BACKUP_BUCKET is not set: the daily cron job would fail on upload, so it is NOT installed."
  warn "Set BACKUP_BUCKET and rerun to enable the daily backup (prod.sh is idempotent)."
  ok "Cron install skipped (no BACKUP_BUCKET)"
else
  install_file 0700 "$BACKUP_SCRIPT_TMP" "$BIN_DIR/twodots-db-backup"
  ensure_file "$LOG_DIR/db-backup.log" 0600
  CRON_TMP="$TMP_DIR/twodots-db-backup.cron"
  printf '%s root %s/twodots-db-backup >> %s/db-backup.log 2>&1\n' \
    "$BACKUP_CRON" "$BIN_DIR" "$LOG_DIR" >"$CRON_TMP"
  install_file 0644 "$CRON_TMP" "$CRON_DIR/twodots-db-backup"
  "${SUDO[@]}" systemctl enable --now cron || die "Could not enable/start cron"
  grep -Fq "$BACKUP_CRON root $BIN_DIR/twodots-db-backup >> $LOG_DIR/db-backup.log" \
    "$CRON_DIR/twodots-db-backup" \
    || die "Cron file content verification failed: $CRON_DIR/twodots-db-backup"
  CRON_INSTALLED=1
  ok "Installed $BIN_DIR/twodots-db-backup (0700) and $CRON_DIR/twodots-db-backup (0644, schedule $BACKUP_CRON); cron enabled"
fi

# ---------------------------- Initial backup -----------------------------

begin_step 15 "INITIAL_BACKUP"
if [[ -z "$BACKUP_BUCKET" ]]; then
  warn "Skipping the initial backup: BACKUP_BUCKET is not set (no offsite backup configured)."
  ok "Initial backup skipped (no bucket)"
else
  "${SUDO[@]}" "$BIN_DIR/twodots-db-backup" \
    || abort "Initial backup failed; the daily cron job is installed but the first run failed. Check $LOG_DIR/db-backup.log."
  ok "Initial backup uploaded to s3://${BACKUP_BUCKET}/postgres/"
fi

# ------------------------------ Summary ----------------------------------

log "Deployment summary"
printf '  Previous HEAD: %s\n' "$PREV_HEAD"
printf '  New HEAD:      %s\n' "$NEW_HEAD"
printf '  Target:        %s\n' "$TARGET_DESC"
printf '  Pre-migration dump: %s (%s bytes)\n' "$DUMP_PATH" "$DUMP_SIZE"
if (( UPLOAD_ENABLED == 1 )); then
  printf '  Offsite copy:       s3://%s/%s\n' "$BACKUP_BUCKET" "$S3_KEY"
else
  printf '  Offsite copy:       none for this run (--no-upload or BACKUP_BUCKET unset)\n'
fi
if (( CRON_INSTALLED == 1 )); then
  printf '  Daily cron:       %s (schedule %s)\n' "$BIN_DIR/twodots-db-backup" "$BACKUP_CRON"
else
  printf '  Daily cron:       not installed (BACKUP_BUCKET unset)\n'
fi
print_rollback_hint
ok "Deployment complete: $NEW_HEAD is healthy."