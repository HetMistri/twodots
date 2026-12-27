# Twodots AWS Production Infrastructure --- Mumbai (`ap-south-1`)

**Status:** Planning and configuration document\
**Architecture:** Single EC2 instance running Docker Compose, with
private S3 buckets for media and database backups\
**AWS Region:** Asia Pacific (Mumbai) --- `ap-south-1`

This document is a production-oriented revision of the original Twodots
infrastructure plan. It deliberately avoids RDS, ElastiCache, ECS, EKS
and an Application Load Balancer. PostgreSQL, Redis, Django, Celery,
React/Nginx and Caddy run on one EC2 instance using Docker Compose.

> **Important:** These commands provision real AWS resources and may
> incur charges. Review names, CIDRs, instance sizing, retention periods
> and IAM permissions before running them. The examples assume a default
> VPC exists; adapt networking if it does not.

------------------------------------------------------------------------

## 1. Architecture

``` text
                         Users
                           |
                     DNS / Domain
                           |
                      Elastic IP
                           |
                    EC2 (ap-south-1)
                           |
                    Caddy (80 / 443)
                           |
                    Docker networks
       +-------------------+--------------------+
       |          |        |        |            |
     client      api       db     redis        worker
    Nginx      Django   PostgreSQL          Celery/Beat
                  |
           EC2 instance profile
                  |
          Private S3 media bucket

       Backup job on EC2 --------> Private S3 backup bucket
```

### Services

-   **EC2:** One Ubuntu LTS instance running Docker Engine and Docker
    Compose.
-   **Caddy:** Public reverse proxy and automatic HTTPS.
-   **Frontend:** React production build served by Nginx.
-   **Backend:** Django served by Gunicorn.
-   **Database:** PostgreSQL with persistent EBS-backed Docker volume.
-   **Cache/broker:** Redis.
-   **Background jobs:** Celery worker and Celery Beat, if required by
    the application.
-   **Media storage:** Private S3 bucket; Django issues short-lived
    presigned URLs.
-   **Backups:** Separate private S3 bucket for database backups.
-   **Access:** EC2 instance profile; use Systems Manager Session
    Manager where possible.
-   **Deployment:** GitHub Actions deploying a pinned commit to EC2.

This is a single-instance design and therefore has a single point of
failure. It is appropriate only while the business accepts that
availability limitation and has tested recovery procedures.

------------------------------------------------------------------------

## 2. Prerequisites

### 2.1 Local tools

Install AWS CLI v2 and configure credentials for an IAM identity used
for infrastructure provisioning. Do not use root-account access keys.

On Arch Linux:

``` bash
sudo pacman -S aws-cli
aws --version
```

Configure a named profile:

``` bash
aws configure --profile twodots-setup

export AWS_PROFILE=twodots-setup
export AWS_REGION=ap-south-1
export AWS_DEFAULT_REGION="$AWS_REGION"

export AWS_ACCOUNT_ID=$(
  aws sts get-caller-identity --query Account --output text
)
```

Verify the identity and region:

``` bash
aws sts get-caller-identity
aws configure get region
```

### 2.2 Project variables

Choose globally unique S3 bucket names. S3 bucket names are global
across AWS accounts and regions.

``` bash
export PROJECT=twodots
export ENV=prod
export AWS_REGION=ap-south-1

export MEDIA_BUCKET=twodots-prod-media-REPLACE_WITH_UNIQUE_SUFFIX
export BACKUP_BUCKET=twodots-prod-backups-REPLACE_WITH_UNIQUE_SUFFIX

export INSTANCE_NAME="${PROJECT}-${ENV}-app"
export ROLE_NAME="${PROJECT}-${ENV}-ec2-role"
export PROFILE_NAME="${PROJECT}-${ENV}-ec2-profile"
export SG_NAME="${PROJECT}-${ENV}-sg"
```

Do not put literal placeholder names into production commands. Replace
the suffix with a unique value and keep the final names consistent in
IAM policies and application configuration.

------------------------------------------------------------------------

## 3. S3 Media Bucket

The media bucket stores private user uploads such as CVs. It must not be
publicly accessible.

### 3.1 Create the bucket

For `ap-south-1`, provide the region location constraint:

``` bash
aws s3api create-bucket \
  --bucket "$MEDIA_BUCKET" \
  --region "$AWS_REGION" \
  --create-bucket-configuration LocationConstraint="$AWS_REGION"
```

### 3.2 Block all public access

``` bash
aws s3api put-public-access-block \
  --bucket "$MEDIA_BUCKET" \
  --public-access-block-configuration \
  'BlockPublicAcls=true,IgnorePublicAcls=true,BlockPublicPolicy=true,RestrictPublicBuckets=true'
```

### 3.3 Disable ACL-based ownership

``` bash
aws s3api put-bucket-ownership-controls \
  --bucket "$MEDIA_BUCKET" \
  --ownership-controls 'Rules=[{ObjectOwnership=BucketOwnerEnforced}]'
```

### 3.4 Enable versioning

``` bash
aws s3api put-bucket-versioning \
  --bucket "$MEDIA_BUCKET" \
  --versioning-configuration Status=Enabled
```

### 3.5 Enable default encryption

SSE-S3 does not require `BucketKeyEnabled`; that setting is for SSE-KMS.

``` bash
cat > /tmp/media-encryption.json <<'EOF'
{
  "Rules": [
    {
      "ApplyServerSideEncryptionByDefault": {
        "SSEAlgorithm": "AES256"
      }
    }
  ]
}
EOF

aws s3api put-bucket-encryption \
  --bucket "$MEDIA_BUCKET" \
  --server-side-encryption-configuration file:///tmp/media-encryption.json
```

### 3.6 Configure CORS

Use the exact browser origins that upload directly to S3. Do not leave
example domains in production.

``` bash
cat > /tmp/media-cors.json <<'EOF'
{
  "CORSRules": [
    {
      "AllowedOrigins": [
        "https://twodots.com",
        "https://www.twodots.com"
      ],
      "AllowedMethods": ["GET", "PUT", "HEAD"],
      "AllowedHeaders": ["*"],
      "ExposeHeaders": ["ETag"],
      "MaxAgeSeconds": 3000
    }
  ]
}
EOF

aws s3api put-bucket-cors \
  --bucket "$MEDIA_BUCKET" \
  --cors-configuration file:///tmp/media-cors.json
```

If the frontend is hosted on Vercel, add its actual production origin.
Avoid wildcard origins for production.

### 3.7 Lifecycle policy

Start conservatively. Do not transition CV versions to Glacier until
restore requirements, access patterns and retrieval delays have been
agreed.

The following example aborts incomplete multipart uploads after seven
days and expires noncurrent versions after 180 days. Change the
retention period to match legal, business and recovery requirements.

``` bash
cat > /tmp/media-lifecycle.json <<'EOF'
{
  "Rules": [
    {
      "ID": "abort-incomplete-multipart",
      "Status": "Enabled",
      "Filter": {"Prefix": ""},
      "AbortIncompleteMultipartUpload": {
        "DaysAfterInitiation": 7
      }
    },
    {
      "ID": "expire-noncurrent-versions",
      "Status": "Enabled",
      "Filter": {"Prefix": ""},
      "NoncurrentVersionExpiration": {
        "NoncurrentDays": 180
      }
    }
  ]
}
EOF

aws s3api put-bucket-lifecycle-configuration \
  --bucket "$MEDIA_BUCKET" \
  --lifecycle-configuration file:///tmp/media-lifecycle.json
```

Lifecycle expiration is permanent for the affected object versions.
Confirm the retention policy before applying it.

------------------------------------------------------------------------

## 4. S3 Backup Bucket

Use a separate bucket for database backups. This isolates media access
from backup access and allows different retention policies.

### 4.1 Create and secure the bucket

``` bash
aws s3api create-bucket \
  --bucket "$BACKUP_BUCKET" \
  --region "$AWS_REGION" \
  --create-bucket-configuration LocationConstraint="$AWS_REGION"

aws s3api put-public-access-block \
  --bucket "$BACKUP_BUCKET" \
  --public-access-block-configuration \
  'BlockPublicAcls=true,IgnorePublicAcls=true,BlockPublicPolicy=true,RestrictPublicBuckets=true'

aws s3api put-bucket-ownership-controls \
  --bucket "$BACKUP_BUCKET" \
  --ownership-controls 'Rules=[{ObjectOwnership=BucketOwnerEnforced}]'

aws s3api put-bucket-versioning \
  --bucket "$BACKUP_BUCKET" \
  --versioning-configuration Status=Enabled

aws s3api put-bucket-encryption \
  --bucket "$BACKUP_BUCKET" \
  --server-side-encryption-configuration '{
    "Rules": [{
      "ApplyServerSideEncryptionByDefault": {
        "SSEAlgorithm": "AES256"
      }
    }]
  }'
```

Consider enabling S3 Object Lock only if you have a defined immutability
and retention requirement. Object Lock must be enabled at bucket
creation and requires deliberate retention configuration; it is not a
casual toggle.

### 4.2 Backup lifecycle

Example: retain noncurrent backup versions for 365 days. Define
current-version expiration separately only after deciding the required
backup retention.

``` bash
cat > /tmp/backup-lifecycle.json <<'EOF'
{
  "Rules": [
    {
      "ID": "abort-incomplete-multipart",
      "Status": "Enabled",
      "Filter": {"Prefix": ""},
      "AbortIncompleteMultipartUpload": {
        "DaysAfterInitiation": 7
      }
    },
    {
      "ID": "expire-noncurrent-backup-versions",
      "Status": "Enabled",
      "Filter": {"Prefix": ""},
      "NoncurrentVersionExpiration": {
        "NoncurrentDays": 365
      }
    }
  ]
}
EOF

aws s3api put-bucket-lifecycle-configuration \
  --bucket "$BACKUP_BUCKET" \
  --lifecycle-configuration file:///tmp/backup-lifecycle.json
```

A lifecycle policy is not a substitute for a documented backup-retention
and restore plan.

------------------------------------------------------------------------

## 5. IAM Role and EC2 Instance Profile

Do not create static AWS access keys for the application. EC2 should
obtain temporary credentials through its instance profile.

Use separate permissions for media and backups. The following is a
starting policy; refine prefixes and actions to match the application.

### 5.1 EC2 trust policy

``` bash
cat > /tmp/trust-ec2.json <<'EOF'
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Principal": {"Service": "ec2.amazonaws.com"},
      "Action": "sts:AssumeRole"
    }
  ]
}
EOF

aws iam create-role \
  --role-name "$ROLE_NAME" \
  --assume-role-policy-document file:///tmp/trust-ec2.json
```

If the role already exists, inspect and update it rather than blindly
rerunning `create-role`.

### 5.2 S3 policy

``` bash
cat > /tmp/ec2-s3-policy.json <<EOF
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
      "Action": [
        "s3:GetObject",
        "s3:PutObject"
      ],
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

aws iam put-role-policy \
  --role-name "$ROLE_NAME" \
  --policy-name "${PROJECT}-${ENV}-s3-policy" \
  --policy-document file:///tmp/ec2-s3-policy.json
```

Add `s3:DeleteObject` only if the application has a legitimate deletion
workflow. Add `s3:AbortMultipartUpload` if the application uses
multipart uploads. If listing is not required, remove `ListBucket`.

For production hardening, consider separate roles or narrowly scoped
credentials for backup operations. Do not grant the application
unnecessary access to backup objects.

### 5.3 Systems Manager permissions

Attach the AWS-managed `AmazonSSMManagedInstanceCore` policy so the
instance can register with Systems Manager:

``` bash
aws iam attach-role-policy \
  --role-name "$ROLE_NAME" \
  --policy-arn arn:aws:iam::aws:policy/AmazonSSMManagedInstanceCore
```

### 5.4 Create the instance profile

``` bash
aws iam create-instance-profile \
  --instance-profile-name "$PROFILE_NAME"

aws iam add-role-to-instance-profile \
  --instance-profile-name "$PROFILE_NAME" \
  --role-name "$ROLE_NAME"
```

IAM changes can take time to propagate. Verify the instance profile
exists before launching EC2.

------------------------------------------------------------------------

## 6. EC2 Networking and Security Group

This plan assumes a default VPC exists. For a more controlled production
environment, create a dedicated VPC and subnet design before deployment.

### 6.1 Find the default VPC

``` bash
export VPC_ID=$(
  aws ec2 describe-vpcs \
    --filters Name=isDefault,Values=true \
    --query 'Vpcs[0].VpcId' \
    --output text
)

if [ -z "$VPC_ID" ] || [ "$VPC_ID" = "None" ]; then
  echo "Default VPC not found. Create or select a VPC first."
  exit 1
fi
```

### 6.2 Create the security group

``` bash
export SG_ID=$(
  aws ec2 create-security-group \
    --group-name "$SG_NAME" \
    --description "Twodots production application" \
    --vpc-id "$VPC_ID" \
    --query GroupId \
    --output text
)

echo "Security group: $SG_ID"
```

### 6.3 Add inbound rules

Public ingress should be limited to HTTP and HTTPS:

``` bash
aws ec2 authorize-security-group-ingress \
  --group-id "$SG_ID" \
  --protocol tcp \
  --port 80 \
  --cidr 0.0.0.0/0

aws ec2 authorize-security-group-ingress \
  --group-id "$SG_ID" \
  --protocol tcp \
  --port 443 \
  --cidr 0.0.0.0/0
```

Do not expose PostgreSQL (5432), Redis (6379), Django/Gunicorn (8000),
Celery or internal Nginx ports publicly.

Prefer Systems Manager Session Manager for administration. If SSH is
temporarily required, restrict port 22 to a trusted fixed IP using
`/32`, and remove the rule when no longer needed. Never use `0.0.0.0/0`
for SSH.

The security group is stateful; response traffic for allowed connections
is automatically permitted.

------------------------------------------------------------------------

## 7. EC2 Instance

### 7.1 Instance sizing

Start with a workload-tested size, not an assumption that swap makes a
small instance adequate.

  Instance        RAM Guidance
  ----------- ------- ----------------------------------------
  t3.small      2 GiB Too constrained for the full stack
  t3.medium     4 GiB Initial minimum; monitor closely
  t3.large      8 GiB More headroom for database and workers

A `t3.medium` is a starting point, not a guarantee. CV processing,
concurrent requests, database activity and Celery workloads can require
more memory or CPU. Monitor CPU credit balance and burst behavior for
T-family instances.

Consider a compute or general-purpose instance family based on measured
workload. Check current `ap-south-1` availability and pricing before
selecting an instance type.

### 7.2 Find an Ubuntu LTS AMI in Mumbai

This query finds the latest Canonical Ubuntu 24.04 LTS amd64 image
published in the region:

``` bash
export AMI_ID=$(
  aws ec2 describe-images \
    --region "$AWS_REGION" \
    --owners 099720109477 \
    --filters \
      "Name=name,Values=ubuntu/images/hvm-ssd-gp3/ubuntu-noble-24.04-amd64-server-*" \
      "Name=state,Values=available" \
    --query 'Images | sort_by(@, &CreationDate) | [-1].ImageId' \
    --output text
)

echo "AMI: $AMI_ID"
```

Verify the returned AMI, architecture, owner and root device before
launch. AMI naming can change; do not rely on an unverified ID copied
from another region.

### 7.3 EBS configuration

Use encrypted gp3 storage. Size the volume based on database growth,
Docker images, logs and operational headroom.

Example root volume:

``` bash
--block-device-mappings \
  '[{
    "DeviceName":"/dev/sda1",
    "Ebs":{
      "VolumeSize":40,
      "VolumeType":"gp3",
      "Encrypted":true,
      "DeleteOnTermination":false
    }
  }]'
```

Confirm the AMI's actual root device name before using `/dev/sda1`.
`DeleteOnTermination=false` reduces accidental loss of the root volume
when an instance is terminated, but it does not replace backups or
snapshots.

### 7.4 User data: Docker installation

Save as `/tmp/userdata.sh`:

``` bash
#!/bin/bash
set -Eeuo pipefail

exec > >(tee -a /var/log/twodots-userdata.log) 2>&1

# Install Docker Engine and Compose plugin.
apt-get update
apt-get install -y ca-certificates curl

install -m 0755 -d /etc/apt/keyrings
curl -fsSL https://download.docker.com/linux/ubuntu/gpg \
  -o /etc/apt/keyrings/docker.asc
chmod a+r /etc/apt/keyrings/docker.asc

. /etc/os-release

echo \
  "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.asc] https://download.docker.com/linux/ubuntu ${VERSION_CODENAME} stable" \
  > /etc/apt/sources.list.d/docker.list

apt-get update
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

# Optional 2 GiB swap. Do not treat swap as a replacement for RAM.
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
```

Check cloud-init output after launch:

``` bash
sudo tail -n 200 /var/log/cloud-init-output.log
sudo tail -n 200 /var/log/twodots-userdata.log
```

Do not assume user data completed successfully just because the instance
is running.

### 7.5 Launch the instance

Create or select an SSH key pair only if SSH access is required. With
Session Manager, a key pair is not necessary for routine administration.

``` bash
aws ec2 run-instances \
  --region "$AWS_REGION" \
  --image-id "$AMI_ID" \
  --instance-type t3.medium \
  --iam-instance-profile "Name=$PROFILE_NAME" \
  --security-group-ids "$SG_ID" \
  --block-device-mappings \
    '[{"DeviceName":"/dev/sda1","Ebs":{"VolumeSize":40,"VolumeType":"gp3","Encrypted":true,"DeleteOnTermination":false}}]' \
  --metadata-options \
    "HttpEndpoint=enabled,HttpTokens=required,HttpPutResponseHopLimit=1" \
  --user-data file:///tmp/userdata.sh \
  --tag-specifications \
    "ResourceType=instance,Tags=[{Key=Name,Value=$INSTANCE_NAME},{Key=Project,Value=$PROJECT},{Key=Environment,Value=$ENV}]"
```

Capture the returned instance ID and wait for instance status checks:

``` bash
export INSTANCE_ID=i-REPLACE_WITH_INSTANCE_ID

aws ec2 wait instance-status-ok \
  --region "$AWS_REGION" \
  --instance-ids "$INSTANCE_ID"
```

------------------------------------------------------------------------

## 8. Elastic IP and DNS

Allocate a static public IPv4 address:

``` bash
export EIP_ALLOC=$(
  aws ec2 allocate-address \
    --region "$AWS_REGION" \
    --domain vpc \
    --query AllocationId \
    --output text
)

aws ec2 associate-address \
  --region "$AWS_REGION" \
  --instance-id "$INSTANCE_ID" \
  --allocation-id "$EIP_ALLOC"
```

Retrieve the public IP:

``` bash
export EC2_PUBLIC_IP=$(
  aws ec2 describe-addresses \
    --region "$AWS_REGION" \
    --allocation-ids "$EIP_ALLOC" \
    --query 'Addresses[0].PublicIp' \
    --output text
)

echo "$EC2_PUBLIC_IP"
```

Create DNS records at your DNS provider:

  -----------------------------------------------------------------------
  Record                  Type                    Value
  ----------------------- ----------------------- -----------------------
  `twodots.com`           A                       EC2 Elastic IP, if
                                                  frontend is on EC2

  `www.twodots.com`       CNAME or A              Root domain, according
                                                  to DNS provider

  `api.twodots.com`       A                       EC2 Elastic IP
  -----------------------------------------------------------------------

An Elastic IP is not free merely because it is attached to a running
instance. Include public IPv4 charges in the budget.

------------------------------------------------------------------------

## 9. Deploy the Application

Connect through Systems Manager Session Manager where possible. If using
SSH, use a restricted source IP and verify the host key.

``` bash
sudo install -d -o ubuntu -g ubuntu /opt/twodots
cd /opt/twodots
```

Clone the repository using a read-only deploy key or another controlled
GitHub authentication method:

``` bash
git clone YOUR_PRIVATE_REPOSITORY_URL .
```

Prepare production configuration:

``` bash
cp .env.example .env
chmod 600 .env
```

Populate production secrets securely. Do not commit `.env`, print
secrets in CI logs, or bake secrets into container images.

Deploy using the production Compose file:

``` bash
docker compose -f docker-compose.prod.yml config
docker compose -f docker-compose.prod.yml pull
docker compose -f docker-compose.prod.yml up -d
```

The actual release process should use a pinned commit or immutable image
tag rather than deploying an uncontrolled moving branch.

### 9.1 Compose requirements

The production Compose file should:

-   Persist PostgreSQL data in a named volume or dedicated EBS-backed
    path.
-   Persist Caddy certificate data and configuration.
-   Keep PostgreSQL and Redis off public host ports.
-   Avoid publishing Django's internal port publicly.
-   Expose only Caddy on host ports 80 and 443.
-   Use restart policies and health checks.
-   Configure Docker log rotation.
-   Use non-root container users where supported.
-   Avoid embedding secrets in the Compose file.
-   Use pinned image versions.
-   Define health-based dependencies where appropriate.

Example volume declarations:

``` yaml
volumes:
  postgres_data:
  caddy_data:
  caddy_config:
```

A named Docker volume on the EC2 root EBS volume is persistent across
container replacement, but it is not independent of that EBS volume. For
stronger separation, mount a dedicated encrypted EBS data volume for
PostgreSQL and bind-mount its filesystem into the database container.

------------------------------------------------------------------------

## 10. Caddy and HTTPS

If Caddy runs inside Compose, use Docker service names, not `localhost`,
to reach other containers.

Example `Caddyfile` when the frontend is on EC2:

``` caddyfile
twodots.com {
    reverse_proxy client:80
}

www.twodots.com {
    redir https://twodots.com{uri} permanent
}

api.twodots.com {
    reverse_proxy api:8000
}
```

Example Caddy service:

``` yaml
services:
  caddy:
    image: caddy:2
    restart: unless-stopped
    ports:
      - "80:80"
      - "443:443"
      - "443:443/udp"
    volumes:
      - ./Caddyfile:/etc/caddy/Caddyfile:ro
      - caddy_data:/data
      - caddy_config:/config
    depends_on:
      - client
      - api
```

Ensure the `client` and `api` services are reachable on the same Docker
network as Caddy. Persist `/data` so certificate state survives
container recreation.

If React is hosted on Vercel, remove the frontend route from Caddy and
point the frontend DNS records to Vercel. Keep `api.twodots.com` routed
to EC2.

Django production settings must correctly configure:

-   `ALLOWED_HOSTS`
-   `CSRF_TRUSTED_ORIGINS`
-   CORS allowed origins, if cross-origin browser requests are used
-   Secure session and CSRF cookies
-   HTTPS redirect behavior
-   `SECURE_PROXY_SSL_HEADER` when correctly configured behind Caddy

S3 CORS, Django CORS and Django CSRF trusted origins are separate
controls.

------------------------------------------------------------------------

## 11. CI/CD with GitHub Actions

SSH-based deployment is acceptable for this single-instance
architecture. ECR and ECS are not prerequisites.

Recommended pipeline:

1.  Trigger only from a protected production branch or approved release.
2.  Run linting, tests and security checks.
3.  Prevent concurrent production deployments using GitHub Actions
    concurrency.
4.  Connect to EC2 using a controlled deployment identity.
5.  Fetch the exact approved commit or immutable image tag.
6.  Build or pull images.
7.  Run database migrations once as a controlled step.
8.  Deploy services.
9.  Run health checks.
10. Report success or failure and execute the documented recovery
    procedure.

GitHub secrets or environment variables may include:

-   `EC2_HOST`
-   `EC2_USER`, if SSH is used
-   `EC2_SSH_KEY`, if SSH is used
-   Any required deployment configuration

Verify the EC2 SSH host key using a trusted, pre-established
`known_hosts` entry. Do not disable host-key checking.

Do not store AWS long-lived access keys on EC2 or in GitHub merely to
make deployment work. Prefer GitHub OIDC for AWS access if the workflow
needs to call AWS APIs. For SSH deployment, use a dedicated, restricted
deployment credential and rotate it appropriately.

Keep the previous known-good release available. Database migrations must
be designed with rollback compatibility in mind; rolling back
application code does not automatically roll back a database schema
safely.

------------------------------------------------------------------------

## 12. Database Backups and Recovery

### 12.1 Backup script

The following is a starting example. Confirm the Compose service name,
database name and authentication method against the actual production
configuration.

Save as `/opt/twodots/scripts/backup-db.sh`:

``` bash
#!/usr/bin/env bash
set -Eeuo pipefail

PROJECT_DIR="/opt/twodots"
COMPOSE_FILE="docker-compose.prod.yml"
BACKUP_BUCKET="REPLACE_WITH_BACKUP_BUCKET_NAME"
TIMESTAMP="$(date -u +%Y-%m-%dT%H-%M-%SZ)"
BACKUP_FILE="/tmp/twodots-${TIMESTAMP}.sql.gz"

cleanup() {
  rm -f "$BACKUP_FILE"
}
trap cleanup EXIT

cd "$PROJECT_DIR"

docker compose -f "$COMPOSE_FILE" exec -T db \
  pg_dump -U twodots -d twodots \
  | gzip > "$BACKUP_FILE"

test -s "$BACKUP_FILE"
gzip -t "$BACKUP_FILE"

aws s3 cp "$BACKUP_FILE" \
  "s3://${BACKUP_BUCKET}/postgres/${TIMESTAMP}.sql.gz" \
  --region ap-south-1

echo "Backup uploaded: ${TIMESTAMP}"
```

Secure the script and ensure it does not contain database passwords.
Prefer `.pgpass`, a protected secret file or another secure
authentication method if password authentication is required.

``` bash
sudo chmod 750 /opt/twodots/scripts/backup-db.sh
```

### 12.2 Schedule daily backups

Example cron entry:

``` cron
0 2 * * * /opt/twodots/scripts/backup-db.sh >> /var/log/twodots-backup.log 2>&1
```

Use UTC or explicitly document the server timezone. Configure alerts for
failed backups; a log file alone is not monitoring.

### 12.3 Recovery requirements

-   Regularly restore a backup into an isolated PostgreSQL instance.
-   Verify schema, expected records and application compatibility.
-   Document the restore procedure and credentials.
-   Define recovery point objective (RPO) and recovery time objective
    (RTO).
-   Consider PostgreSQL WAL archiving or more frequent backups if losing
    up to 24 hours of transactions is unacceptable.
-   Take automated EBS snapshots and test recovery from them.
-   Keep backup access separate from application media access.

S3 versioning does not replace database backups. EBS snapshots do not
replace logical database backups.

------------------------------------------------------------------------

## 13. Monitoring, Logging and Security

Minimum operational controls:

  Area          Requirement
  ------------- -------------------------------------------------
  EC2           CloudWatch CPU and status-check alarms
  Memory        CloudWatch Agent or equivalent
  Disk          Monitor filesystem usage and inode exhaustion
  Docker        Configure container log rotation
  Application   Centralized or durable application logs
  Database      Monitor storage, connections and backup health
  Backups       Alert on failed or missing backups
  Security      IMDSv2 required; least-privilege IAM
  Access        Systems Manager Session Manager
  Secrets       Parameter Store SecureString or Secrets Manager
  Recovery      Tested restore and instance-recovery procedure
  Cost          AWS Budget and billing alerts

Docker's default `json-file` logging can consume disk indefinitely if
not bounded. Configure `max-size` and `max-file`, or use a suitable
logging driver.

Do not expose Docker's remote API. Treat membership in the Docker group
as root-equivalent access.

------------------------------------------------------------------------

## 14. Cost Planning

Costs vary by instance family, purchase option, storage, data transfer,
public IPv4 usage and current regional pricing. Verify all figures in
the AWS Pricing Calculator for `ap-south-1`.

Budget for:

  -----------------------------------------------------------------------
  Component                           Cost behavior
  ----------------------------------- -----------------------------------
  EC2                                 Instance-hours; varies by type and
                                      purchase option

  EBS gp3                             Provisioned storage and any
                                      additional provisioned performance

  Public IPv4 / Elastic IP            Hourly public IPv4 charge

  S3 media                            Storage, requests and data transfer

  S3 backups                          Storage, requests and retention

  EBS snapshots                       Incremental snapshot storage

  Data transfer                       Internet egress and applicable
                                      transfer charges

  Domain                              Registrar-dependent annual fee

  Monitoring                          CloudWatch metrics, logs, alarms
                                      and ingestion
  -----------------------------------------------------------------------

Do not treat the original `$20–30/month` estimate as a reliable Mumbai
production budget. A 4 GiB or 8 GiB EC2 instance, public IPv4, EBS,
backups and traffic can push the total higher. Calculate using the exact
instance type and expected storage/traffic before provisioning.

------------------------------------------------------------------------

## 15. Verification Checklist

### AWS and networking

-   [ ] AWS CLI identity and region verified (`ap-south-1`)
-   [ ] S3 media bucket created in Mumbai
-   [ ] S3 backup bucket created in Mumbai
-   [ ] Public access blocked on both buckets
-   [ ] Bucket ownership controls set to `BucketOwnerEnforced`
-   [ ] Versioning enabled
-   [ ] Default encryption enabled
-   [ ] CORS contains only actual frontend origins
-   [ ] Lifecycle retention reviewed and approved
-   [ ] IAM role and instance profile created
-   [ ] S3 permissions scoped to required resources
-   [ ] SSM permissions attached
-   [ ] Security group exposes only required public ports
-   [ ] No public PostgreSQL, Redis or Django ports
-   [ ] IMDSv2 required
-   [ ] EBS encryption enabled
-   [ ] Elastic IP allocated and associated
-   [ ] DNS records point to the correct destination

### EC2 and Docker

-   [ ] EC2 status checks pass
-   [ ] Cloud-init completed successfully
-   [ ] Docker Engine installed and running
-   [ ] Docker Compose plugin installed
-   [ ] AWS CLI available for backup jobs
-   [ ] Swap configured only as an emergency buffer, if used
-   [ ] Application directory permissions reviewed
-   [ ] PostgreSQL data persisted on EBS
-   [ ] Caddy data/config persisted
-   [ ] Container restart policies configured
-   [ ] Health checks configured
-   [ ] Docker log rotation configured
-   [ ] No unnecessary host ports published

### Application and operations

-   [ ] Production environment secrets configured securely
-   [ ] Django production settings reviewed
-   [ ] Caddy routes to Compose service names
-   [ ] HTTPS certificate issued and survives container recreation
-   [ ] GitHub Actions deployment works
-   [ ] Concurrent deployments prevented
-   [ ] Migrations run once in a controlled deployment step
-   [ ] Deployment health checks pass
-   [ ] Rollback/recovery procedure documented
-   [ ] Database backup uploads successfully
-   [ ] Backup restore tested
-   [ ] EBS snapshot policy configured
-   [ ] Monitoring and alerts configured
-   [ ] Budget alerts configured
-   [ ] End-to-end flow tested: employee registration → CV upload →
    employer checkout → entitlement verification → authorized CV
    download

------------------------------------------------------------------------

## 16. Decisions to Confirm Before Provisioning

1.  **Frontend hosting:** React/Nginx on EC2, or React on Vercel with
    Django on EC2? Do not configure both routes accidentally.
2.  **Instance size:** Start with t3.medium only if load testing and
    memory monitoring support it; otherwise select a larger instance.
3.  **Database storage:** Named Docker volume on root EBS, or a
    dedicated encrypted EBS data volume?
4.  **Access:** Systems Manager Session Manager preferred, or restricted
    SSH?
5.  **Backup retention:** How many daily backups must remain
    recoverable, and is 24-hour RPO acceptable?
6.  **Domain:** Confirm actual production domain and frontend origins
    before setting CORS and Caddy.
7.  **Availability:** Confirm that single-instance downtime is
    acceptable for the initial production stage.

**Deployment gate:** Do not run provisioning commands until bucket
names, domain origins, instance sizing, database persistence, IAM
permissions and backup retention have been reviewed and approved.
