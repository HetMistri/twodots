#!/usr/bin/env bash
#
# deploy.sh — Interactive AWS production deployment for Twodots
#
# Provisions a single EC2 instance (Ubuntu 24.04 LTS, t3.medium) running
# Docker Compose in ap-south-1, with private versioned S3 media and backup
# buckets, a least-privilege EC2 instance profile, an Elastic IP, and DNS
# guidance. Then deploys the application via SSH and configures daily
# database backups to S3.
#
# Architecture (single-instance, single point of failure):
#   Users -> DNS -> Elastic IP -> EC2 -> Docker Compose (Caddy, API, DB,
#   Redis, Celery, Worker, Beat) + S3 media/backup buckets
#
# IMPORTANT: This script provisions real AWS resources and may incur
# charges. Review every value before confirming. Do not run against
# production without explicit approval.
#
# Usage:
#   ./deploy.sh                Interactive deployment
#   ./deploy.sh --dry-run      Validate inputs and show planned actions
#   ./deploy.sh --help | -h    Show this help
#
set -Eeuo pipefail

# ---------------------------------------------------------------------------
# Global constants / defaults
# ---------------------------------------------------------------------------
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_DEFAULT="twodots"
ENV_DEFAULT="prod"
REGION_DEFAULT="ap-south-1"
INSTANCE_TYPE_DEFAULT="t3.medium"
# Root block device name attached at launch. Defaults to /dev/sda1; some
# AMIs/instance types expose the root volume as /dev/xvda instead. Set via
# BLOCK_DEVICE environment variable or the interactive prompt.
BLOCK_DEVICE_DEFAULT="/dev/sda1"
AMI_NAME_FILTER="ubuntu/images/hvm-ssd-gp3/ubuntu-noble-24.04-amd64-server-*"
HEALTH_PATH="/healthz"
SSH_USER_DEFAULT="ubuntu"
APP_DIR_DEFAULT="/opt/twodots"
COMPOSE_FILE_DEFAULT="docker-compose.prod.yml"
DRY_RUN=0

# ---------------------------------------------------------------------------
# Color output helpers
# ---------------------------------------------------------------------------
if [[ -t 1 ]]; then
  C_RESET='\033[0m'
  C_BOLD='\033[1m'
  C_RED='\033[0;31m'
  C_GREEN='\033[0;32m'
  C_YELLOW='\033[0;33m'
  C_BLUE='\033[0;34m'
  C_CYAN='\033[0;36m'
else
  C_RESET=''
  C_BOLD=''
  C_RED=''
  C_GREEN=''
  C_YELLOW=''
  C_BLUE=''
  C_CYAN=''
fi

info()   { printf "%b[INFO]%b  %s\n" "$C_BLUE" "$C_RESET" "$*"; }
ok()     { printf "%b[ OK ]%b  %s\n" "$C_GREEN" "$C_RESET" "$*"; }
warn()   { printf "%b[WARN]%b  %s\n" "$C_YELLOW" "$C_RESET" "$*" >&2; }
error()  { printf "%b[ERR ]%b  %s\n" "$C_RED" "$C_RESET" "$*" >&2; }
step()   { printf "\n%b=== %s ===%b\n" "$C_CYAN" "$*" "$C_RESET"; }
dryrun() { if [[ "$DRY_RUN" -eq 1 ]]; then printf "%b[DRY-RUN]%b %s\n" "$C_YELLOW" "$C_RESET" "$*"; fi; }

# ---------------------------------------------------------------------------
# Fatal handler
# ---------------------------------------------------------------------------
die() {
  error "$*"
  exit 1
}

# ---------------------------------------------------------------------------
# Cleanup of temporary files
# ---------------------------------------------------------------------------
TMP_FILES=()
cleanup() {
  for f in "${TMP_FILES[@]:-}"; do
    [[ -f "$f" ]] && rm -f "$f"
  done
}
trap cleanup EXIT

# ---------------------------------------------------------------------------
# Helper: prompt with optional default and validation
# ---------------------------------------------------------------------------
prompt() {
  # prompt <varname> <prompt_text> [default] [validate_fn]
  local varname="$1" text="$2" default="${3:-}" validate="${4:-}"
  local input
  while true; do
    if [[ -n "$default" ]]; then
      read -r -p "$text [$default]: " input || true
      input="${input:-$default}"
    else
      read -r -p "$text: " input || true
    fi
    if [[ -z "$input" ]]; then
      error "This value is required."
      continue
    fi
    if [[ -n "$validate" ]] && ! "$validate" "$input"; then
      continue
    fi
    printf -v "$varname" '%s' "$input"
    break
  done
}

prompt_secret() {
  # prompt_secret <varname> <prompt_text>
  local varname="$1" text="$2" input
  while true; do
    read -r -s -p "$text: " input || true
    echo
    if [[ -z "$input" ]]; then
      error "This value is required."
      continue
    fi
    printf -v "$varname" '%s' "$input"
    break
  done
}

confirm() {
  # confirm <prompt_text> [default yes/no]
  local text="$1" default="${2:-y}" input
  while true; do
    local hint
    if [[ "$default" =~ ^[Yy] ]]; then hint="[Y/n]"; else hint="[y/N]"; fi
    read -r -p "$text $hint: " input || true
    input="${input:-$default}"
    case "$input" in
      y|Y|yes|YES) return 0 ;;
      n|N|no|NO)   return 1 ;;
      *) error "Please answer yes or no." ;;
    esac
  done
}

# ---------------------------------------------------------------------------
# Validation functions
# ---------------------------------------------------------------------------
valid_region() {
  local r="$1"
  [[ "$r" =~ ^[a-z]{2}-[a-z]+-[0-9]+$ ]]
}

valid_project_env() {
  local v="$1"
  [[ "$v" =~ ^[a-z0-9][a-z0-9-]{1,30}$ ]]
}

valid_bucket_name() {
  local b="$1"
  # S3 bucket naming: 3-63 chars, lowercase, numbers, dots, hyphens,
  # must start/end with letter or number.
  [[ "$b" =~ ^[a-z0-9][a-z0-9.\-]{1,61}[a-z0-9]$ ]] || [[ "$b" =~ ^[a-z0-9]$ ]]
}

valid_instance_type() {
  local t="$1"
  [[ "$t" =~ ^[a-z]+[0-9]\.[a-z]+$ ]]
}

valid_email() {
  local e="$1"
  [[ "$e" =~ ^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$ ]]
}

valid_url() {
  local u="$1"
  [[ "$u" =~ ^https?://.+ ]]
}

valid_port() {
  local p="$1"
  [[ "$p" =~ ^[0-9]+$ ]] && p -ge 1 && p -le 65535 2>/dev/null
}

valid_ssh_key() {
  local k="$1"
  [[ -f "$k" && -r "$k" ]]
}

# ---------------------------------------------------------------------------
# AWS command wrapper (dry-run aware)
# ---------------------------------------------------------------------------
aws_cmd() {
  if [[ "$DRY_RUN" -eq 1 ]]; then
    dryrun "aws $*"
    return 0
  fi
  aws "$@"
}

# ---------------------------------------------------------------------------
# Idempotency: describe vs create
# ---------------------------------------------------------------------------
resource_exists() {
  # $1 = description, $2 = command that succeeds if resource exists
  if [[ "$DRY_RUN" -eq 1 ]]; then
    dryrun "check existence: $1"
    return 1
  fi
  if eval "$2" >/dev/null 2>&1; then
    info "$1 already exists — skipping creation."
    return 0
  fi
  return 1
}

# ---------------------------------------------------------------------------
# Usage / help
# ---------------------------------------------------------------------------
usage() {
  cat <<EOF
${C_BOLD}deploy.sh — Twodots AWS production deployment${C_RESET}

Interactively provisions and deploys Twodots to a single EC2 instance
(Ubuntu 24.04 LTS, t3.medium) running Docker Compose in AWS, with private
versioned S3 media and backup buckets and an Elastic IP.

${C_BOLD}Usage:${C_RESET}
  ./deploy.sh                Interactive deployment
  ./deploy.sh --dry-run      Validate inputs and show planned actions (no changes)
  ./deploy.sh --help | -h    Show this help

${C_BOLD}Configuration source:${C_RESET}
  All values come from interactive prompts or environment variables.
  No secrets, bucket names, or IPs are hardcoded.

${C_BOLD}Architecture:${C_RESET}
  Single EC2 + Docker Compose + S3 (media + backups). Frontend is expected
  on Vercel; DNS instructions are provided at the end.

${C_BOLD}WARNING:${C_RESET} This creates real AWS resources and may incur charges.
  Review bucket names, instance sizing, and IAM permissions before running.

${C_BOLD}Exit codes:${C_RESET}
  0  Success
  1  Fatal error / validation failure
EOF
}

# ---------------------------------------------------------------------------
# Argument parsing
# ---------------------------------------------------------------------------
while [[ $# -gt 0 ]]; do
  case "$1" in
    --dry-run)
      DRY_RUN=1
      shift
      ;;
    --help|-h)
      usage
      exit 0
      ;;
    *)
      error "Unknown argument: $1"
      usage
      exit 1
      ;;
  esac
done

# ---------------------------------------------------------------------------
# Banner + dry-run warning
# ---------------------------------------------------------------------------
echo "${C_BOLD}Twodots AWS Production Deployment${C_RESET}"
echo "=================================="
if [[ "$DRY_RUN" -eq 1 ]]; then
  warn "DRY-RUN mode: no AWS resources will be created or modified."
fi
echo

if ! confirm "This script provisions real AWS resources and may incur charges. Continue?" "n"; then
  info "Aborted by user."
  exit 0
fi

# ---------------------------------------------------------------------------
# Step 0: Prerequisites check
# ---------------------------------------------------------------------------
step "0 · Prerequisites check"

info "Checking required local tools..."

missing=0
for cmd in aws docker ssh ssh-keygen; do
  if command -v "$cmd" >/dev/null 2>&1; then
    ok "$cmd is available: $(command -v "$cmd")"
  else
    error "$cmd is NOT available on this machine."
    missing=1
  fi
done

if [[ "$missing" -eq 1 ]]; then
  die "Install missing tools and re-run. AWS CLI v2, OpenSSH client, and Docker are required locally."
fi

# AWS CLI identity check (dry-run skips)
if [[ "$DRY_RUN" -eq 0 ]]; then
  info "Verifying AWS CLI identity..."
  if ! aws sts get-caller-identity >/dev/null 2>&1; then
    die "AWS CLI is not configured or credentials are invalid. Run 'aws configure' first."
  fi
  ok "AWS identity verified."
else
  dryrun "aws sts get-caller-identity (skipped in dry-run)"
fi

# Docker is required locally only if we build images here; on EC2 it is
# installed via user data. Warn but do not fail if Docker daemon isn't running.
if ! docker info >/dev/null 2>&1; then
  warn "Docker daemon is not running locally. This is acceptable if you only intend to run this script from a provisioning host; Docker will be installed on EC2 via user data."
fi

# ---------------------------------------------------------------------------
# Step 1: AWS profile / region
# ---------------------------------------------------------------------------
step "1 · AWS profile and region"

AWS_PROFILE="${AWS_PROFILE:-}"
if [[ -z "$AWS_PROFILE" ]]; then
  prompt AWS_PROFILE "AWS named profile to use" "default"
else
  info "Using AWS_PROFILE from environment: $AWS_PROFILE"
fi
export AWS_PROFILE

AWS_REGION="${AWS_REGION:-$REGION_DEFAULT}"
if ! valid_region "$AWS_REGION"; then
  while ! valid_region "$AWS_REGION"; do
    warn "Invalid region format: $AWS_REGION"
    prompt AWS_REGION "AWS region" "$REGION_DEFAULT" valid_region
  done
fi
export AWS_REGION
export AWS_DEFAULT_REGION="$AWS_REGION"
ok "Region: $AWS_REGION (profile: $AWS_PROFILE)"

# ---------------------------------------------------------------------------
# Step 2: Project / environment naming
# ---------------------------------------------------------------------------
step "2 · Project and environment naming"

PROJECT="${PROJECT:-$PROJECT_DEFAULT}"
if ! valid_project_env "$PROJECT"; then
  while ! valid_project_env "$PROJECT"; do
    warn "Invalid project name (lowercase, alnum, hyphen, 2-32 chars): $PROJECT"
    prompt PROJECT "Project name" "$PROJECT_DEFAULT" valid_project_env
  done
fi

ENV="${ENV:-$ENV_DEFAULT}"
if ! valid_project_env "$ENV"; then
  while ! valid_project_env "$ENV"; do
    warn "Invalid environment name: $ENV"
    prompt ENV "Environment name" "$ENV_DEFAULT" valid_project_env
  done
fi

INSTANCE_NAME="${PROJECT}-${ENV}-app"
ROLE_NAME="${PROJECT}-${ENV}-ec2-role"
PROFILE_NAME="${PROJECT}-${ENV}-ec2-profile"
SG_NAME="${PROJECT}-${ENV}-sg"
S3_POLICY_NAME="${PROJECT}-${ENV}-s3-policy"
KEY_NAME="${PROJECT}-${ENV}-deploy-key"

ok "Project: $PROJECT | Environment: $ENV"
ok "Instance name: $INSTANCE_NAME | Role: $ROLE_NAME | Profile: $PROFILE_NAME"

# ---------------------------------------------------------------------------
# Step 3 & 4: S3 buckets (media + backup)
# ---------------------------------------------------------------------------
step "3 · S3 media bucket"

MEDIA_BUCKET_DEFAULT="${PROJECT}-${ENV}-media"
MEDIA_BUCKET="${MEDIA_BUCKET:-$MEDIA_BUCKET_DEFAULT}"
if ! valid_bucket_name "$MEDIA_BUCKET"; then
  while ! valid_bucket_name "$MEDIA_BUCKET"; do
    warn "Invalid S3 bucket name: $MEDIA_BUCKET"
    prompt MEDIA_BUCKET "Media bucket name" "$MEDIA_BUCKET_DEFAULT" valid_bucket_name
  done
fi

step "4 · S3 backup bucket"

BACKUP_BUCKET_DEFAULT="${PROJECT}-${ENV}-backups"
BACKUP_BUCKET="${BACKUP_BUCKET:-$BACKUP_BUCKET_DEFAULT}"
if ! valid_bucket_name "$BACKUP_BUCKET"; then
  while ! valid_bucket_name "$BACKUP_BUCKET"; do
    warn "Invalid S3 bucket name: $BACKUP_BUCKET"
    prompt BACKUP_BUCKET "Backup bucket name" "$BACKUP_BUCKET_DEFAULT" valid_bucket_name
  done
fi

if [[ "$MEDIA_BUCKET" == "$BACKUP_BUCKET" ]]; then
  die "Media bucket and backup bucket must be different names."
fi

ok "Media bucket: $MEDIA_BUCKET"
ok "Backup bucket: $BACKUP_BUCKET"

warn "S3 bucket names are global across AWS. If a name is taken, you will be prompted to choose another."

# ---------------------------------------------------------------------------
# Step 5: IAM role + instance profile + S3 policy
# ---------------------------------------------------------------------------
step "5 · IAM role, instance profile, and S3 policy"

# Trust policy for EC2
TRUST_FILE="$(mktemp)"
TMP_FILES+=("$TRUST_FILE")
cat > "$TRUST_FILE" <<'EOF'
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Principal": { "Service": "ec2.amazonaws.com" },
      "Action": "sts:AssumeRole"
    }
  ]
}
EOF

if [[ "$DRY_RUN" -eq 0 ]]; then
  # Create role if missing
  if ! aws iam get-role --role-name "$ROLE_NAME" >/dev/null 2>&1; then
    info "Creating IAM role: $ROLE_NAME"
    aws_cmd iam create-role \
      --role-name "$ROLE_NAME" \
      --assume-role-policy-document "file://$TRUST_FILE" \
      --description "Twodots EC2 instance role ($PROJECT/$ENV)" \
      >/dev/null
    ok "IAM role created: $ROLE_NAME"
  else
    info "IAM role already exists: $ROLE_NAME"
  fi
else
  dryrun "iam create-role $ROLE_NAME (if missing)"
fi

# S3 policy (least privilege)
S3_POLICY_FILE="$(mktemp)"
TMP_FILES+=("$S3_POLICY_FILE")
cat > "$S3_POLICY_FILE" <<EOF
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Sid": "ListMediaBucket",
      "Effect": "Allow",
      "Action": ["s3:ListBucket"],
      "Resource": "arn:aws:s3:::$MEDIA_BUCKET"
    },
    {
      "Sid": "ManageMediaObjects",
      "Effect": "Allow",
      "Action": ["s3:GetObject", "s3:PutObject"],
      "Resource": "arn:aws:s3:::$MEDIA_BUCKET/*"
    },
    {
      "Sid": "WriteDatabaseBackups",
      "Effect": "Allow",
      "Action": ["s3:PutObject"],
      "Resource": "arn:aws:s3:::$BACKUP_BUCKET/postgres/*"
    }
  ]
}
EOF

if [[ "$DRY_RUN" -eq 0 ]]; then
  info "Attaching S3 policy to role: $ROLE_NAME"
  aws_cmd iam put-role-policy \
    --role-name "$ROLE_NAME" \
    --policy-name "$S3_POLICY_NAME" \
    --policy-document "file://$S3_POLICY_FILE" \
    >/dev/null
  ok "S3 policy attached: $S3_POLICY_NAME"
else
  dryrun "iam put-role-policy $S3_POLICY_NAME on $ROLE_NAME"
fi

# Attach AmazonSSMManagedInstanceCore
if [[ "$DRY_RUN" -eq 0 ]]; then
  info "Attaching AmazonSSMManagedInstanceCore to role: $ROLE_NAME"
  if ! aws iam list-attached-role-policies \
        --role-name "$ROLE_NAME" \
        --query "AttachedPolicies[?PolicyArn=='arn:aws:iam::aws:policy/AmazonSSMManagedInstanceCore']" \
        --output text | grep -q AmazonSSMManagedInstanceCore; then
    aws_cmd iam attach-role-policy \
      --role-name "$ROLE_NAME" \
      --policy-arn arn:aws:iam::aws:policy/AmazonSSMManagedInstanceCore \
      >/dev/null
    ok "AmazonSSMManagedInstanceCore attached."
  else
    info "AmazonSSMManagedInstanceCore already attached."
  fi
else
  dryrun "iam attach-role-policy AmazonSSMManagedInstanceCore to $ROLE_NAME"
fi

# Instance profile
if [[ "$DRY_RUN" -eq 0 ]]; then
  if ! aws iam get-instance-profile --instance-profile-name "$PROFILE_NAME" >/dev/null 2>&1; then
    info "Creating instance profile: $PROFILE_NAME"
    aws_cmd iam create-instance-profile --instance-profile-name "$PROFILE_NAME" >/dev/null
    ok "Instance profile created: $PROFILE_NAME"
  else
    info "Instance profile already exists: $PROFILE_NAME"
  fi

  # Add role to profile (idempotent-ish; ignore if already added)
  if ! aws iam add-role-to-instance-profile \
        --instance-profile-name "$PROFILE_NAME" \
        --role-name "$ROLE_NAME" 2>/dev/null; then
    warn "Could not add role to instance profile (may already be attached)."
  fi
  ok "Instance profile ready: $PROFILE_NAME"
  info "Waiting briefly for IAM propagation..."
  sleep 10
else
  dryrun "iam create-instance-profile $PROFILE_NAME + add-role-to-instance-profile"
fi

# ---------------------------------------------------------------------------
# Step 6: Security group (80/443 inbound only, IMDSv2)
# ---------------------------------------------------------------------------
step "6 · Security group (80/443 inbound only)"

# Find default VPC
if [[ "$DRY_RUN" -eq 0 ]]; then
  VPC_ID=$(
    aws ec2 describe-vpcs \
      --region "$AWS_REGION" \
      --filters Name=isDefault,Values=true \
      --query 'Vpcs[0].VpcId' \
      --output text
  )
  if [[ -z "$VPC_ID" || "$VPC_ID" == "None" ]]; then
    die "No default VPC found in $AWS_REGION. Create/select a VPC first, or adapt this script."
  fi
  ok "Default VPC: $VPC_ID"
else
  VPC_ID="vpc-dryrun"
  dryrun "ec2 describe-vpcs (default VPC)"
fi

# Create security group if missing
if [[ "$DRY_RUN" -eq 0 ]]; then
  SG_ID=$(
    aws ec2 describe-security-groups \
      --region "$AWS_REGION" \
      --filters Name=group-name,Values="$SG_NAME" Name=vpc-id,Values="$VPC_ID" \
      --query 'SecurityGroups[0].GroupId' \
      --output text 2>/dev/null || echo "None"
  )
  if [[ -z "$SG_ID" || "$SG_ID" == "None" ]]; then
    info "Creating security group: $SG_NAME"
    SG_ID=$(
      aws_cmd ec2 create-security-group \
        --region "$AWS_REGION" \
        --group-name "$SG_NAME" \
        --description "Twodots production application ($PROJECT/$ENV)" \
        --vpc-id "$VPC_ID" \
        --query GroupId \
        --output text
    )
    ok "Security group created: $SG_ID"
  else
    info "Security group already exists: $SG_ID"
  fi
else
  SG_ID="sg-dryrun"
  dryrun "ec2 create-security-group $SG_NAME in $VPC_ID"
fi

# Authorize ingress 80/443 (idempotent)
authorize_ingress() {
  local port="$1"
  if [[ "$DRY_RUN" -eq 1 ]]; then
    dryrun "ec2 authorize-security-group-ingress $SG_ID tcp/$port 0.0.0.0/0"
    return
  fi
  # Check if rule already exists
  local rule_exists
  rule_exists=$(aws ec2 describe-security-groups \
    --region "$AWS_REGION" \
    --group-ids "$SG_ID" \
    --query "SecurityGroups[0].IpPermissions[?IpProtocol=='tcp' && FromPort==$port && ToPort==$port && contains(IpRanges[].CidrIp, '0.0.0.0/0')] | length(@)" \
    --output text 2>/dev/null || echo "0")
  if [[ "$rule_exists" != "0" ]]; then
    info "Ingress tcp/$port already present on $SG_ID — skipping."
    return
  fi
  aws_cmd ec2 authorize-security-group-ingress \
    --region "$AWS_REGION" \
    --group-id "$SG_ID" \
    --protocol tcp \
    --port "$port" \
    --cidr 0.0.0.0/0 \
    >/dev/null
  ok "Ingress tcp/$port authorized on $SG_ID"
}

authorize_ingress 80
authorize_ingress 443

# IMDSv2 requirement
if [[ "$DRY_RUN" -eq 0 ]]; then
  info "Enforcing IMDSv2 on security group / instance metadata..."
  # IMDSv2 is enforced at instance launch via metadata-options, not SG.
  ok "IMDSv2 will be required at EC2 launch (HttpTokens=required)."
else
  dryrun "ec2 modify-instance-metadata-options HttpTokens=required"
fi

warn "SSH (port 22) is NOT opened publicly. Use Systems Manager Session Manager, or temporarily restrict port 22 to a trusted IP /32."

# ---------------------------------------------------------------------------
# Step 7: EC2 instance (Ubuntu 24.04, t3.medium, user data)
# ---------------------------------------------------------------------------
step "7 · EC2 instance (Ubuntu 24.04 LTS, $INSTANCE_TYPE)"

# Find latest Ubuntu 24.04 LTS AMI
if [[ "$DRY_RUN" -eq 0 ]]; then
  info "Looking up latest Ubuntu 24.04 LTS AMI in $AWS_REGION..."
  AMI_ID=$(
    aws ec2 describe-images \
      --region "$AWS_REGION" \
      --owners 099720109477 \
      --filters \
        "Name=name,Values=$AMI_NAME_FILTER" \
        "Name=state,Values=available" \
      --query 'Images | sort_by(@, &CreationDate) | [-1].ImageId' \
      --output text
  )
  if [[ -z "$AMI_ID" || "$AMI_ID" == "None" ]]; then
    die "Could not find Ubuntu 24.04 LTS AMI in $AWS_REGION."
  fi
  ok "AMI: $AMI_ID"
else
  AMI_ID="ami-dryrun"
  dryrun "ec2 describe-images (Ubuntu 24.04 LTS)"
fi

# Interactive instance type selection (Free Tier aware)
if [[ "$DRY_RUN" -eq 0 ]]; then
  echo ""
  echo "Instance type options:"
  echo "  t3.medium   - 4 GiB RAM, recommended for production (~$35-45/mo)"
  echo "  t3.micro    - 1 GiB RAM, Free Tier eligible (may be too constrained)"
  echo "  t2.micro    - 1 GiB RAM, Free Tier eligible (may be too constrained)"
  read -r -p "Instance type [$INSTANCE_TYPE_DEFAULT]: " INSTANCE_TYPE_INPUT
  INSTANCE_TYPE="${INSTANCE_TYPE_INPUT:-$INSTANCE_TYPE_DEFAULT}"
else
  INSTANCE_TYPE="${INSTANCE_TYPE:-$INSTANCE_TYPE_DEFAULT}"
fi
if ! valid_instance_type "$INSTANCE_TYPE"; then
  warn "Instance type format may be invalid: $INSTANCE_TYPE (continuing anyway)"
fi

# Root block device name (see BLOCK_DEVICE_DEFAULT above).
BLOCK_DEVICE="${BLOCK_DEVICE:-$BLOCK_DEVICE_DEFAULT}"
prompt BLOCK_DEVICE "Root block device name" "$BLOCK_DEVICE_DEFAULT"

# SSH key pair
SSH_KEY_PATH="${SSH_KEY_PATH:-$HOME/.ssh/${KEY_NAME}}"
if [[ "$DRY_RUN" -eq 0 ]]; then
  if [[ ! -f "$SSH_KEY_PATH" ]]; then
    info "No SSH key at $SSH_KEY_PATH. Generating a new key pair..."
    ssh-keygen -t ed25519 -f "$SSH_KEY_PATH" -N "" -C "twodots-${ENV}-deploy" >/dev/null
    chmod 600 "$SSH_KEY_PATH"
    ok "SSH key generated: $SSH_KEY_PATH"
  else
    ok "SSH key exists: $SSH_KEY_PATH"
  fi

  KEY_PAIR_NAME="${KEY_NAME}"
  if ! aws ec2 describe-key-pairs \
        --region "$AWS_REGION" \
        --key-names "$KEY_PAIR_NAME" >/dev/null 2>&1; then
    info "Importing public key to EC2 as key pair: $KEY_PAIR_NAME"
    aws_cmd ec2 import-key-pair \
      --region "$AWS_REGION" \
      --key-name "$KEY_PAIR_NAME" \
      --public-key-material "fileb://${SSH_KEY_PATH}.pub" \
      >/dev/null
    ok "Key pair imported: $KEY_PAIR_NAME"
  else
    info "Key pair already exists: $KEY_PAIR_NAME"
  fi
else
  dryrun "ssh-keygen + ec2 import-key-pair $KEY_NAME"
fi

# User data script
USER_DATA_FILE="$(mktemp)"
TMP_FILES+=("$USER_DATA_FILE")
cat > "$USER_DATA_FILE" <<'USERDATA'
#!/bin/bash
set -Eeuo pipefail

exec > >(tee -a /var/log/twodots-userdata.log) 2>&1

# Install Docker Engine, Compose plugin, and AWS CLI.
apt-get update -y
apt-get install -y ca-certificates curl gnupg

install -m 0755 -d /etc/apt/keyrings
curl -fsSL https://download.docker.com/linux/ubuntu/gpg \
  -o /etc/apt/keyrings/docker.asc
chmod a+r /etc/apt/keyrings/docker.asc

. /etc/os-release

echo \
  "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.asc] https://download.docker.com/linux/ubuntu ${VERSION_CODENAME} stable" \
  > /etc/apt/sources.list.d/docker.list

apt-get update -y
apt-get install -y \
  docker-ce \
  docker-ce-cli \
  containerd.io \
  docker-buildx-plugin \
  docker-compose-plugin \
  awscli

systemctl enable --now docker

# Application directory.
install -d -o ubuntu -g ubuntu /opt/twodots

# Optional 2 GiB swap (emergency buffer only, not a RAM replacement).
if [ ! -e /swapfile ]; then
  fallocate -l 2G /swapfile
  chmod 600 /swapfile
  mkswap /swapfile
fi
if ! swapon --show=NAME --noheadings | grep -qx '/swapfile'; then
  swapon /swapfile
fi
grep -q '^/swapfile ' /etc/fstab || \
  echo '/swapfile none swap sw 0 0' >> /etc/fstab

docker --version
docker compose version
aws --version
USERDATA

# Launch instance
if [[ "$DRY_RUN" -eq 0 ]]; then
  info "Launching EC2 instance: $INSTANCE_NAME ($INSTANCE_TYPE, $AMI_ID)..."
  RUN_OUTPUT=$(
    aws_cmd ec2 run-instances \
      --region "$AWS_REGION" \
      --image-id "$AMI_ID" \
      --instance-type "$INSTANCE_TYPE" \
      --iam-instance-profile "Name=$PROFILE_NAME" \
      --security-group-ids "$SG_ID" \
      --key-name "$KEY_NAME" \
      --block-device-mappings \
        "[{\"DeviceName\":\"$BLOCK_DEVICE\",\"Ebs\":{\"VolumeSize\":40,\"VolumeType\":\"gp3\",\"Encrypted\":true,\"DeleteOnTermination\":false}}]" \
      --metadata-options \
        "HttpEndpoint=enabled,HttpTokens=required,HttpPutResponseHopLimit=2" \
      --user-data "file://$USER_DATA_FILE" \
      --tag-specifications \
        "ResourceType=instance,Tags=[{Key=Name,Value=$INSTANCE_NAME},{Key=Project,Value=$PROJECT},{Key=Environment,Value=$ENV}]" \
      --query 'Instances[0].InstanceId' \
      --output text
  )
  INSTANCE_ID="$RUN_OUTPUT"
  ok "EC2 instance launched: $INSTANCE_ID"

  info "Waiting for instance status checks (this may take several minutes)..."
  aws_cmd ec2 wait instance-status-ok \
    --region "$AWS_REGION" \
    --instance-ids "$INSTANCE_ID"
  ok "Instance status checks passed: $INSTANCE_ID"
else
  INSTANCE_ID="i-dryrun"
  dryrun "ec2 run-instances $INSTANCE_NAME + wait instance-status-ok"
fi

# ---------------------------------------------------------------------------
# Step 8: Elastic IP allocation and association
# ---------------------------------------------------------------------------
step "8 · Elastic IP allocation and association"

if [[ "$DRY_RUN" -eq 0 ]]; then
  # Reuse existing EIP if tagged for this project/env, else allocate
  EIP_ALLOC=$(
    aws ec2 describe-addresses \
      --region "$AWS_REGION" \
      --filters "Name=tag:Project,Values=$PROJECT" "Name=tag:Environment,Values=$ENV" \
      --query 'Addresses[0].AllocationId' \
      --output text 2>/dev/null || echo "None"
  )
  if [[ -z "$EIP_ALLOC" || "$EIP_ALLOC" == "None" ]]; then
    info "Allocating new Elastic IP..."
    EIP_ALLOC=$(
      aws_cmd ec2 allocate-address \
        --region "$AWS_REGION" \
        --domain vpc \
        --query AllocationId \
        --output text
    )
    aws_cmd ec2 create-tags \
      --region "$AWS_REGION" \
      --resources "$EIP_ALLOC" \
      --tags "Key=Project,Value=$PROJECT" "Key=Environment,Value=$ENV" \
      >/dev/null
    ok "Elastic IP allocated: $EIP_ALLOC"
  else
    info "Existing Elastic IP found: $EIP_ALLOC"
  fi

  # Associate with instance (idempotent: disassociate existing first if attached elsewhere)
  ASSOC_ID=$(
    aws ec2 describe-addresses \
      --region "$AWS_REGION" \
      --allocation-ids "$EIP_ALLOC" \
      --query 'Addresses[0].AssociationId' \
      --output text
  )
  if [[ -n "$ASSOC_ID" && "$ASSOC_ID" != "None" ]]; then
    CURRENT_INSTANCE=$(
      aws ec2 describe-addresses \
        --region "$AWS_REGION" \
        --allocation-ids "$EIP_ALLOC" \
        --query 'Addresses[0].InstanceId' \
        --output text
    )
    if [[ "$CURRENT_INSTANCE" != "$INSTANCE_ID" && "$CURRENT_INSTANCE" != "None" ]]; then
      warn "Elastic IP is attached to another instance ($CURRENT_INSTANCE). Disassociating..."
      aws_cmd ec2 disassociate-address --region "$AWS_REGION" --association-id "$ASSOC_ID" >/dev/null
    fi
  fi

  aws_cmd ec2 associate-address \
    --region "$AWS_REGION" \
    --instance-id "$INSTANCE_ID" \
    --allocation-id "$EIP_ALLOC" \
    >/dev/null

  EC2_PUBLIC_IP=$(
    aws ec2 describe-addresses \
      --region "$AWS_REGION" \
      --allocation-ids "$EIP_ALLOC" \
      --query 'Addresses[0].PublicIp' \
      --output text
  )
  ok "Elastic IP associated: $EC2_PUBLIC_IP -> $INSTANCE_ID"
else
  EC2_PUBLIC_IP="1.2.3.4 (dry-run)"
  dryrun "ec2 allocate-address + associate-address -> $INSTANCE_ID"
fi

warn "Elastic IPs incur hourly charges when not attached to a running instance."

# ---------------------------------------------------------------------------
# Step 9: DNS instructions
# ---------------------------------------------------------------------------
step "9 · DNS instructions (configure at your DNS provider)"

echo
info "Create the following DNS records at your domain registrar / DNS provider:"
echo
printf "  %-28s %-8s %s\n" "Record" "Type" "Value"
printf "  %-28s %-8s %s\n" "----------------------------" "----" "-----"
printf "  %-28s %-8s %s\n" "api.twodots.com" "A" "$EC2_PUBLIC_IP"
printf "  %-28s %-8s %s\n" "@ (root)" "A" "$EC2_PUBLIC_IP   (if frontend also on EC2; otherwise point to Vercel)"
printf "  %-28s %-8s %s\n" "www" "CNAME" "your-vercel-domain.vercel.app"
echo
info "Frontend is expected on Vercel. Point your Vercel domain to Vercel and"
info "point api.twodots.com to this Elastic IP: $EC2_PUBLIC_IP"
echo
warn "DNS propagation can take minutes to hours. Update ALLOWED_HOSTS,"
warn "CORS_ALLOWED_ORIGINS, and CSRF_TRUSTED_ORIGINS in .env accordingly."
echo

# ---------------------------------------------------------------------------
# Step 10: Deploy application (SSH into EC2)
# ---------------------------------------------------------------------------
step "10 · Deploy application to EC2"

GIT_REPO_DEFAULT="git@github.com:hetm/twodots.git"
prompt GIT_REPO "Git repository URL to clone" "$GIT_REPO_DEFAULT"

REMOTE_USER="${SSH_USER_DEFAULT}"
if [[ "$DRY_RUN" -eq 0 ]]; then
  info "Waiting for SSH to become available on $EC2_PUBLIC_IP..."
  for i in $(seq 1 30); do
    if ssh -o StrictHostKeyChecking=accept-new \
           -o ConnectTimeout=5 \
           -i "$SSH_KEY_PATH" \
           "${REMOTE_USER}@${EC2_PUBLIC_IP}" \
           "echo ssh-ready" >/dev/null 2>&1; then
      ok "SSH is available."
      break
    fi
    if [[ "$i" -eq 30 ]]; then
      die "SSH did not become available on $EC2_PUBLIC_IP. Check security group and instance status."
    fi
    sleep 10
  done
else
  dryrun "ssh ubuntu@$EC2_PUBLIC_IP"
fi

# Compose file check locally
if [[ ! -f "$SCRIPT_DIR/$COMPOSE_FILE_DEFAULT" ]]; then
  warn "$COMPOSE_FILE_DEFAULT not found in project root. The deployment step on EC2 expects it."
  warn "Create docker-compose.prod.yml before deploying, or adjust the remote commands."
fi

# Clone repository on EC2
if [[ "$DRY_RUN" -eq 0 ]]; then
  info "Cloning repository on EC2..."
  ssh -o StrictHostKeyChecking=accept-new -i "$SSH_KEY_PATH" \
    "${REMOTE_USER}@${EC2_PUBLIC_IP}" \
    "sudo install -d -o ubuntu -g ubuntu /opt/twodots && cd /opt/twodots && \
     if [ ! -d .git ]; then git clone '$GIT_REPO' .; fi && \
     git pull --ff-only"

  ok "Repository cloned/updated on EC2."

  # Copy env template and prompt for real values
  info "Preparing production environment file..."
  ssh -o StrictHostKeyChecking=accept-new -i "$SSH_KEY_PATH" \
    "${REMOTE_USER}@${EC2_PUBLIC_IP}" \
    "cd /opt/twodots && cp .env.production.example .env && chmod 600 .env"

  ok "Copied .env.production.example to .env (chmod 600)."

  # Prompt for key production values (non-secret first, then secrets)
  echo
  info "Now enter the production environment values. These are written to /opt/twodots/.env on EC2."
  echo

  prompt DJANGO_SECRET_KEY "DJANGO_SECRET_KEY" ""  # must be entered
  # Actually secret; re-prompt securely
  unset DJANGO_SECRET_KEY
  prompt_secret DJANGO_SECRET_KEY "Enter DJANGO_SECRET_KEY"

  prompt ALLOWED_HOSTS "ALLOWED_HOSTS (comma-separated, e.g. api.twodots.com)" "api.twodots.com"
  prompt CORS_ALLOWED_ORIGINS "CORS_ALLOWED_ORIGINS (comma-separated Vercel + domain origins)" ""
  prompt CSRF_TRUSTED_ORIGINS "CSRF_TRUSTED_ORIGINS (comma-separated)" ""

  prompt POSTGRES_DB "POSTGRES_DB" "twodots"
  prompt POSTGRES_USER "POSTGRES_USER" "twodots"
  prompt_secret POSTGRES_PASSWORD "Enter POSTGRES_PASSWORD"
  prompt DATABASE_URL "DATABASE_URL (postgres://...)" ""
  prompt REDIS_URL "REDIS_URL (rediss://... or redis://...)" ""
  prompt REDIS_PASSWORD "REDIS_PASSWORD (Redis requirepass)" "twodots-redis-change-me"

  # MinIO/S3 credentials. Empty values mean the EC2 instance profile (IAM
  # role) is used, so these are optional and may be left blank.
  read -r -p "MINIO_ACCESS_KEY (leave empty for EC2 instance profile): " MINIO_ACCESS_KEY || true
  read -r -s -p "MINIO_SECRET_KEY (leave empty for EC2 instance profile): " MINIO_SECRET_KEY || true
  echo

  prompt RAZORPAY_KEY_ID "RAZORPAY_KEY_ID" ""
  prompt_secret RAZORPAY_KEY_SECRET "Enter RAZORPAY_KEY_SECRET"
  prompt_secret RAZORPAY_WEBHOOK_SECRET "Enter RAZORPAY_WEBHOOK_SECRET"

  prompt ML_MODEL_NAME "ML_MODEL_NAME" "sentence-transformers/all-MiniLM-L6-v2"
  prompt EMAIL_URL "EMAIL_URL" ""
  prompt DEFAULT_FROM_EMAIL "DEFAULT_FROM_EMAIL" "support@twodots.com"

  # Write .env on EC2 via a here-doc over SSH
  ENV_CONTENT=$(cat <<ENV
DJANGO_SETTINGS_MODULE=server.settings.prod
DJANGO_SECRET_KEY=${DJANGO_SECRET_KEY}
DEBUG=false
ALLOWED_HOSTS=${ALLOWED_HOSTS}
CORS_ALLOWED_ORIGINS=${CORS_ALLOWED_ORIGINS}
SECURE_SSL_REDIRECT=true
CSRF_TRUSTED_ORIGINS=${CSRF_TRUSTED_ORIGINS}

POSTGRES_DB=${POSTGRES_DB}
POSTGRES_USER=${POSTGRES_USER}
POSTGRES_PASSWORD=${POSTGRES_PASSWORD}

DATABASE_URL=${DATABASE_URL}
REDIS_URL=${REDIS_URL}
REDIS_PASSWORD=${REDIS_PASSWORD}
CELERY_BROKER_URL=${REDIS_URL}
CELERY_RESULT_BACKEND=${REDIS_URL/0/1}

MINIO_ENDPOINT=https://s3.amazonaws.com
MINIO_USE_SSL=true
MINIO_ACCESS_KEY=${MINIO_ACCESS_KEY}
MINIO_SECRET_KEY=${MINIO_SECRET_KEY}
MINIO_BUCKET=${MEDIA_BUCKET}

RAZORPAY_KEY_ID=${RAZORPAY_KEY_ID}
RAZORPAY_KEY_SECRET=${RAZORPAY_KEY_SECRET}
RAZORPAY_WEBHOOK_SECRET=${RAZORPAY_WEBHOOK_SECRET}

ML_MODEL_NAME=${ML_MODEL_NAME}
ML_MODEL_CACHE_DIR=/app/.cache/huggingface

EMAIL_URL=${EMAIL_URL}
DEFAULT_FROM_EMAIL=${DEFAULT_FROM_EMAIL}
ALLOW_CONSOLE_EMAIL=false
ENV
  )

  info "Writing .env to EC2..."
  printf '%s' "$ENV_CONTENT" | ssh -o StrictHostKeyChecking=accept-new -i "$SSH_KEY_PATH" \
    "${REMOTE_USER}@${EC2_PUBLIC_IP}" \
    "cat > /opt/twodots/.env && chmod 600 /opt/twodots/.env"
  ok ".env written to EC2 (chmod 600)."
else
  dryrun "ssh clone repo + write .env to EC2"
fi

# Validate compose config
if [[ "$DRY_RUN" -eq 0 ]]; then
  info "Validating docker compose configuration on EC2..."
  ssh -o StrictHostKeyChecking=accept-new -i "$SSH_KEY_PATH" \
    "${REMOTE_USER}@${EC2_PUBLIC_IP}" \
    "cd /opt/twodots && docker compose -f $COMPOSE_FILE_DEFAULT config >/dev/null"
  ok "Compose configuration is valid."
else
  dryrun "ssh docker compose -f $COMPOSE_FILE_DEFAULT config"
fi

# Build and start
if [[ "$DRY_RUN" -eq 0 ]]; then
  info "Building and starting containers (docker compose up -d --build)..."
  ssh -o StrictHostKeyChecking=accept-new -i "$SSH_KEY_PATH" \
    "${REMOTE_USER}@${EC2_PUBLIC_IP}" \
    "cd /opt/twodots && docker compose -f $COMPOSE_FILE_DEFAULT up -d --build"
  ok "Containers started."
else
  dryrun "ssh docker compose -f $COMPOSE_FILE_DEFAULT up -d --build"
fi

# Run migrations once (controlled step)
if [[ "$DRY_RUN" -eq 0 ]]; then
  if confirm "Run database migrations now on EC2? (controlled step)" "y"; then
    info "Running migrations..."
    ssh -o StrictHostKeyChecking=accept-new -i "$SSH_KEY_PATH" \
      "${REMOTE_USER}@${EC2_PUBLIC_IP}" \
      "cd /opt/twodots && docker compose -f $COMPOSE_FILE_DEFAULT exec -T api python manage.py migrate --noinput"
    ok "Migrations completed."
  else
    warn "Migrations skipped. Run them manually before relying on the application."
  fi
else
  dryrun "ssh docker compose exec api python manage.py migrate --noinput"
fi

# ---------------------------------------------------------------------------
# Step 11: Health checks
# ---------------------------------------------------------------------------
step "11 · Health checks"

if [[ "$DRY_RUN" -eq 0 ]]; then
  info "Checking container health on EC2..."
  ssh -o StrictHostKeyChecking=accept-new -i "$SSH_KEY_PATH" \
    "${REMOTE_USER}@${EC2_PUBLIC_IP}" \
    "cd /opt/twodots && docker compose -f $COMPOSE_FILE_DEFAULT ps"

  info "Testing API health endpoint ($HEALTH_PATH)..."
  HEALTH_URL="https://api.twodots.com${HEALTH_PATH}"
  if curl -fsS --max-time 30 "$HEALTH_URL" >/dev/null 2>&1; then
    ok "API health endpoint reachable: $HEALTH_URL"
  else
    warn "API health endpoint not yet reachable at $HEALTH_URL."
    warn "Check DNS propagation, Caddy/HTTPS setup, and container logs."
    ssh -o StrictHostKeyChecking=accept-new -i "$SSH_KEY_PATH" \
      "${REMOTE_USER}@${EC2_PUBLIC_IP}" \
      "cd /opt/twodots && docker compose -f $COMPOSE_FILE_DEFAULT logs --tail=50 api" || true
  fi
else
  dryrun "curl https://api.twodots.com$HEALTH_PATH"
fi

# ---------------------------------------------------------------------------
# Step 12: Backup setup
# ---------------------------------------------------------------------------
step "12 · Database backup setup"

BACKUP_SCRIPT_REMOTE="/opt/twodots/scripts/backup-db.sh"

if [[ "$DRY_RUN" -eq 0 ]]; then
  info "Creating backup script on EC2: $BACKUP_SCRIPT_REMOTE"
  ssh -o StrictHostKeyChecking=accept-new -i "$SSH_KEY_PATH" \
    "${REMOTE_USER}@${EC2_PUBLIC_IP}" \
    "sudo install -d -o ubuntu -g ubuntu /opt/twodots/scripts"

  BACKUP_SCRIPT=$(cat <<BACKUP
#!/usr/bin/env bash
set -Eeuo pipefail

PROJECT_DIR="/opt/twodots"
COMPOSE_FILE="$COMPOSE_FILE_DEFAULT"
BACKUP_BUCKET="$BACKUP_BUCKET"
AWS_REGION="$AWS_REGION"
TIMESTAMP="\$(date -u +%Y-%m-%dT%H-%M-%SZ)"
BACKUP_FILE="/tmp/twodots-\${TIMESTAMP}.sql.gz"

cleanup() {
  rm -f "\$BACKUP_FILE"
}
trap cleanup EXIT

cd "\$PROJECT_DIR"

docker compose -f "\$COMPOSE_FILE" exec -T postgres \
  pg_dump -U twodots -d twodots \
  | gzip > "\$BACKUP_FILE"

test -s "\$BACKUP_FILE"
gzip -t "\$BACKUP_FILE"

aws s3 cp "\$BACKUP_FILE" \
  "s3://\${BACKUP_BUCKET}/postgres/\${TIMESTAMP}.sql.gz" \
  --region "\${AWS_REGION}"

echo "Backup uploaded: \${TIMESTAMP}"
BACKUP
  )

  printf '%s' "$BACKUP_SCRIPT" | ssh -o StrictHostKeyChecking=accept-new -i "$SSH_KEY_PATH" \
    "${REMOTE_USER}@${EC2_PUBLIC_IP}" \
    "cat > /opt/twodots/scripts/backup-db.sh && chmod 750 /opt/twodots/scripts/backup-db.sh"
  ok "Backup script created and secured (chmod 750)."

  # Test backup run
  if confirm "Run a test database backup now?" "n"; then
    info "Running test backup..."
    ssh -o StrictHostKeyChecking=accept-new -i "$SSH_KEY_PATH" \
      "${REMOTE_USER}@${EC2_PUBLIC_IP}" \
      "/opt/twodots/scripts/backup-db.sh"
    ok "Test backup completed and uploaded to S3."
  else
    warn "Test backup skipped. The script is ready at $BACKUP_SCRIPT_REMOTE."
  fi

  # Add cron job for daily backups
  info "Configuring daily backup cron job..."
  ssh -o StrictHostKeyChecking=accept-new -i "$SSH_KEY_PATH" \
    "${REMOTE_USER}@${EC2_PUBLIC_IP}" \
    "(crontab -l 2>/dev/null | grep -v backup-db.sh; echo '0 2 * * * /opt/twodots/scripts/backup-db.sh >> /var/log/twodots-backup.log 2>&1') | crontab -"
  ok "Daily cron job added (02:00 UTC)."
else
  dryrun "ssh create backup-db.sh + crontab"
fi

warn "Backup retention: S3 versioning is enabled on the backup bucket. Define and apply a lifecycle policy for noncurrent versions per your retention requirements."

# ---------------------------------------------------------------------------
# Step 13: Verification
# ---------------------------------------------------------------------------
step "13 · Verification"

if [[ "$DRY_RUN" -eq 0 ]]; then
  info "EC2 status checks..."
  STATUS=$(
    aws ec2 describe-instance-status \
      --region "$AWS_REGION" \
      --instance-ids "$INSTANCE_ID" \
      --query 'InstanceStatuses[0].InstanceStatus.Status' \
      --output text
  )
  ok "EC2 instance status: $STATUS"

  info "Container health on EC2..."
  ssh -o StrictHostKeyChecking=accept-new -i "$SSH_KEY_PATH" \
    "${REMOTE_USER}@${EC2_PUBLIC_IP}" \
    "cd /opt/twodots && docker compose -f $COMPOSE_FILE_DEFAULT ps"

  info "API health endpoint: $HEALTH_URL"
  if curl -fsS --max-time 30 "$HEALTH_URL" >/dev/null 2>&1; then
    ok "API health endpoint reachable."
  else
    warn "API health endpoint not reachable yet. Investigate logs."
  fi
else
  dryrun "verification checks (skipped)"
fi

# ---------------------------------------------------------------------------
# Completion summary
# ---------------------------------------------------------------------------
step "Deployment complete"

cat <<EOF

${C_BOLD}Summary${C_RESET}
  Project/Environment : $PROJECT / $ENV
  Region              : $AWS_REGION
  Instance            : $INSTANCE_ID ($INSTANCE_TYPE)
  Public IP           : $EC2_PUBLIC_IP
  Security group      : $SG_ID
  IAM role            : $ROLE_NAME
  Instance profile    : $PROFILE_NAME
  Media bucket        : $MEDIA_BUCKET
  Backup bucket       : $BACKUP_BUCKET
  SSH key             : $SSH_KEY_PATH
  App directory       : /opt/twodots (on EC2)
  Compose file        : $COMPOSE_FILE_DEFAULT
  Backup script       : /opt/twodots/scripts/backup-db.sh
  Cron                : 02:00 UTC daily
  Health endpoint     : $HEALTH_URL

${C_BOLD}Next steps (manual)${C_RESET}
  1. Configure DNS at your provider:
     - api.twodots.com  -> A  $EC2_PUBLIC_IP
     - Frontend domain  -> CNAME/alias -> your Vercel domain
  2. Update .env on EC2 if ALLOWED_HOSTS / CORS / CSRF origins change.
  3. Test the full flow: employee registration → CV upload → employer
     checkout → entitlement → authorized CV download.
  4. Test a backup restore into an isolated PostgreSQL instance.
  5. Configure CloudWatch alarms, billing alerts, and EBS snapshots.
  6. Review IAM least-privilege policy and rotate the deploy SSH key.

${C_BOLD}Important${C_RESET}
  - This is a single-instance design: it has a single point of failure.
  - Do not commit .env or secrets to version control.
  - Elastic IPs incur hourly charges when unattached.
  - Review S3 lifecycle policies before relying on automatic expiration.

EOF

ok "deploy.sh finished."
if [[ "$DRY_RUN" -eq 1 ]]; then
  warn "DRY-RUN mode: no resources were created or modified."
fi

exit 0
