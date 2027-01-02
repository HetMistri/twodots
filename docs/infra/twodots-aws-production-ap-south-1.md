# Twodots — AWS Production Infrastructure

**Document:** `docs/INFRASTRUCTURE.md`  
**Project:** Twodots Recruitment & Talent Discovery Platform  
**Status:** Target architecture and controlled provisioning runbook — infrastructure is planned/configured but not provisioned  
**AWS Region:** Asia Pacific (Mumbai), `ap-south-1`  
**Last reconciled:** 2026-12-27  

> **Note:** No AWS resources have been provisioned, no production deployment has been performed, and no restore drill has been executed. This document describes the intended state; all provisioning commands require explicit approval before execution.

---

## 1. Purpose and authority

This document defines the initial AWS production topology, infrastructure security controls, deployment model, backup strategy, operational requirements, and provisioning sequence for Twodots.

It is an infrastructure plan. It is not evidence that resources have been provisioned, that the application is production-ready, or that a recovery procedure has been tested.

Use the other project documents for their respective areas:

| Document | Authority |
|---|---|
| `docs/PROJECT.md` | Product definition, roles, workflows, and scope |
| `docs/BUSINESS_RULES.md` | Business invariants and edge cases |
| `docs/ARCHITECTURE.md` | Application architecture, API boundaries, data ownership, and security design |
| `docs/IMPLEMENTATION_PLAN.md` | Delivery phases, acceptance criteria, and implementation evidence |
| `docs/OPEN_QUESTIONS.md` | Decisions not yet approved |
| `docs/RAZORPAY.md` | Razorpay integration and operational details |
| `docs/` deployment/runbook documents | Environment-specific deployment and operations |

If this document conflicts with an approved architecture or product decision, stop and record the conflict. Do not silently provision infrastructure based on a stale diagram or copied command.

### 1.1 Status vocabulary

Use these terms precisely:

- **Target:** intended design, not necessarily provisioned.
- **Configured:** settings or resources have been created, but may not be fully verified.
- **Verified:** an explicit check has passed and evidence is recorded.
- **Tested:** behavior has been exercised, including relevant failure paths.
- **Production-ready:** required security, operational, recovery, and application gates have passed.

A checked box is not proof by itself. Record the date, environment, operator, command or test, and result in the deployment record.

---

## 2. Approved deployment baseline

The initial production architecture is intentionally small:

- AWS region: Mumbai (`ap-south-1`).
- One EC2 instance runs Docker Compose.
- Django/Gunicorn, PostgreSQL, Redis, and required Celery services run on that instance.
- Caddy is the public reverse proxy and TLS endpoint for the API.
- S3 stores private user-uploaded media such as CVs.
- A separate private S3 bucket stores database backups.
- EC2 accesses AWS services through an attached IAM instance profile.
- Systems Manager Session Manager is the preferred administrative access path.
- GitHub Actions deploys an approved, pinned release to EC2.
- The React SPA is planned for Vercel after the client-approved design and frontend implementation are ready. The API remains on EC2.

**Do not introduce these services as part of this baseline:** RDS, ElastiCache, ECS/Fargate, EKS, Application Load Balancer (ALB), or an ECR-to-ECS deployment path. They require an explicit architecture decision and updates to the architecture, implementation, cost, and operations documents.

### 2.1 Frontend hosting decision

The current target is:

- React SPA: Vercel.
- API: `api.twodots.careers`, routed to the EC2 Elastic IP and Caddy.
- Vercel `/api/*` rewrite/proxy: if retained as the frontend integration pattern, its destination must be the EC2 API origin—not an ALB.

The frontend is implemented at `client/src/` (React 19.3, TypeScript, Vite, React Router v7, TanStack Query). The Vercel config rewrites `/api/*` to `https://api.twodots.careers/api/:path*` with SPA fallback to `/index.html`. The frontend is planned for Vercel; no frontend deployment to EC2 occurs through Caddy.

Do not configure Vercel and an EC2-hosted frontend as competing production origins.

### 2.2 Topology

```text
                         Users
                           |
                    DNS / Vercel SPA
                           |
                 Vercel frontend origin
                           |
                 optional /api/* proxy
                           |
                    api.twodots.careers
                           |
                    EC2 Elastic IP
                           |
                      Caddy :443
                           |
                   Docker Compose network
             +-------------+-------------------+
             |             |          |        |
           Django       PostgreSQL   Redis    Celery
          /Gunicorn                 worker / beat
             |
       EC2 instance profile
          /          \
  Private media S3   Private backup S3
       bucket             bucket

         EC2 EBS volumes
    (PostgreSQL data, logs,
      Caddy state/config)
```

If the Vercel rewrite is not used, the browser calls `api.twodots.careers` directly and Django must be configured for the actual frontend CORS and CSRF origins. These are separate controls; an S3 CORS policy does not configure Django.

### 2.3 Availability limitation

This is a single-instance architecture and has a single point of failure. An EC2 failure, host maintenance, EBS issue, Docker failure, or resource exhaustion can make the application unavailable.

This topology is acceptable only while the business explicitly accepts that limitation and the team has tested database restore and instance recovery. It is not a highly available design.

---

## 3. Architecture responsibilities

| Component | Responsibility | Exposure |
|---|---|---|
| EC2 | Runs the production Compose stack | Public only through required web ports |
| Caddy | TLS termination and API reverse proxy | Public TCP 80/443; UDP 443 optional |
| Django/Gunicorn | Application and API | Internal Docker network only |
| PostgreSQL | Persistent application database | Internal Docker network only |
| Redis | Cache and Celery broker, if used | Internal Docker network only |
| Celery worker/beat | Background processing and scheduled jobs, if required | Internal Docker network only |
| S3 media bucket | Private CV and approved user-upload storage | No public access |
| S3 backup bucket | Database backup objects | No public access |
| EBS | Persistent database and host data | Attached to EC2 |
| IAM instance profile | Temporary AWS credentials for EC2 workloads | No static application access keys |
| Systems Manager | Administrative access and session management | No inbound SSH required |
| CloudWatch | Metrics, logs, alarms, and operational visibility | AWS-managed |
| GitHub Actions | Tests and controlled deployment | Restricted CI identity |

Celery, Celery Beat, Redis, and any ML processing worker must be deployed only if the approved application architecture requires them. Do not add services simply because they appear in an old Compose example.

---

## 4. Provisioning safety and prerequisites

AWS commands create billable resources and may change live infrastructure. Do not run the commands below against an account or environment until the owner has approved the resource names, region, instance size, network, IAM permissions, retention, and expected monthly cost.

### 4.1 Local tools

On Arch Linux:

```bash
sudo pacman -S aws-cli
aws --version
```

Install and use a current AWS CLI v2 release. Use a named IAM identity with only the permissions needed to provision the approved resources. Do not use root-account access keys.

Configure a profile:

```bash
aws configure --profile twodots-setup

export AWS_PROFILE=twodots-setup
export AWS_REGION=ap-south-1
export AWS_DEFAULT_REGION="$AWS_REGION"

aws sts get-caller-identity
aws configure get region
```

The provisioning identity is separate from the EC2 runtime role. Do not copy provisioning credentials to the EC2 instance.

### 4.2 Resource variables

Choose globally unique bucket names. Replace every placeholder before running commands.

```bash
export PROJECT=twodots
export ENV=prod
export AWS_REGION=ap-south-1

export MEDIA_BUCKET="twodots-prod-media-REPLACE_WITH_UNIQUE_SUFFIX"
export BACKUP_BUCKET="twodots-prod-backups-REPLACE_WITH_UNIQUE_SUFFIX"

export INSTANCE_NAME="${PROJECT}-${ENV}-app"
export ROLE_NAME="${PROJECT}-${ENV}-ec2-role"
export PROFILE_NAME="${PROJECT}-${ENV}-ec2-profile"
export SG_NAME="${PROJECT}-${ENV}-sg"
```

Validate variables before provisioning:

```bash
: "${MEDIA_BUCKET:?Set MEDIA_BUCKET}"
: "${BACKUP_BUCKET:?Set BACKUP_BUCKET}"

test "$MEDIA_BUCKET" != "$BACKUP_BUCKET"
test "$AWS_REGION" = "ap-south-1"
```

Keep final names consistent in IAM policies, backup scripts, monitoring, and deployment configuration. Do not commit environment-specific secrets or credentials.

### 4.3 Pre-provisioning checklist

Before creating resources, confirm:

- [ ] AWS account and billing owner are correct.
- [ ] Region is `ap-south-1`.
- [ ] Production domain and DNS ownership are confirmed.
- [ ] Frontend hosting is Vercel; no ALB is part of the target.
- [ ] EC2 instance family/size and EBS capacity are approved.
- [ ] VPC/subnet and public-IP strategy are approved.
- [ ] Media and backup bucket names are unique and approved.
- [ ] IAM access is least-privilege and reviewed.
- [ ] CV/media retention and backup retention are approved.
- [ ] RPO/RTO and acceptable single-instance downtime are documented.
- [ ] Estimated cost has been checked in the AWS Pricing Calculator.

---

## 5. S3 media bucket

The media bucket stores private employee CVs and other explicitly approved user-uploaded files. It must not be publicly accessible.

### 5.1 Create the bucket

For `ap-south-1`, specify the location constraint:

```bash
aws s3api create-bucket \
  --bucket "$MEDIA_BUCKET" \
  --region "$AWS_REGION" \
  --create-bucket-configuration LocationConstraint="$AWS_REGION"
```

### 5.2 Block public access and disable ACLs

```bash
aws s3api put-public-access-block \
  --bucket "$MEDIA_BUCKET" \
  --public-access-block-configuration \
  'BlockPublicAcls=true,IgnorePublicAcls=true,BlockPublicPolicy=true,RestrictPublicBuckets=true'

aws s3api put-bucket-ownership-controls \
  --bucket "$MEDIA_BUCKET" \
  --ownership-controls 'Rules=[{ObjectOwnership=BucketOwnerEnforced}]'
```

Do not use public-read ACLs or public bucket policies.

### 5.3 Enable versioning and encryption

```bash
aws s3api put-bucket-versioning \
  --bucket "$MEDIA_BUCKET" \
  --versioning-configuration Status=Enabled

aws s3api put-bucket-encryption \
  --bucket "$MEDIA_BUCKET" \
  --server-side-encryption-configuration '{
    "Rules": [{
      "ApplyServerSideEncryptionByDefault": {
        "SSEAlgorithm": "AES256"
      }
    }]
  }'
```

SSE-S3 (`AES256`) provides server-side encryption at rest. Use SSE-KMS only if key-management requirements justify the additional configuration, permissions, and cost.

### 5.4 CORS — required for direct browser uploads

The current upload flow is a browser-direct **presigned POST**: Django returns a presigned POST URL and form fields, and the browser POSTs the file to S3. Downloads use a presigned GET opened in a new tab (a top-level navigation, not a CORS fetch). S3 still processes a presigned POST without CORS, but the browser cannot read the response, so the UI fails with `CORS Missing Allow Origin` even though the object was uploaded (S3 returns `204 No Content` on success). Configure CORS for the exact frontend origin(s); do not use wildcard origins in production.

The production deployment uses `https://twodots.careers`. Add any other approved custom or preview origin as an exact entry; preview deployments need their own origin, so do not use `https://*.vercel.app` in production:

```json
{
  "CORSRules": [
    {
      "AllowedOrigins": ["https://twodots.careers"],
      "AllowedMethods": ["POST", "GET", "HEAD"],
      "AllowedHeaders": ["content-type"],
      "ExposeHeaders": ["ETag"],
      "MaxAgeSeconds": 3000
    }
  ]
}
```

`POST` is required by the presigned-upload flow. If an existing policy contains only `PUT`/`GET`/`HEAD`, add `POST` (or replace the policy with the one above). `GET`/`HEAD` cover any browser fetch of a presigned download; `PUT` is not used by the current client and is intentionally omitted — add it only if the upload flow is changed to presigned PUT.

Apply (or re-apply) with the AWS CLI or the AWS Console. The EC2 instance role needs `s3:PutBucketCORS`/`s3:GetBucketCORS` on the media bucket; `deploy.sh` grants those and applies this policy on every provision/branch-tip deploy. For the current production media bucket (`twodots-prod-media-115775806821`), if the CLI run from the EC2 shell returns `AccessDenied`, use the AWS Console (S3 → bucket → Permissions → CORS → Edit) or run the command from an admin credential. Verify with `aws s3api get-bucket-cors --bucket "$MEDIA_BUCKET"` and confirm `POST` is present. A missing policy returns `NoSuchCORSConfiguration`.

Do not use wildcard origins in production. S3 CORS does not authorize an object read; bucket policy, IAM, object privacy, and application authorization remain decisive.

### 5.5 Lifecycle and retention

Do not automatically expire noncurrent CV versions after 180 days unless that period has been approved against the product's CV-version history, account-deletion, legal retention, and audit requirements.

The current business baseline requires the application to preserve historical context and serve only the latest ready generated profile CV to an entitled employer. Uploaded source CVs stay private. S3 versioning supports recovery but does not itself define the application's retention policy.

A conservative initial rule may abort incomplete multipart uploads after seven days:

```json
{
  "Rules": [
    {
      "ID": "abort-incomplete-multipart",
      "Status": "Enabled",
      "Filter": {},
      "AbortIncompleteMultipartUpload": {
        "DaysAfterInitiation": 7
      }
    }
  ]
}
```

Apply lifecycle rules only after review. Expiration is destructive and must not contradict account deletion, CV version retention, or backup requirements.

### 5.6 Object access pattern

- Keep the bucket private.
- Use opaque, non-guessable object keys; do not use candidate names or email addresses in keys.
- Validate uploads in the backend, including size, extension, detected content type, and file safety controls.
- Store object metadata and version references in the application database.
- Authorize every protected download in Django before issuing a short-lived presigned URL.
- Never expose permanent public URLs or raw storage keys in candidate search/preview responses.
- Log the employer, candidate, entitlement/order context, timestamp, and exact CV version for authorized downloads.
- Do not treat a presigned URL as a replacement for entitlement checks. Its expiry should be short enough for the approved use case.

---

## 6. S3 backup bucket

Use a separate bucket for PostgreSQL backups. The application media bucket and backup bucket must have distinct access requirements.

### 6.1 Create and secure the bucket

```bash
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

### 6.2 Backup retention

Define retention from approved RPO/RTO, legal requirements, expected database size, and restore testing. Do not assume that 30 or 90 days is correct without approval.

A lifecycle policy may expire old backup versions only after the retention period has been approved and restore points have been validated. Consider S3 Object Lock only if immutable/WORM retention is an explicit requirement; enabling it has operational consequences.

### 6.3 Backup isolation

The application needs media-object access; it does not need broad read/delete access to database backups. Restrict backup permissions to the backup prefix and required actions.

A single EC2 instance profile is a shared host-level trust boundary. Any process/container that can access instance metadata may potentially obtain the role's credentials. Reduce this risk by:

- requiring IMDSv2 and using a hop limit appropriate to the container network;
- blocking unnecessary container access to instance metadata;
- granting only the actions required by the application and backup process;
- considering a separately controlled backup execution identity if the threat model requires stronger isolation;
- never mounting AWS credentials into containers as static files.

Do not claim that separate IAM policies create process-level isolation when all processes can obtain the same instance-profile credentials.

---

## 7. IAM role and instance profile

EC2 should use temporary credentials from an instance profile. Do not create static AWS access keys for Django, Celery, or backup scripts.

### 7.1 EC2 trust policy

```json
{
  "Version": "2012-10-17",
  "Statement": [{
    "Effect": "Allow",
    "Principal": {"Service": "ec2.amazonaws.com"},
    "Action": "sts:AssumeRole"
  }]
}
```

Create the role only after checking whether it already exists:

```bash
aws iam create-role \
  --role-name "$ROLE_NAME" \
  --assume-role-policy-document file://trust-ec2.json
```

If it already exists, inspect its trust policy and attached/inline policies. Do not blindly recreate or overwrite it.

### 7.2 Example least-privilege S3 policy

This is a starting point, not a final policy. Adjust actions to the actual upload/download implementation. If the application does not list objects or delete objects, do not grant those actions.

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Sid": "MediaObjectAccess",
      "Effect": "Allow",
      "Action": [
        "s3:GetObject",
        "s3:PutObject"
      ],
      "Resource": "arn:aws:s3:::REPLACE_MEDIA_BUCKET/*"
    },
    {
      "Sid": "WriteDatabaseBackups",
      "Effect": "Allow",
      "Action": [
        "s3:PutObject"
      ],
      "Resource": "arn:aws:s3:::REPLACE_BACKUP_BUCKET/postgres/*"
    }
  ]
}
```

If bucket listing is required, add `s3:ListBucket` on the bucket ARN with a prefix condition. If multipart upload is used, add only the multipart actions required by the SDK flow. Add delete permissions only for a documented deletion workflow.

Attach the reviewed policy:

```bash
aws iam put-role-policy \
  --role-name "$ROLE_NAME" \
  --policy-name "${PROJECT}-${ENV}-s3-policy" \
  --policy-document file://ec2-s3-policy.json
```

Do not leave `REPLACE_*` values in the deployed policy.

### 7.3 Systems Manager

Attach the AWS-managed `AmazonSSMManagedInstanceCore` policy so the instance can register with Systems Manager:

```bash
aws iam attach-role-policy \
  --role-name "$ROLE_NAME" \
  --policy-arn arn:aws:iam::aws:policy/AmazonSSMManagedInstanceCore
```

Confirm the instance can register and open a Session Manager session before removing any temporary SSH access.

### 7.4 Create the instance profile

```bash
aws iam create-instance-profile \
  --instance-profile-name "$PROFILE_NAME"

aws iam add-role-to-instance-profile \
  --instance-profile-name "$PROFILE_NAME" \
  --role-name "$ROLE_NAME"
```

If either resource already exists, inspect it and reconcile it rather than blindly rerunning the command. Allow for IAM propagation and verify the profile contains the intended role.

---

## 8. Networking and security group

A default VPC can be used for an initial deployment only after its subnets, route tables, internet gateway, and network ACLs have been inspected. A dedicated VPC may be preferable as the environment matures. Do not assume that a default VPC exists or is correctly configured.

### 8.1 Identify the VPC

```bash
export VPC_ID="$(
  aws ec2 describe-vpcs \
    --region "$AWS_REGION" \
    --filters Name=isDefault,Values=true \
    --query 'Vpcs[0].VpcId' \
    --output text
)"

if [ -z "$VPC_ID" ] || [ "$VPC_ID" = "None" ]; then
  echo "No default VPC found. Select or create an approved VPC first."
  exit 1
fi
```

Inspect subnets and routes before choosing a subnet. The instance needs outbound connectivity for package updates, container image pulls, SSM, and AWS APIs. If outbound access is restricted, design the required VPC endpoints and egress controls explicitly.

### 8.2 Create a security group

```bash
export SG_ID="$(
  aws ec2 create-security-group \
    --group-name "$SG_NAME" \
    --description "Twodots production API host" \
    --vpc-id "$VPC_ID" \
    --query GroupId \
    --output text
)"
```

If the group already exists, retrieve and inspect it rather than creating a duplicate.

### 8.3 Inbound rules

For the API host, public ingress is limited to:

- TCP 80 for HTTP-to-HTTPS redirect and ACME HTTP challenge, if used.
- TCP 443 for HTTPS.
- UDP 443 only if enabling HTTP/3 in Caddy.

```bash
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

Add IPv6 ingress only if the VPC, DNS, host, and application are deliberately configured for IPv6. Do not assume IPv4 rules cover IPv6.

Do not expose PostgreSQL (5432), Redis (6379), Django/Gunicorn (8000), Celery, or internal service ports publicly.

Prefer Session Manager for administration. If SSH is temporarily required, allow TCP 22 only from a trusted fixed IP using `/32`, document the exception, and remove it after Session Manager is verified. Never expose SSH to `0.0.0.0/0`.

Security groups are stateful; response traffic for allowed connections is automatically permitted.

---

## 9. EC2 instance and storage

### 9.1 Instance sizing

Select instance size from measured resource demand, not from a fixed assumption. The stack may include Django, PostgreSQL, Redis, Celery, and CV-processing workloads on one host.

Indicative starting points only:

| Instance size | RAM | Assessment |
|---|---:|---|
| `t3.small` | 2 GiB | Not suitable for the full production stack |
| `t3.medium` | 4 GiB | Possible low-traffic starting point; tight memory headroom |
| `t3.large` | 8 GiB | More practical headroom, still requires measurement |

A T-family instance is burstable. Monitor CPU credit balance and sustained CPU behavior. CV processing and background jobs may require more memory/CPU or separate workers later.

Before launch, verify current instance availability and pricing in `ap-south-1`. Do not describe `t3.medium` as a guaranteed production minimum.

### 9.2 AMI selection

Use a supported Ubuntu LTS image from Canonical in the target region. The following query selects the latest matching Ubuntu 24.04 amd64 image; inspect owner, architecture, creation date, and root-device metadata before using it:

```bash
export AMI_ID="$(
  aws ec2 describe-images \
    --region "$AWS_REGION" \
    --owners 099720109477 \
    --filters \
      "Name=name,Values=ubuntu/images/hvm-ssd-gp3/ubuntu-noble-24.04-amd64-server-*" \
      "Name=state,Values=available" \
    --query 'Images | sort_by(@, &CreationDate) | [-1].ImageId' \
    --output text
)"

test -n "$AMI_ID"
test "$AMI_ID" != "None"
```

Pin the selected AMI ID in the provisioning record so that the exact base image is reproducible.

### 9.3 EBS

Use encrypted gp3 EBS volumes. Size storage for PostgreSQL growth, Docker images, logs, temporary files, and recovery headroom.

For the root volume, confirm the AMI's actual root device name before using a block-device mapping. Do not assume `/dev/sda1` is correct for every AMI.

For production, prefer a dedicated encrypted EBS data volume for PostgreSQL when operationally feasible. This separates database capacity/lifecycle from the root filesystem, but does not make the database highly available. A named Docker volume on the root EBS volume is simpler but shares the root disk's failure and capacity boundary.

Set `DeleteOnTermination` deliberately. Retaining a volume after instance termination can aid recovery but may leave orphaned billable storage and sensitive data. It does not replace backups.

Enable EBS encryption and define snapshot retention. Restrict snapshot sharing and permissions.

### 9.4 Instance metadata

Require IMDSv2:

```bash
--metadata-options \
  "HttpEndpoint=enabled,HttpTokens=required,HttpPutResponseHopLimit=1"
```

The hop limit must be tested with the chosen Docker networking and AWS SDK access pattern. If containers need instance-profile credentials, a hop limit of 1 may prevent access; do not increase it without reviewing the threat model. Prefer an architecture that limits which containers can reach the metadata endpoint.

### 9.5 User data

User data should perform only base host setup. Do not put application secrets, private keys, or long-lived AWS credentials in user data; user data can be retrieved from instance metadata/management interfaces and is not a secret store.

Example Ubuntu setup script:

```bash
#!/usr/bin/env bash
set -Eeuo pipefail

exec > >(tee -a /var/log/twodots-userdata.log) 2>&1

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
install -d -o ubuntu -g ubuntu /opt/twodots

docker --version
docker compose version
aws --version
```

Swap may be configured as an emergency buffer if appropriate, but it is not a substitute for adequate RAM. Do not silently use swap to mask an undersized instance.

After launch, inspect:

```bash
sudo tail -n 200 /var/log/cloud-init-output.log
sudo tail -n 200 /var/log/twodots-userdata.log
```

A running EC2 state does not prove user data completed successfully.

### 9.6 Launch

Before running `run-instances`, confirm the AMI, instance type, subnet, security group, IAM profile, root device mapping, and user-data script. Use explicit subnet selection and tag all resources consistently.

Example command shape (replace the subnet, instance type, and device name with approved values):

```bash
aws ec2 run-instances \
  --region "$AWS_REGION" \
  --image-id "$AMI_ID" \
  --instance-type REPLACE_WITH_APPROVED_INSTANCE_TYPE \
  --subnet-id REPLACE_WITH_APPROVED_SUBNET_ID \
  --iam-instance-profile "Name=$PROFILE_NAME" \
  --security-group-ids "$SG_ID" \
  --metadata-options "HttpEndpoint=enabled,HttpTokens=required,HttpPutResponseHopLimit=1" \
  --user-data file://userdata.sh \
  --tag-specifications \
    "ResourceType=instance,Tags=[{Key=Name,Value=$INSTANCE_NAME},{Key=Project,Value=$PROJECT},{Key=Environment,Value=$ENV}]"
```

Add the reviewed encrypted EBS block-device mapping after confirming the AMI root device. Do not paste an incomplete JSON fragment as a standalone shell command.

Capture the instance ID and wait for status checks:

```bash
export INSTANCE_ID=i-REPLACE_WITH_INSTANCE_ID

aws ec2 wait instance-status-ok \
  --region "$AWS_REGION" \
  --instance-ids "$INSTANCE_ID"
```

Then verify SSM registration, user-data completion, Docker, storage mounts, and security-group rules.

---

## 10. Elastic IP and DNS

Allocate and associate an Elastic IP if the API host needs a stable public IPv4 address:

```bash
export EIP_ALLOC="$(
  aws ec2 allocate-address \
    --region "$AWS_REGION" \
    --domain vpc \
    --query AllocationId \
    --output text
)"

aws ec2 associate-address \
  --region "$AWS_REGION" \
  --instance-id "$INSTANCE_ID" \
  --allocation-id "$EIP_ALLOC"
```

Retrieve the address:

```bash
export EC2_PUBLIC_IP="$(
  aws ec2 describe-addresses \
    --region "$AWS_REGION" \
    --allocation-ids "$EIP_ALLOC" \
    --query 'Addresses[0].PublicIp' \
    --output text
)"

printf '%s\n' "$EC2_PUBLIC_IP"
```

DNS target model:

| Hostname | Target |
|---|---|
| `api.twodots.careers` | EC2 Elastic IP |
| `twodots.com` | Vercel domain target, after Vercel project/domain setup |
| `www.twodots.com` | Vercel domain target or canonical redirect, according to the approved domain setup |

Do not point the root frontend domain at EC2 when the production SPA is hosted on Vercel. Follow the exact DNS records supplied by Vercel for the configured domain; do not guess A/CNAME values.

An Elastic IP/public IPv4 address may incur charges. Include it in the regional cost estimate.

---

## 11. Host access and secrets

### 11.1 Administrative access

Use Systems Manager Session Manager for routine administration. Confirm:

- the instance profile has SSM permissions;
- the SSM agent is installed and running;
- the instance can reach required SSM endpoints;
- operator IAM permissions are restricted to the intended instances.

Do not expose SSH solely for convenience. If SSH is temporarily enabled, restrict source IP, use key-based access, verify host keys, and remove the rule when SSM access is established.

### 11.2 Application secrets

Use AWS Systems Manager Parameter Store `SecureString` or AWS Secrets Manager for production secrets where appropriate. Restrict read permissions to the workload that needs each secret. Do not print secret values in shell history, CI logs, application logs, or support output.

Examples of secrets/configuration requiring controlled storage:

- Django `SECRET_KEY`;
- database credentials;
- Razorpay key secret and webhook secret;
- email provider credentials;
- any ML provider/API credentials;
- application-specific encryption or signing keys.

The Razorpay key ID may be public configuration for the checkout client; the key secret and webhook secret must remain server-side.

Do not bake secrets into Docker images or commit `.env` files. A local `.env` file on EC2 must be owner-restricted and excluded from Git, but it is not a replacement for a managed secret store.

---

## 12. Docker Compose production requirements

The production Compose configuration must reflect the actual repository and approved application architecture. Do not assume service names or paths from this example.

Production Compose topology (`docker-compose.prod.yml`): exactly six services — `postgres`, `redis`, `api`, `worker`, `beat`, `caddy`. No frontend service runs in Compose (frontend is on Vercel). Only Caddy publishes host ports (`80/tcp`, `443/tcp`, `443/udp` for HTTP/3). API, worker, beat, Postgres, and Redis have no host ports.

Minimum requirements:

- PostgreSQL data is persisted on encrypted EBS.
- Caddy certificate state and configuration are persisted.
- Only Caddy publishes host ports 80/443 (and UDP 443 only if enabled).
- PostgreSQL, Redis, Django/Gunicorn, Celery, and internal services have no public host ports.
- Services use private Compose networks.
- Health checks reflect real readiness, not merely process existence.
- Restart policies are set deliberately.
- Container images are pinned to immutable tags or digests for releases.
- Containers run as non-root where supported.
- Secrets are injected securely and not embedded in images.
- Docker logs are rotated or sent to a bounded logging service.
- Resource use is monitored; memory limits must not be set so low that normal database or worker operation becomes unstable.
- Database migrations run as a controlled, single deployment step, not concurrently in every web container.
- The deployment process prevents overlapping production releases.

Example named volumes:

```yaml
volumes:
  postgres_data:
  caddy_data:
  caddy_config:
```

A named volume persists across container replacement but remains on the underlying EBS filesystem. It is not a backup and is not independent of the host disk.

---

## 13. Caddy and HTTPS

Caddy runs on EC2 in Docker Compose and terminates TLS for the API.

Example API-only `Caddyfile`:

```caddyfile
api.twodots.careers {
    encode zstd gzip
    reverse_proxy api:8000
}
```

Replace `api:8000` with the actual Django/Gunicorn Compose service name and internal port. Do not publish that port on the EC2 host.

Example Caddy service:

```yaml
services:
  caddy:
    image: caddy:2
    restart: unless-stopped
    ports:
      - "80:80"
      - "443:443"
      # Enable only if HTTP/3 is intentionally supported:
      # - "443:443/udp"
    volumes:
      - ./Caddyfile:/etc/caddy/Caddyfile:ro
      - caddy_data:/data
      - caddy_config:/config
    depends_on:
      api:
        condition: service_healthy
```

The API and Caddy services must share a Docker network. Persist `/data` so certificate state survives container recreation. Pin the Caddy image to a tested version or digest rather than relying indefinitely on a floating tag.

If the frontend is hosted on Vercel, do not configure a `client:80` Caddy route. Vercel owns the frontend origin; Caddy serves the API hostname only.

### 13.1 Django proxy and browser security settings

Configure Django for the actual production topology:

- `ALLOWED_HOSTS` includes the API hostname.
- `CSRF_TRUSTED_ORIGINS` contains the actual browser origin(s) that submit state-changing requests.
- CORS allowed origins are exact and only needed when browser requests are cross-origin.
- Session and CSRF cookie `Secure` settings are enabled under HTTPS.
- `SameSite` cookie policy matches the actual authentication and Vercel/API routing model.
- `SECURE_PROXY_SSL_HEADER` is set only when Caddy is configured to send the expected trusted proxy header.
- HTTPS redirect and HSTS are enabled only after HTTPS and proxy behavior are verified.
- Forwarded host/protocol headers are trusted only from the controlled proxy path.

If Vercel proxies `/api/*` to EC2, test the actual forwarded `Host`, `Origin`, `X-Forwarded-Host`, and `X-Forwarded-Proto` behavior. Do not assume the rewrite automatically solves CSRF or cookie-domain behavior.

S3 CORS, Django CORS, and Django CSRF trusted origins are separate controls.

---

## 14. CI/CD deployment

GitHub Actions CI/CD is planned for deploying an approved release to the single EC2 host. ECS and ECR are not required by this architecture. No production deployment has been performed through CI/CD to date.

Recommended release sequence (to be implemented and approved before first use):

1. Trigger only from a protected production branch or approved release.
2. Run linting, unit/integration tests, dependency checks, and security checks.
3. Prevent concurrent production deployments.
4. Authenticate to AWS using GitHub OIDC where the workflow needs AWS APIs; do not store long-lived AWS access keys in GitHub.
5. Connect to EC2 through a controlled deployment path (prefer SSM where practical; otherwise use restricted SSH and verified host keys).
6. Fetch the exact approved commit or pull immutable image tags/digests.
7. Verify the release artifact and production configuration.
8. Run database migrations once in a controlled step.
9. Deploy services.
10. Run health checks and a minimal smoke test.
11. Record release commit, migration result, operator/workflow, and deployment outcome.
12. On failure, follow the documented recovery procedure.

For SSH deployments, use a dedicated restricted deploy identity, verify the host key against a trusted `known_hosts` entry, and do not disable host-key checking.

Keep the previous known-good release available. Application rollback does not automatically reverse a database schema migration. Use expand/contract migrations and maintain backward compatibility across the deployment window.

Do not let the CI workflow run destructive production commands without explicit approval and a tested recovery path.

---

## 15. Database backups and recovery

A backup is useful only if it can be restored. The team must define RPO/RTO, automate backups, alert on failures, and regularly perform restore drills.

### 15.1 Backup design

At minimum:

- Take a daily logical PostgreSQL backup.
- Upload it to the private backup bucket under a controlled prefix.
- Encrypt the object at rest.
- Verify the backup file is non-empty and passes compression/archive integrity checks.
- Record backup timestamp, database version, application release, and result.
- Alert when a backup is missing or fails.
- Keep backup retention separate from media retention.
- Consider WAL archiving or more frequent backups if a 24-hour data-loss window is unacceptable.
- Take EBS snapshots according to an approved schedule.
- Test recovery from both logical backups and EBS snapshots.

A logical backup and an EBS snapshot protect against different failure modes. Neither replaces the other.

### 15.2 Example backup script

This example assumes the Compose service is named `db`, the database is `twodots`, and the container has a usable authentication configuration. Adapt it to the real production Compose file and credential method. Do not put passwords in the script.

```bash
#!/usr/bin/env bash
set -Eeuo pipefail
umask 077

PROJECT_DIR="/opt/twodots"
COMPOSE_FILE="docker-compose.prod.yml"
BACKUP_BUCKET="REPLACE_WITH_BACKUP_BUCKET"
TIMESTAMP="$(date -u +%Y-%m-%dT%H-%M-%SZ)"
TMP_DIR="$(mktemp -d)"
BACKUP_FILE="${TMP_DIR}/twodots-${TIMESTAMP}.dump"

cleanup() {
  rm -rf "$TMP_DIR"
}
trap cleanup EXIT

cd "$PROJECT_DIR"

docker compose -f "$COMPOSE_FILE" exec -T db \
  pg_dump -U twodots -d twodots -Fc > "$BACKUP_FILE"

test -s "$BACKUP_FILE"
pg_restore --list "$BACKUP_FILE" >/dev/null

aws s3 cp "$BACKUP_FILE" \
  "s3://${BACKUP_BUCKET}/postgres/${TIMESTAMP}.dump" \
  --region ap-south-1 \
  --only-show-errors

echo "Backup uploaded: ${TIMESTAMP}"
```

The host must have the matching PostgreSQL client tools for `pg_restore --list`, or the validation must run using a compatible container image. Ensure the script does not log credentials. If `pg_dump` prompts for a password, configure a protected credential mechanism such as a restricted `.pgpass` file or a managed secret injection method.

Set ownership and permissions:

```bash
sudo chown root:root /opt/twodots/scripts/backup-db.sh
sudo chmod 750 /opt/twodots/scripts/backup-db.sh
```

Use a temporary directory with restrictive permissions; do not leave plaintext database dumps in `/tmp` after execution.

### 15.3 Scheduling and alerting

Schedule backups using a controlled systemd timer or cron job. Document the timezone (UTC is recommended), execution identity, log destination, and failure notification path.

A log file alone is not monitoring. Emit a success/failure signal that can be alerted on, and alert when no successful backup has arrived within the expected window.

### 15.4 Restore procedure

The restore runbook must cover:

1. Selecting a known-good backup and verifying its integrity.
2. Creating an isolated recovery environment.
3. Provisioning encrypted storage with sufficient capacity.
4. Restoring PostgreSQL using a compatible database version.
5. Applying any required recovery steps.
6. Verifying schema, row counts/sanity checks, and application compatibility.
7. Recording the recovered backup timestamp and estimated data loss.
8. Switching production traffic only after approval and validation.
9. Preserving the failed environment for investigation where appropriate.

Do not test restore procedures against the live production database.

---

## 16. Monitoring, logging, and security operations

Minimum monitoring:

| Area | Required control |
|---|---|
| EC2 | Status checks, CPU, network, and instance health alarms |
| Memory | CloudWatch Agent or equivalent host metrics |
| Disk | Filesystem capacity, inode use, and EBS burst/performance metrics where applicable |
| Docker | Container restarts, health, and bounded log storage |
| Django | Error rate, latency, failed jobs, and application exceptions |
| PostgreSQL | Connections, storage growth, slow queries, and backup health |
| Redis/Celery | Memory, queue depth, worker health, and task failures if used |
| S3 | Access errors, storage growth, and lifecycle/backup verification |
| Backups | Missing/failed backup alerts and restore-drill evidence |
| Security | IMDSv2, IAM review, dependency/image scanning, and access review |
| Access | SSM session/audit records |
| Secrets | Rotation and access monitoring |
| Recovery | Tested restore and host-recovery procedure |
| Cost | AWS Budget and billing alerts |

Configure Docker log rotation. The default `json-file` driver can fill the disk if unbounded. Set `max-size` and `max-file` or use a suitable logging driver.

Do not expose the Docker remote API. Membership in the Docker group is effectively root-level access and must be restricted accordingly.

Logs must not contain passwords, OTPs, Razorpay secrets, authorization headers, private presigned URLs, or unnecessary candidate personal data.

---

## 17. Cost management

Do not rely on an old fixed monthly estimate. Cost depends on instance family, purchase option, EBS capacity/performance, public IPv4, S3 storage and requests, snapshots, data transfer, monitoring, and traffic.

Estimate the exact design in the AWS Pricing Calculator for `ap-south-1`.

| Component | Cost drivers |
|---|---|
| EC2 | Instance-hours and purchase option |
| EBS gp3 | Provisioned storage and additional performance |
| Public IPv4 / Elastic IP | Public IPv4 hourly charges |
| S3 media | Storage, requests, versioning, and egress |
| S3 backups | Storage, requests, retention, and retrieval |
| EBS snapshots | Incremental snapshot storage |
| Data transfer | Internet egress and applicable regional transfer |
| CloudWatch | Metrics, logs, alarms, and ingestion |
| Domain | Registrar and DNS provider |
| Secrets services | Parameter Store/Secrets Manager usage and requests |

Create a monthly budget and billing alerts. Review S3 noncurrent-version growth, database volume growth, snapshots, and log ingestion. The lowest-cost configuration is not acceptable if it removes required backup, security, or recovery controls.

---

## 18. Deployment and production verification gates

### 18.1 AWS and network

- [ ] Correct AWS account and `ap-south-1` region verified.
- [ ] VPC, subnet, route table, and outbound path reviewed.
- [ ] Media and backup buckets created in the intended region.
- [ ] Public access blocked on both buckets.
- [ ] Bucket ownership controls set to `BucketOwnerEnforced`.
- [ ] Versioning and default encryption enabled.
- [ ] CORS configured only if direct browser uploads are used, with exact origins.
- [ ] Lifecycle and retention rules reviewed and approved.
- [ ] IAM role and instance profile reviewed.
- [ ] S3 permissions are scoped to the required bucket/prefix/actions.
- [ ] SSM access verified.
- [ ] Security group exposes only required ports.
- [ ] No public PostgreSQL, Redis, Django, Celery, or Docker ports.
- [ ] IMDSv2 required and container metadata access reviewed.
- [ ] EBS encryption enabled.
- [ ] Elastic IP and DNS verified.
- [ ] IPv6 is either deliberately configured or not exposed.

### 18.2 EC2 and Docker

- [ ] EC2 status checks pass.
- [ ] Cloud-init/user data completed successfully.
- [ ] SSM session works.
- [ ] Docker Engine and Compose plugin installed.
- [ ] Application directory permissions reviewed.
- [ ] PostgreSQL data persists on encrypted EBS.
- [ ] Caddy data/config persists.
- [ ] Container restart policies and health checks configured.
- [ ] Docker log rotation configured.
- [ ] No unnecessary host ports published.
- [ ] Host disk, memory, and CPU monitoring active.
- [ ] Reboot behavior tested.

### 18.3 Application and deployment

- [ ] Production secrets are configured through approved secret handling.
- [ ] Django production settings reviewed.
- [ ] Caddy routes only to the API service.
- [ ] HTTPS certificate issued and survives container recreation.
- [ ] Vercel-to-API routing and forwarded headers tested when frontend is ready.
- [ ] CORS, CSRF, cookie, and allowed-host settings tested against real origins.
- [ ] CI/CD deploys a pinned release.
- [ ] Concurrent deployments prevented.
- [ ] Migrations run once in a controlled step.
- [ ] Health checks and smoke tests pass.
- [ ] Rollback/recovery procedure documented and exercised.
- [ ] Application containers cannot access unnecessary host services or secrets.

### 18.4 Data protection and recovery

- [ ] CV uploads are private and validated.
- [ ] Protected downloads require backend entitlement checks.
- [ ] Presigned URLs are short-lived.
- [ ] Media access is logged with exact CV version.
- [ ] Database backup uploads successfully.
- [ ] Backup integrity check passes.
- [ ] Restore into an isolated environment tested.
- [ ] EBS snapshot policy configured and restore path tested.
- [ ] Backup retention matches approved policy.
- [ ] RPO and RTO are documented and met in a drill.

### 18.5 End-to-end product verification

When the frontend and relevant product features are ready, test the full critical path:

Employee registration and email verification → profile and CV upload → employee review/confirmation of extracted data and classification → employer registration and email verification → candidate discovery → cart → Razorpay checkout → backend payment verification → employer-scoped entitlement → authorized protected profile access and CV download.

Also test negative cases: unverified payment, replayed webhook, duplicate callback, cross-employer order/idempotency access, missing entitlement, expired presigned URL, and revoked/disabled account behavior as defined by the approved business rules.

Infrastructure completion alone does not satisfy these application acceptance criteria.

---

## 19. Decisions and explicit gates

The following are decisions to confirm or record before production provisioning. Do not leave them as informal assumptions.

| Decision | Current position | Gate |
|---|---|---|
| Region | `ap-south-1` | Confirm AWS account and regional availability |
| Compute | One EC2 + Docker Compose | Approve size from expected workload and cost |
| Frontend | Vercel after client design approval | Do not deploy frontend before approval |
| API routing | `api.twodots.careers` to EC2/Caddy | Verify Vercel rewrite or direct API/CORS model |
| ALB | Not in approved baseline | Requires explicit architecture change |
| Database | PostgreSQL on encrypted EBS | Choose root-volume or dedicated data-volume approach |
| Redis/Celery | Only if required by approved application architecture | Confirm actual service requirements |
| Admin access | Systems Manager preferred | Verify SSM before removing SSH exception |
| Backups | Private S3 bucket + EBS snapshots | Approve frequency, retention, RPO, and RTO |
| Media retention | No arbitrary 180-day CV version expiry | Align with approved business/legal policy |
| Availability | Single-instance limitation accepted only provisionally | Owner must accept downtime and recovery objectives |
| Cost | No fixed monthly estimate | Approve calculator estimate and budget alerts |

### 19.1 Provisioning gate

Do not run production provisioning commands until:

1. The AWS account, region, VPC/subnet, and domain are confirmed.
2. Bucket names and retention rules are approved.
3. Instance sizing, EBS layout, and monthly cost are approved.
4. IAM policies and instance-profile access are reviewed.
5. The single-instance availability limitation is accepted.
6. Backup/restore requirements and RPO/RTO are recorded.
7. The frontend/API routing decision is consistent with the no-ALB baseline.

### 19.2 Production-readiness gate

Do not call the environment production-ready until the application deployment, secret handling, HTTPS, monitoring, backup restore, rollback, and security verification gates have passed with recorded evidence.

---

## 20. Change control and maintenance

Infrastructure changes that affect cost, public exposure, data retention, identity permissions, availability, or recovery require review.

For each material change:

1. State the existing decision and proposed change.
2. Identify affected resources, services, security boundaries, costs, and failure modes.
3. Record the decision owner and approval.
4. Update `ARCHITECTURE.md`, this document, deployment runbooks, and `IMPLEMENTATION_PLAN.md` where relevant.
5. Test the change in a non-production environment where practical.
6. Record the execution, verification, and rollback evidence.

Review this document whenever the topology, hosting provider, region, data-retention policy, or deployment model changes. Remove obsolete commands and diagrams rather than leaving conflicting alternatives in the active runbook.
