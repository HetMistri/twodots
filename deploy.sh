#!/usr/bin/env bash
#
# ---- Deployment-path contract (read before changing order or backups) ----
#
# There are three deploy paths sharing this safety-critical order:
#
#   fetch/checkout -> build -> start DB -> pg_isready -> pg_dump -Fc
#   -> pg_restore -l validation -> S3 upload + size verify -> migrate
#   -> model-cache chown -> up -d -> health -> cron install
#   -> initial backup
#
# Build placement note: deploy.sh and ci.yml build before the pre-migration
# dump (as listed above); prod.sh builds at step 9, after its verified dump
# (steps 3-8). The dump-before-migrate invariant is identical in all three.
#
#   deploy.sh  PROVISIONING + BRANCH-TIP deploy. Provisions/repairs the EC2
#              host and its IAM/S3/EIP, writes .env from SSM parameters,
#              installs CLIs, and deploys the current GIT_BRANCH tip. It is
#              NOT SHA-pinned.
#   ci.yml     SHA-PINNED deploy of an existing checkout (github.sha, detached
#              HEAD). It does not provision infrastructure, does not install
#              CLIs, and never writes .env; it requires the production .env
#              to already exist and self-heals S3_BUCKET_NAME from
#              MINIO_BUCKET when absent.
#   prod.sh    SERVER-SIDE deploy on the host. Supports BOTH the branch tip
#              and an explicit --sha (SHA-pinned). Owns flock and SHA-256
#              protections.
#
# Differences that matter:
#   - deploy.sh runs the remote script as root via SSM and installs the daily
#     /etc/cron.d/twodots-db-backup entry plus an initial backup, mirroring
#     prod.sh steps 14-15 (CRON_INSTALL / INITIAL_BACKUP). Keep this block in
#     sync with prod.sh when either changes.
#   - ci.yml runs as the SSM user, requires an existing /opt/twodots/.env, and
#     must keep the same canonical order; it does not install CLIs.
#   - flock and SHA-256 protections are owned by prod.sh and are deliberately
#     NOT duplicated here. Re-sync deploy.sh when those land (do not add
#     divergent flock/checksum logic to this file).
#
# Twodots production provision + deploy
# Architecture: Vercel frontend; EC2 + Docker Compose backend; private S3;
# deployment and remote execution through SSM (no inbound SSH).
#
# Requirements on the operator machine:
#   bash 4+, aws CLI v2, jq, git, curl
#   AWS credentials with EC2, IAM, S3, SSM and EIP permissions
#
# Required repository assumptions:
#   - The repository contains a production Docker Compose file.
#   - The Compose project includes the Django/API service.
#   - The Compose file can be started with: docker compose -f FILE up -d --build
#   - The app listens on the port configured in APP_HEALTH_PATH / Caddy config.
#
# Existing instance i-0ed17904d0eea7d53 can be reused by setting INSTANCE_ID.
# This script never opens port 22 and never deletes existing AWS resources.
#
set -Eeuo pipefail
IFS=$'\n\t'
umask 077

# ---------------------------- Configuration ----------------------------

AWS_REGION="${AWS_REGION:-ap-south-1}"
PROJECT="${PROJECT:-twodots}"
ENVIRONMENT="${ENVIRONMENT:-prod}"
INSTANCE_ID="${INSTANCE_ID:-i-0ed17904d0eea7d53}"

# Existing resources from the first provisioning run.
IAM_ROLE_NAME="${IAM_ROLE_NAME:-twodots}"
INSTANCE_PROFILE_NAME="${INSTANCE_PROFILE_NAME:-twodots}"
SECURITY_GROUP_ID="${SECURITY_GROUP_ID:-sg-0d4f6666ef3e8e1e4}"
EIP_ALLOCATION_ID="${EIP_ALLOCATION_ID:-eipalloc-09ac20540782d1c24}"

# S3 bucket names must be globally unique. Keep these values if the buckets
# already exist and belong to your AWS account; otherwise choose unique names.
MEDIA_BUCKET="${MEDIA_BUCKET:-twodots-prod-media-115775806821}"
BACKUP_BUCKET="${BACKUP_BUCKET:-twodots-prod-backups-115775806821}"
# Exact browser origin allowed to call S3 directly for presigned uploads.
# No trailing slash. Add other approved origins as separate JSON entries.
APP_ORIGIN="${APP_ORIGIN:-https://twodots.careers}"

INSTANCE_TYPE="${INSTANCE_TYPE:-t3.medium}"
ROOT_VOLUME_GB="${ROOT_VOLUME_GB:-40}"
ROOT_VOLUME_TYPE="${ROOT_VOLUME_TYPE:-gp3}"

REPOSITORY_URL="${REPOSITORY_URL:-git@github.com:HetMistri/twodots.git}"
GIT_BRANCH="${GIT_BRANCH:-main}"
COMPOSE_FILE="${COMPOSE_FILE:-docker-compose.prod.yml}"
REMOTE_APP_DIR="${REMOTE_APP_DIR:-/opt/twodots}"
APP_HEALTH_PATH="${APP_HEALTH_PATH:-/healthz}"
APP_INTERNAL_PORT="${APP_INTERNAL_PORT:-8000}"
DB_SERVICE="${DB_SERVICE:-postgres}"
API_SERVICE="${API_SERVICE:-api}"
BACKUP_CRON="${BACKUP_CRON:-17 2 * * *}"

# SecureString parameter names. Values are requested interactively if absent.
GITHUB_TOKEN_PARAMETER="${GITHUB_TOKEN_PARAMETER:-/${PROJECT}/${ENVIRONMENT}/github-token}"
APP_ENV_PARAMETER="${APP_ENV_PARAMETER:-/${PROJECT}/${ENVIRONMENT}/app-env}"

# Existing instance may currently be t3.small. Upgrade to t3.medium only when
# the instance is stopped; this script will not stop a running production host.
UPGRADE_INSTANCE_TYPE="${UPGRADE_INSTANCE_TYPE:-false}"

# ------------------------------- Helpers -------------------------------

# Colors
if [[ -t 1 ]]; then
  C_RESET=$'\033[0m'; C_BOLD=$'\033[1m'; C_RED=$'\033[0;31m'; C_GREEN=$'\033[0;32m'
  C_YELLOW=$'\033[0;33m'; C_BLUE=$'\033[0;34m'; C_CYAN=$'\033[0;36m'; C_MAGENTA=$'\033[0;35m'
else
  C_RESET=''; C_BOLD=''; C_RED=''; C_GREEN=''; C_YELLOW=''; C_BLUE=''; C_CYAN=''; C_MAGENTA=''
fi

log()  { printf '\n%s[%s]%s %s%s%s\n' "$C_BLUE" "$(date -Is)" "$C_RESET" "$C_BOLD" "$*" "$C_RESET"; }
warn() { printf '\n%s[WARN]%s %s\n' "$C_YELLOW" "$C_RESET" "$*" >&2; }
die()  { printf '\n%s[ERROR]%s %s\n' "$C_RED" "$C_RESET" "$*" >&2; exit 1; }
ok()   { printf '%s[ OK ]%s %s\n' "$C_GREEN" "$C_RESET" "$*"; }

cleanup() {
  local rc=$?
  if [[ -n "${TMP_DIR:-}" && -d "${TMP_DIR:-}" ]]; then
    rm -rf "$TMP_DIR"
  fi
  exit "$rc"
}
trap cleanup EXIT

need() {
  command -v "$1" >/dev/null 2>&1 || die "Required command not found: $1"
}

awsq() {
  aws --region "$AWS_REGION" "$@"
}

prompt_secret() {
  local label="$1" value
  printf '%s: ' "$label" >&2
  IFS= read -r -s value || die "Input closed while reading $label"
  printf '\n' >&2
  [[ -n "$value" ]] || die "$label cannot be empty"
  printf '%s' "$value"
}

put_secure_parameter() {
  local name="$1" value="$2"
  awsq ssm put-parameter \
    --name "$name" \
    --type SecureString \
    --value "$value" \
    --overwrite >/dev/null
}

account_id() {
  awsq sts get-caller-identity --query Account --output text
}

instance_state() {
  awsq ec2 describe-instances \
    --instance-ids "$INSTANCE_ID" \
    --query 'Reservations[0].Instances[0].State.Name' \
    --output text 2>/dev/null || true
}

wait_ssm_online() {
  local attempt status
  log "Waiting for SSM agent to report Online..."
  for attempt in $(seq 1 60); do
    status="$(awsq ssm describe-instance-information \
      --filters "Key=InstanceIds,Values=${INSTANCE_ID}" \
      --query 'InstanceInformationList[0].PingStatus' \
      --output text 2>/dev/null || true)"
    if [[ "$status" == "Online" ]]; then
      log "SSM is Online."
      return 0
    fi
    sleep 10
  done
  die "SSM did not become Online. Check the instance profile, SSM agent, and outbound HTTPS access."
}

run_ssm_script() {
  local commands_file="$1"
  local command_id status output attempt
  local commands_json

  commands_json="$(jq -Rs '[.]' < "$commands_file")"
  command_id="$(awsq ssm send-command \
    --instance-ids "$INSTANCE_ID" \
    --document-name AWS-RunShellScript \
    --comment "Twodots production deployment" \
    --parameters "{\"commands\":${commands_json}}" \
    --timeout-seconds 3600 \
    --query 'Command.CommandId' \
    --output text)"

  log "SSM command submitted: $command_id"
  for attempt in $(seq 1 180); do
    status="$(awsq ssm get-command-invocation \
      --command-id "$command_id" \
      --instance-id "$INSTANCE_ID" \
      --query Status --output text 2>/dev/null || true)"
    case "$status" in
      Success)
        output="$(awsq ssm get-command-invocation \
          --command-id "$command_id" --instance-id "$INSTANCE_ID" \
          --query StandardOutputContent --output text)"
        [[ -z "$output" || "$output" == "None" ]] || printf '%s\n' "$output"
        return 0
        ;;
      Failed|TimedOut|Cancelled|Cancelling)
        awsq ssm get-command-invocation \
          --command-id "$command_id" --instance-id "$INSTANCE_ID" \
          --query '{Status:Status,Stdout:StandardOutputContent,Stderr:StandardErrorContent}' \
          --output json >&2 || true
        die "Remote SSM command failed with status: $status"
        ;;
      *)
        sleep 5
        ;;
    esac
  done
  die "Timed out waiting for SSM command $command_id"
}

# ---------------------------- Preflight ---------------------------------

for bin in aws jq git curl; do need "$bin"; done

[[ "$PROJECT" =~ ^[a-z0-9][a-z0-9-]{1,30}[a-z0-9]$ ]] || die "Invalid PROJECT name"
[[ "$ENVIRONMENT" =~ ^[a-z0-9][a-z0-9-]{0,15}[a-z0-9]$ ]] || die "Invalid ENVIRONMENT name"
[[ "$ROOT_VOLUME_GB" =~ ^[0-9]+$ ]] || die "ROOT_VOLUME_GB must be numeric"
(( ROOT_VOLUME_GB >= 20 && ROOT_VOLUME_GB <= 16384 )) || die "ROOT_VOLUME_GB must be between 20 and 16384"
[[ "$APP_INTERNAL_PORT" =~ ^[0-9]+$ ]] || die "APP_INTERNAL_PORT must be numeric"
(( APP_INTERNAL_PORT >= 1 && APP_INTERNAL_PORT <= 65535 )) || die "APP_INTERNAL_PORT must be between 1 and 65535"
[[ "$COMPOSE_FILE" != /* && "$COMPOSE_FILE" != *".."* ]] || die "COMPOSE_FILE must be a safe repository-relative path"

ACCOUNT_ID="$(account_id)"
log "AWS account: $ACCOUNT_ID; region: $AWS_REGION"

# Confirm the target instance exists and belongs to the expected account.
STATE="$(instance_state)"
[[ "$STATE" == "running" || "$STATE" == "stopped" ]] || die "Target instance $INSTANCE_ID not found or in unsupported state: $STATE"

INSTANCE_INFO="$(awsq ec2 describe-instances --instance-ids "$INSTANCE_ID" \
  --query 'Reservations[0].Instances[0].[IamInstanceProfile.Arn,SecurityGroups[0].GroupId,InstanceType,SubnetId]' \
  --output json)"
PROFILE_ARN="$(jq -r '.[0] // ""' <<<"$INSTANCE_INFO")"
CURRENT_SG="$(jq -r '.[1] // ""' <<<"$INSTANCE_INFO")"
CURRENT_TYPE="$(jq -r '.[2] // ""' <<<"$INSTANCE_INFO")"

[[ -n "$PROFILE_ARN" && "$PROFILE_ARN" != "null" ]] || die "Instance has no IAM instance profile."
[[ "$PROFILE_ARN" == *":instance-profile/${INSTANCE_PROFILE_NAME}" ]] || die "Instance profile mismatch: $PROFILE_ARN"
[[ "$CURRENT_SG" == "$SECURITY_GROUP_ID" ]] || warn "Instance's first security group is $CURRENT_SG (configured SG: $SECURITY_GROUP_ID). Verify intended rules."

log "Target instance: $INSTANCE_ID ($STATE, $CURRENT_TYPE)"
log "No SSH ingress will be added."

# -------------------------- IAM permissions -----------------------------

log "Ensuring EC2 role can read deployment parameters and use S3."
TMP_DIR="$(mktemp -d)"
cat > "$TMP_DIR/instance-policy.json" <<EOF
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Sid": "TwodotsPrivateMediaAndBackupBuckets",
      "Effect": "Allow",
      "Action": [
        "s3:ListBucket",
        "s3:GetBucketLocation"
      ],
      "Resource": [
        "arn:aws:s3:::${MEDIA_BUCKET}",
        "arn:aws:s3:::${BACKUP_BUCKET}"
      ]
    },
    {
      "Sid": "TwodotsMediaBucketCors",
      "Effect": "Allow",
      "Action": [
        "s3:PutBucketCORS",
        "s3:GetBucketCORS"
      ],
      "Resource": [
        "arn:aws:s3:::${MEDIA_BUCKET}"
      ]
    },
    {
      "Sid": "TwodotsObjectAccess",
      "Effect": "Allow",
      "Action": [
        "s3:GetObject",
        "s3:PutObject",
        "s3:AbortMultipartUpload",
        "s3:ListMultipartUploadParts"
      ],
      "Resource": [
        "arn:aws:s3:::${MEDIA_BUCKET}/*",
        "arn:aws:s3:::${BACKUP_BUCKET}/*"
      ]
    },
    {
      "Sid": "ReadTwodotsDeploymentSecrets",
      "Effect": "Allow",
      "Action": ["ssm:GetParameter"],
      "Resource": [
        "arn:aws:ssm:${AWS_REGION}:${ACCOUNT_ID}:parameter${GITHUB_TOKEN_PARAMETER}",
        "arn:aws:ssm:${AWS_REGION}:${ACCOUNT_ID}:parameter${APP_ENV_PARAMETER}"
      ]
    },
    {
      "Sid": "DecryptSSMParameters",
      "Effect": "Allow",
      "Action": ["kms:Decrypt"],
      "Resource": "*",
      "Condition": {
        "StringEquals": {
          "kms:ViaService": "ssm.${AWS_REGION}.amazonaws.com"
        }
      }
    }
  ]
}
EOF

awsq iam put-role-policy \
  --role-name "$IAM_ROLE_NAME" \
  --policy-name "${PROJECT}-${ENVIRONMENT}-runtime-policy" \
  --policy-document "file://$TMP_DIR/instance-policy.json"

# Verify profile role attachment, rather than ignoring the add-role error.
PROFILE_ROLES="$(awsq iam get-instance-profile --instance-profile-name "$INSTANCE_PROFILE_NAME" \
  --query 'InstanceProfile.Roles[].RoleName' --output text)"
if ! grep -qw "$IAM_ROLE_NAME" <<<"$PROFILE_ROLES"; then
  awsq iam add-role-to-instance-profile \
    --instance-profile-name "$INSTANCE_PROFILE_NAME" \
    --role-name "$IAM_ROLE_NAME"
  sleep 10
  PROFILE_ROLES="$(awsq iam get-instance-profile --instance-profile-name "$INSTANCE_PROFILE_NAME" \
    --query 'InstanceProfile.Roles[].RoleName' --output text)"
fi
grep -qw "$IAM_ROLE_NAME" <<<"$PROFILE_ROLES" || die "IAM role is not attached to instance profile."

# ---------------------------- S3 buckets -------------------------------

ensure_bucket() {
  local bucket="$1"
  if awsq s3api head-bucket --bucket "$bucket" >/dev/null 2>&1; then
    log "S3 bucket exists and is accessible: $bucket"
  else
    # HeadBucket can fail for both missing and inaccessible buckets. Check global
    # name ownership before attempting creation; never adopt another account's bucket.
    if awsq s3api create-bucket --bucket "$bucket" \
      --create-bucket-configuration "LocationConstraint=${AWS_REGION}" >/dev/null 2>&1; then
      log "Created bucket: $bucket"
    else
      die "Cannot access/create bucket $bucket. It may belong to another AWS account or the name may be unavailable."
    fi
  fi

  awsq s3api put-public-access-block --bucket "$bucket" \
    --public-access-block-configuration \
    'BlockPublicAcls=true,IgnorePublicAcls=true,BlockPublicPolicy=true,RestrictPublicBuckets=true'
  awsq s3api put-bucket-ownership-controls --bucket "$bucket" \
    --ownership-controls 'Rules=[{ObjectOwnership=BucketOwnerEnforced}]'
  awsq s3api put-bucket-encryption --bucket "$bucket" \
    --server-side-encryption-configuration \
    '{"Rules":[{"ApplyServerSideEncryptionByDefault":{"SSEAlgorithm":"AES256"},"BucketKeyEnabled":false}]}'
  awsq s3api put-bucket-versioning --bucket "$bucket" \
    --versioning-configuration Status=Enabled
}

ensure_bucket "$MEDIA_BUCKET"

# The browser uploads CVs directly to S3 with a presigned POST. S3 processes
# the upload even without CORS, but the browser cannot read the response, so
# the UI fails with "CORS Missing Allow Origin" even though the object was
# written. Apply the policy on every deploy so this cannot regress. Origins
# must be exact and have no trailing slash.
MEDIA_CORS_JSON="$TMP_DIR/media-cors.json"
cat > "$MEDIA_CORS_JSON" <<EOF
{
  "CORSRules": [
    {
      "AllowedOrigins": ["${APP_ORIGIN}"],
      "AllowedMethods": ["POST", "GET", "HEAD"],
      "AllowedHeaders": ["content-type"],
      "ExposeHeaders": ["ETag"],
      "MaxAgeSeconds": 3000
    }
  ]
}
EOF
awsq s3api put-bucket-cors --bucket "$MEDIA_BUCKET" \
  --cors-configuration "file://$MEDIA_CORS_JSON"
log "S3 CORS policy applied to ${MEDIA_BUCKET} for ${APP_ORIGIN}"

ensure_bucket "$BACKUP_BUCKET"

# Lifecycle: abort incomplete uploads and expire old noncurrent versions.
# Does not expire current CV/media objects or current backups.
cat > "$TMP_DIR/lifecycle.json" <<'EOF'
{
  "Rules": [
    {
      "ID": "AbortIncompleteMultipartUploads",
      "Status": "Enabled",
      "Filter": {"Prefix": ""},
      "AbortIncompleteMultipartUpload": {"DaysAfterInitiation": 7}
    },
    {
      "ID": "ExpireNoncurrentVersionsAfter180Days",
      "Status": "Enabled",
      "Filter": {"Prefix": ""},
      "NoncurrentVersionExpiration": {"NoncurrentDays": 180}
    }
  ]
}
EOF
awsq s3api put-bucket-lifecycle-configuration --bucket "$MEDIA_BUCKET" \
  --lifecycle-configuration "file://$TMP_DIR/lifecycle.json"
cat > "$TMP_DIR/backup-lifecycle.json" <<'EOF'
{
  "Rules": [
    {
      "ID": "ExpireCurrentDatabaseBackupsAfter35Days",
      "Status": "Enabled",
      "Filter": {"Prefix": "postgres/"},
      "Expiration": {"Days": 35},
      "NoncurrentVersionExpiration": {"NoncurrentDays": 180},
      "AbortIncompleteMultipartUpload": {"DaysAfterInitiation": 7}
    }
  ]
}
EOF
awsq s3api put-bucket-lifecycle-configuration --bucket "$BACKUP_BUCKET" \
  --lifecycle-configuration "file://$TMP_DIR/backup-lifecycle.json"

# -------------------------- Network checks ------------------------------

log "Checking security group ingress."
INGRESS="$(awsq ec2 describe-security-groups --group-ids "$SECURITY_GROUP_ID" \
  --query 'SecurityGroups[0].IpPermissions' --output json)"
if jq -e '[.[] | select(.FromPort == 22 or .ToPort == 22)] | length > 0' <<<"$INGRESS" >/dev/null; then
  warn "Security group has an SSH rule. This script does not add one; remove it manually if SSH is not required."
fi
jq -e '[.[] | select(.IpProtocol == "-1" or (.FromPort <= 443 and .ToPort >= 443))] | length > 0' \
  <<<"$INGRESS" >/dev/null || die "Security group does not allow HTTPS ingress (443)."
jq -e '[.[] | select(.IpProtocol == "-1" or (.FromPort <= 80 and .ToPort >= 80))] | length > 0' \
  <<<"$INGRESS" >/dev/null || warn "Security group does not allow HTTP ingress (80)."

# ------------------------- Instance readiness ---------------------------

if [[ "$STATE" == "stopped" ]]; then
  log "Starting existing EC2 instance."
  awsq ec2 start-instances --instance-ids "$INSTANCE_ID" >/dev/null
  awsq ec2 wait instance-running --instance-ids "$INSTANCE_ID"
fi

if [[ "$UPGRADE_INSTANCE_TYPE" == "true" && "$CURRENT_TYPE" != "$INSTANCE_TYPE" ]]; then
  STATE="$(instance_state)"
  if [[ "$STATE" == "running" ]]; then
    die "Instance type change requested, but instance is running. Stop it manually during a maintenance window, then rerun."
  fi
  awsq ec2 modify-instance-attribute --instance-id "$INSTANCE_ID" \
    --instance-type "{\"Value\":\"${INSTANCE_TYPE}\"}"
fi

awsq ec2 wait instance-status-ok --instance-ids "$INSTANCE_ID"
wait_ssm_online

# Associate the specified EIP only if it is not already attached to this instance.
EIP_STATE="$(awsq ec2 describe-addresses --allocation-ids "$EIP_ALLOCATION_ID" \
  --query 'Addresses[0].[AssociationId,InstanceId,PublicIp]' --output json)"
EIP_ASSOC="$(jq -r '.[0] // ""' <<<"$EIP_STATE")"
EIP_INSTANCE="$(jq -r '.[1] // ""' <<<"$EIP_STATE")"
PUBLIC_IP="$(jq -r '.[2] // ""' <<<"$EIP_STATE")"
if [[ "$EIP_INSTANCE" == "$INSTANCE_ID" ]]; then
  log "Elastic IP $PUBLIC_IP is already associated with target instance."
elif [[ -z "$EIP_INSTANCE" || "$EIP_INSTANCE" == "None" ]]; then
  awsq ec2 associate-address --allocation-id "$EIP_ALLOCATION_ID" \
    --instance-id "$INSTANCE_ID" >/dev/null
  PUBLIC_IP="$(awsq ec2 describe-addresses --allocation-ids "$EIP_ALLOCATION_ID" \
    --query 'Addresses[0].PublicIp' --output text)"
  log "Associated Elastic IP: $PUBLIC_IP"
else
  die "Elastic IP $PUBLIC_IP is attached to another instance ($EIP_INSTANCE). Refusing to detach it."
fi

# -------------------------- Secret parameters ---------------------------

log "Preparing deployment secrets."
if [[ -t 0 ]]; then
  printf 'GitHub fine-grained token (repo read-only; hidden input): ' >&2
  GITHUB_TOKEN="$(prompt_secret "GitHub token")"
  put_secure_parameter "$GITHUB_TOKEN_PARAMETER" "$GITHUB_TOKEN"
  unset GITHUB_TOKEN

  if [[ -f .env.production ]]; then
    APP_ENV_CONTENT="$(cat .env.production)"
  else
    warn "No .env.production found in current directory."
    printf 'Paste complete production environment file; finish with a line containing only EOF:\n' >&2
    APP_ENV_CONTENT=""
    while IFS= read -r line; do
      [[ "$line" == "EOF" ]] && break
      APP_ENV_CONTENT+="${line}"$'\n'
    done
    [[ -n "$APP_ENV_CONTENT" ]] || die "Production environment cannot be empty."
  fi
  put_secure_parameter "$APP_ENV_PARAMETER" "$APP_ENV_CONTENT"
  unset APP_ENV_CONTENT
else
  # Non-interactive execution requires the parameters to have been created first.
  awsq ssm get-parameter --name "$GITHUB_TOKEN_PARAMETER" --with-decryption >/dev/null
  awsq ssm get-parameter --name "$APP_ENV_PARAMETER" --with-decryption >/dev/null
fi

# ---------------------------- Remote deploy ------------------------------

cat > "$TMP_DIR/remote-deploy.sh" <<'REMOTE'
#!/usr/bin/env bash
set -eu
umask 077

REGION="$1"
REPO="$2"
BRANCH="$3"
APP_DIR="$4"
COMPOSE_FILE="$5"
GITHUB_TOKEN_PARAMETER="$6"
APP_ENV_PARAMETER="$7"
MEDIA_BUCKET="$8"
BACKUP_BUCKET="$9"
APP_HEALTH_PATH="${10}"
APP_INTERNAL_PORT="${11}"
DB_SERVICE="${12}"
API_SERVICE="${13}"
# 14th argument: cron schedule for the daily PostgreSQL backup. It arrives as a
# positional argument (the outer heredoc is quoted, so it is never expanded
# here) and is assigned explicitly so the remote never reads an unbound
# variable under `set -u`. An absent/empty value falls back to the documented
# default; a non-empty value that is not a conservative cron expression is
# rejected before /etc/cron.d is written.
BACKUP_CRON="${14:-}"
if [[ -z "$BACKUP_CRON" ]]; then
  BACKUP_CRON="17 2 * * *"
fi
if [[ ! "$BACKUP_CRON" =~ ^[0-9*/A-Za-z,-]+( [0-9*/A-Za-z,-]+){4,5}$ ]]; then
  echo "Invalid BACKUP_CRON schedule '${BACKUP_CRON}': expected 5-6 cron fields using 0-9, *, /, -, A-Z and commas (e.g. '17 2 * * *'). Refusing to write /etc/cron.d/twodots-db-backup." >&2
  exit 1
fi

export DEBIAN_FRONTEND=noninteractive

apt-get update -y
apt-get install -y ca-certificates curl gnupg git jq unzip

# Install Docker Engine + Compose plugin from Docker's official apt repository.
if ! command -v docker >/dev/null 2>&1; then
  install -m 0755 -d /etc/apt/keyrings
  curl -fsSL https://download.docker.com/linux/ubuntu/gpg \
    -o /etc/apt/keyrings/docker.asc
  chmod a+r /etc/apt/keyrings/docker.asc
  . /etc/os-release
  echo "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.asc] https://download.docker.com/linux/ubuntu ${VERSION_CODENAME} stable" \
    > /etc/apt/sources.list.d/docker.list
  apt-get update -y
  apt-get install -y docker-ce docker-ce-cli containerd.io \
    docker-buildx-plugin docker-compose-plugin
fi
# Install AWS CLI v2 (not packaged for Ubuntu 24.04 via apt).
if ! command -v aws >/dev/null 2>&1; then
  curl -fsSL "https://awscli.amazonaws.com/awscli-exe-linux-x86_64.zip" -o /tmp/awscliv2.zip
  rm -rf /tmp/aws /tmp/aws-cli
  unzip -q /tmp/awscliv2.zip -d /tmp
  /tmp/aws/install
  rm -rf /tmp/aws /tmp/awscliv2.zip
fi
aws --version

systemctl enable --now docker

# SSM agent is normally preinstalled on Ubuntu AWS images. Ensure it is active.
if systemctl list-unit-files | grep -q '^amazon-ssm-agent'; then
  systemctl enable --now amazon-ssm-agent
elif snap list amazon-ssm-agent >/dev/null 2>&1; then
  snap start amazon-ssm-agent
else
  snap install amazon-ssm-agent
  snap start amazon-ssm-agent
fi

id ubuntu >/dev/null 2>&1 && usermod -aG docker ubuntu || true
install -d -o ubuntu -g ubuntu -m 0750 "$APP_DIR"
install -d -o ubuntu -g ubuntu -m 0750 "$APP_DIR/logs"

# Read secrets from SSM using the EC2 instance role. Never put secrets in
# user-data, command-line arguments, Git URLs, or shell history.
GITHUB_TOKEN="$(aws ssm get-parameter --region "$REGION" \
  --name "$GITHUB_TOKEN_PARAMETER" --with-decryption \
  --query Parameter.Value --output text)"
[[ -n "$GITHUB_TOKEN" && "$GITHUB_TOKEN" != "None" ]] || {
  echo "GitHub token parameter is empty" >&2; exit 1;
}

APP_ENV="$(aws ssm get-parameter --region "$REGION" \
  --name "$APP_ENV_PARAMETER" --with-decryption \
  --query Parameter.Value --output text)"
[[ -n "$APP_ENV" && "$APP_ENV" != "None" ]] || {
  echo "Application environment parameter is empty" >&2; exit 1;
}

# Write env file without evaluating its contents.
printf '%s\n' "$APP_ENV" > "$APP_DIR/.env"
chown ubuntu:ubuntu "$APP_DIR/.env"
chmod 0600 "$APP_DIR/.env"
unset APP_ENV

# Validate that production environment has the critical values expected by the
# application. Adjust names here if the approved settings use different names.
grep -Eq '^DJANGO_SECRET_KEY=.+$' "$APP_DIR/.env" || {
  echo "DJANGO_SECRET_KEY missing from production environment" >&2; exit 1;
}
grep -Eq '^DEBUG=(False|false|0)$' "$APP_DIR/.env" || {
  echo "DEBUG must be False in production environment" >&2; exit 1;
}

# Refuse to deploy when critical production values are still placeholders.
# Only variable names are reported; values are never printed.
assert_no_placeholders() {
  local env_file="$1"
  [[ -f "$env_file" ]] || {
    echo "Environment file missing: $env_file" >&2
    exit 1
  }
  if grep -Eq '^(RAZORPAY_KEY_ID|RAZORPAY_KEY_SECRET|RAZORPAY_WEBHOOK_SECRET)=.*REPLACE' "$env_file" ||
     grep -Eq '^EMAIL_URL=.*(example\.com|REPLACE)' "$env_file"; then
    echo "Refusing to deploy: critical production settings contain placeholders." >&2
    echo "Set real RAZORPAY_KEY_ID/KEY_SECRET/WEBHOOK_SECRET and EMAIL_URL in the $APP_ENV_PARAMETER parameter, then rerun." >&2
    exit 1
  fi
}
assert_no_placeholders "$APP_DIR/.env"

# Clone/update private repository without storing token in the remote URL.
export GIT_TERMINAL_PROMPT=0
# Avoid "dubious ownership" errors when running git as root on an
# ubuntu-owned repository directory.
git config --global --add safe.directory "$APP_DIR" 2>/dev/null || true
# Convert the common SSH-style GitHub URL to HTTPS because authentication below
# uses an ephemeral HTTP Authorization header.
if [[ "$REPO" == git@github.com:* ]]; then
  REPO="https://github.com/${REPO#git@github.com:}"
fi
GIT_AUTH="$(printf 'x-access-token:%s' "$GITHUB_TOKEN" | base64 -w0)"
unset GITHUB_TOKEN
if [[ -d "$APP_DIR/.git" ]]; then
  git -C "$APP_DIR" remote set-url origin "$REPO"
  git -C "$APP_DIR" \
    -c "http.https://github.com/.extraheader=AUTHORIZATION: basic ${GIT_AUTH}" \
    fetch --prune origin "$BRANCH"
  git -C "$APP_DIR" checkout "$BRANCH"
  git -C "$APP_DIR" reset --hard "origin/$BRANCH"
else
  # The target directory may exist from a previous partial run. Remove it and
  # clone into a fresh directory so git clone does not fail on a non-empty path.
  rm -rf "$APP_DIR"
  install -d -o ubuntu -g ubuntu -m 0750 "$APP_DIR"
  git \
    -c "http.https://github.com/.extraheader=AUTHORIZATION: basic ${GIT_AUTH}" \
    clone --branch "$BRANCH" --single-branch "$REPO" "$APP_DIR"
fi
unset GIT_AUTH
chown -R ubuntu:ubuntu "$APP_DIR"

[[ -f "$APP_DIR/$COMPOSE_FILE" ]] || {
  echo "Compose file not found: $APP_DIR/$COMPOSE_FILE" >&2
  echo "Set COMPOSE_FILE to the actual production Compose file in the repository." >&2
  exit 1
}

# Supply storage bucket names as environment variables for Compose interpolation.
# The Compose file requires S3_BUCKET_NAME (AWS_STORAGE_BUCKET_NAME); Django
# settings read MINIO_BUCKET. Both map to the same MEDIA_BUCKET so storage
# configuration stays consistent.
cat >> "$APP_DIR/.env" <<ENVVARS
AWS_REGION=$REGION
S3_BUCKET_NAME=$MEDIA_BUCKET
MINIO_BUCKET=$MEDIA_BUCKET
ENVVARS
chown ubuntu:ubuntu "$APP_DIR/.env"
chmod 0600 "$APP_DIR/.env"

cd "$APP_DIR"
docker compose --env-file .env -f "$COMPOSE_FILE" config --quiet
docker compose --env-file .env -f "$COMPOSE_FILE" pull || true
docker compose --env-file .env -f "$COMPOSE_FILE" build

# Pre-migration backup: ensure PostgreSQL is ready, dump it with pg_dump -Fc,
# verify the archive, upload it to S3, and only then run migrations. Any
# failure exits non-zero and skips migrate. The existing post-up daily backup
# is not a substitute for this pre-migration safeguard.
PRE_MIGRATION_DUMP=""
cleanup_pre_migration_dump() {
  if [[ -n "${PRE_MIGRATION_DUMP:-}" && -f "$PRE_MIGRATION_DUMP" ]]; then
    rm -f "$PRE_MIGRATION_DUMP"
  fi
}
trap cleanup_pre_migration_dump EXIT

pre_migration_backup() {
  local stamp key local_size remote_size ready

  stamp="$(date -u +%Y%m%dT%H%M%SZ)"
  PRE_MIGRATION_DUMP="/tmp/twodots-pre-migration-${stamp}.dump"
  rm -f "$PRE_MIGRATION_DUMP"

  echo "Pre-migration backup: ensuring ${DB_SERVICE} is running and accepting connections."
  if ! docker compose --env-file .env -f "$COMPOSE_FILE" up -d "$DB_SERVICE"; then
    echo "Pre-migration backup aborted: could not start ${DB_SERVICE}." >&2
    return 1
  fi

  ready=0
  for _ in $(seq 1 60); do
    if docker compose --env-file .env -f "$COMPOSE_FILE" exec -T "$DB_SERVICE" \
        sh -lc 'pg_isready -U "${POSTGRES_USER:?}" -d "${POSTGRES_DB:?}"' >/dev/null 2>&1; then
      ready=1
      break
    fi
    sleep 2
  done
  if [[ "$ready" -ne 1 ]]; then
    echo "Pre-migration backup aborted: ${DB_SERVICE} did not become ready." >&2
    return 1
  fi

  echo "Pre-migration backup: dumping database to ${PRE_MIGRATION_DUMP}."
  if ! docker compose --env-file .env -f "$COMPOSE_FILE" exec -T "$DB_SERVICE" \
      sh -lc 'exec pg_dump -Fc -U "${POSTGRES_USER:?}" -d "${POSTGRES_DB:?}"' \
      > "$PRE_MIGRATION_DUMP"; then
    echo "Pre-migration backup aborted: pg_dump failed." >&2
    return 1
  fi
  if [[ ! -s "$PRE_MIGRATION_DUMP" ]]; then
    echo "Pre-migration backup aborted: dump is empty." >&2
    return 1
  fi

  echo "Pre-migration backup: verifying archive with pg_restore -l."
  if ! docker compose --env-file .env -f "$COMPOSE_FILE" run --rm \
      -v "${PRE_MIGRATION_DUMP}:/tmp/pre-migration.dump:ro" \
      "$DB_SERVICE" pg_restore -l /tmp/pre-migration.dump >/dev/null; then
    echo "Pre-migration backup aborted: dump failed pg_restore -l validation." >&2
    return 1
  fi

  key="postgres/pre-migration/${stamp}.dump"
  echo "Pre-migration backup: uploading s3://${BACKUP_BUCKET}/${key}."
  if ! aws s3 cp "$PRE_MIGRATION_DUMP" "s3://${BACKUP_BUCKET}/${key}" \
      --region "$REGION" --sse AES256; then
    echo "Pre-migration backup aborted: S3 upload failed." >&2
    return 1
  fi

  remote_size="$(aws s3api head-object --bucket "$BACKUP_BUCKET" --key "$key" \
    --query ContentLength --output text 2>/dev/null || true)"
  local_size="$(wc -c < "$PRE_MIGRATION_DUMP" | tr -d '[:space:]')"
  if [[ -z "$remote_size" || "$remote_size" != "$local_size" ]]; then
    echo "Pre-migration backup aborted: uploaded size (${remote_size:-unknown}) != local size (${local_size})." >&2
    return 1
  fi

  echo "Pre-migration backup complete: s3://${BACKUP_BUCKET}/${key} (${local_size} bytes)."
  return 0
}

pre_migration_backup || {
  echo "Aborting deployment: pre-migration backup failed; migrations were not run." >&2
  exit 1
}

# Verify the exact environment the migrate one-shot receives before migrating.
# Fails fast with the settings error (missing DATABASE_URL or incomplete
# POSTGRES_*) instead of after the pre-migration backup, and catches a
# stale/incomplete service environment. Loads settings only: it does not
# connect to the database or apply anything.
docker compose --env-file .env -f "$COMPOSE_FILE" run --rm --no-deps "$API_SERVICE" \
  python -c "import server.settings.prod" || {
    echo "API settings failed to load with the deployed environment; migrations not run." >&2
    exit 1
  }

# Migrations are a controlled step; the API container no longer runs them on startup.
docker compose --env-file .env -f "$COMPOSE_FILE" run --rm "$API_SERVICE" python manage.py migrate --noinput
# Repair a pre-existing root-owned model cache volume before the API starts.
# The image runs as appuser, so a root-owned named volume would leave the
# Hugging Face cache unwritable on the next deployment.
docker compose --env-file .env -f "$COMPOSE_FILE" run \
  --rm --user root "$API_SERVICE" \
  chown -R appuser:appuser /app/.cache/huggingface
docker compose --env-file .env -f "$COMPOSE_FILE" up -d --remove-orphans

# The API container does not run migrations on startup; they were applied by
# the controlled migrate step above.

# Wait for the API container's Docker health status. Resolve the container ID
# through Compose instead of hard-coding a name: Compose v2 prefixes the project
# name and appends an ordinal (e.g. twodots-prod-api-1). A missing container
# must not be confused with a healthy one; retry while the container is created,
# then fail closed with the last known status.
HEALTH_CID=""
HEALTH_STATUS="none"
for n in $(seq 1 60); do
  HEALTH_CID="$(docker compose --env-file .env -f "$COMPOSE_FILE" ps -q "$API_SERVICE" | head -n1)"
  if [[ -n "$HEALTH_CID" ]]; then
    HEALTH_STATUS="$(docker inspect --format '{{if .State.Health}}{{.State.Health.Status}}{{else}}none{{end}}' "$HEALTH_CID" 2>/dev/null || true)"
  else
    HEALTH_STATUS="none"
  fi
  if [[ "$HEALTH_STATUS" == "healthy" ]]; then
    echo "Application health check passed (container: $HEALTH_CID)."
    break
  fi
  if [[ "$n" -eq 60 ]]; then
    docker compose --env-file .env -f "$COMPOSE_FILE" ps
    docker compose --env-file .env -f "$COMPOSE_FILE" logs --tail=150
    if [[ -n "$HEALTH_CID" ]]; then
      echo "Application health check failed (container: $HEALTH_CID, last status: $HEALTH_STATUS)." >&2
    else
      echo "Application health check failed: no ${API_SERVICE} container found via Compose." >&2
    fi
    exit 1
  fi
  sleep 5
done

docker compose --env-file .env -f "$COMPOSE_FILE" ps

# Daily PostgreSQL logical backup. Ported from prod.sh step 14 (CRON_INSTALL):
# flock, non-empty pg_dump -Fc, pg_restore -l archive validation BEFORE upload,
# S3 SHA-256 checksum upload + size/checksum verification (composite multipart
# falls back to download + full SHA-256), conservative best-effort retention,
# and explicit timestamped failure logging.
# Adaptation vs prod.sh: deploy.sh writes the environment file to
# "$APP_DIR/.env" (not an operator-supplied path), so __ENV_FILE__ is baked from
# APP_DIR, and __RETAIN_DAYS__/__RETAIN_COUNT__ are baked to prod.sh defaults
# (30 days / newest 14). Privilege/cwd model is unchanged.
cat > /usr/local/bin/twodots-db-backup <<'BACKUP'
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
REMOTE_SHA256_B64="$(aws --region "$REGION" s3api head-object --bucket "$BACKUP_BUCKET" --key "$KEY" --query ChecksumSHA256 --output text 2>/dev/null || true)"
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
sed -i \
  -e "s|__APP_DIR__|$APP_DIR|g" \
  -e "s|__COMPOSE_FILE__|$COMPOSE_FILE|g" \
  -e "s|__ENV_FILE__|$APP_DIR/.env|g" \
  -e "s|__BACKUP_BUCKET__|$BACKUP_BUCKET|g" \
  -e "s|__REGION__|$REGION|g" \
  -e "s|__DB_SERVICE__|$DB_SERVICE|g" \
  -e "s|__RETAIN_DAYS__|30|g" \
  -e "s|__RETAIN_COUNT__|14|g" \
  /usr/local/bin/twodots-db-backup
bash -n /usr/local/bin/twodots-db-backup
chmod 0700 /usr/local/bin/twodots-db-backup
install -d -m 0750 -o root -g root /var/log/twodots
touch /var/log/twodots/db-backup.log
chmod 0600 /var/log/twodots/db-backup.log
cat > /etc/cron.d/twodots-db-backup <<CRON
${BACKUP_CRON} root /usr/local/bin/twodots-db-backup >> /var/log/twodots/db-backup.log 2>&1
CRON
chmod 0644 /etc/cron.d/twodots-db-backup
systemctl enable --now cron
/usr/local/bin/twodots-db-backup
echo "Initial PostgreSQL backup uploaded to s3://${BACKUP_BUCKET}/postgres/"

REMOTE

chmod 0700 "$TMP_DIR/remote-deploy.sh"

log "Deploying through SSM. This can take several minutes."
# Base64 the remote script so the SSM shell command does not corrupt quoting.
REMOTE_B64="$(base64 -w0 "$TMP_DIR/remote-deploy.sh")"
REMOTE_COMMANDS="$TMP_DIR/ssm-commands.txt"
cat > "$REMOTE_COMMANDS" <<EOF
set -e
printf '%s' '$REMOTE_B64' | base64 -d > /tmp/twodots-remote-deploy.sh
chmod 0700 /tmp/twodots-remote-deploy.sh
sudo /tmp/twodots-remote-deploy.sh '$AWS_REGION' '$REPOSITORY_URL' '$GIT_BRANCH' '$REMOTE_APP_DIR' '$COMPOSE_FILE' '$GITHUB_TOKEN_PARAMETER' '$APP_ENV_PARAMETER' '$MEDIA_BUCKET' '$BACKUP_BUCKET' '$APP_HEALTH_PATH' '$APP_INTERNAL_PORT' '$DB_SERVICE' '$API_SERVICE' '$BACKUP_CRON'
rm -f /tmp/twodots-remote-deploy.sh
EOF

run_ssm_script "$REMOTE_COMMANDS"

# --------------------------- Final report -------------------------------

log "Deployment command completed."
printf '\n'
printf 'EC2 instance:       %s\n' "$INSTANCE_ID"
printf 'Public IP:          %s\n' "$PUBLIC_IP"
printf 'Media bucket:       %s\n' "$MEDIA_BUCKET"
printf 'Backup bucket:      %s\n' "$BACKUP_BUCKET"
printf 'Repository:         %s (%s)\n' "$REPOSITORY_URL" "$GIT_BRANCH"
printf 'Compose file:       %s\n' "$COMPOSE_FILE"
printf '\n'
printf 'Next checks:\n'
printf '  1. Confirm DNS points to %s.\n' "$PUBLIC_IP"
printf '  2. Confirm Vercel rewrites /api/* to the intended backend origin.\n'
printf '  3. Verify HTTPS, CSRF_TRUSTED_ORIGINS, ALLOWED_HOSTS and CORS settings.\n'
printf '  4. Verify CV upload/download uses private S3 and presigned URLs.\n'
printf '  5. Configure and test database backups + restore before production traffic.\n'
printf '\n'
warn "TLS/reverse-proxy configuration must already be defined in the production Compose stack. The script installs a daily PostgreSQL logical backup job and runs an initial backup."
warn "The Compose service names default to api and postgres. Override API_SERVICE / DB_SERVICE if your Compose file uses different names."
warn "The app's Compose configuration must provide the host port mapping used by APP_INTERNAL_PORT and must use the EC2 instance role for S3 access (no static AWS keys)."
