# CloudSmith AI — AWS Deployment Infrastructure

Terraform that provisions a hardened, single-instance deployment of the
CloudSmith AI app on AWS: a private-subnet EC2 behind an Application Load
Balancer, with an EBS data volume, WAF, Secrets Manager, backups, CloudWatch
alarms, and a budget guardrail.

## Architecture (Option A: single instance + EBS + ALB)

```
            Internet
               │
          ┌────▼────┐   WAF (managed rules + rate limit)
          │   ALB   │◄──────────────
          └────┬────┘
   public subnets (2 AZs)
               │  :80 / :443 (TLS optional)
          ┌────▼─────────┐
          │  EC2 (app)   │  private subnet, IMDSv2-only
          │  Docker +    │  reaches internet via NAT
          │  Ollama      │
          │  + EBS data  │◄── gp3, encrypted, daily DLM snapshots
          └──────────────┘
               │
        Secrets Manager (.env)   CloudWatch alarms → SNS email
        S3 + DynamoDB (TF state)  AWS Budgets guardrail
```

**Why single-instance:** CloudSmith stores project metadata as local JSON and
Terraform state on a local filesystem. Running multiple instances behind the LB
would split that state across machines and risk concurrent `terraform apply` on
the same workspace — state corruption. So the Auto Scaling Group is fixed at
min=max=desired=1: you still get ALB health checks, automatic instance
replacement on failure, and zero-touch re-provisioning, without the data hazard.
To scale horizontally later, migrate storage off-instance first (see
INFRASTRUCTURE_SUGGESTIONS.md, "Path to true autoscaling").

## What gets created

- **Networking** — VPC, 2 public + 2 private subnets across 2 AZs, IGW, single
  NAT gateway, route tables.
- **Compute** — Launch template + ASG (size 1) running Ubuntu 24.04 in a private
  subnet; user-data installs Docker + Ollama, mounts the EBS volume, pulls the
  `.env` from Secrets Manager, and starts the app.
- **Storage** — dedicated encrypted gp3 EBS volume for `data/`, `workspaces/`,
  and Terraform state of provisioned infra.
- **Load balancing** — internet-facing ALB; HTTP, plus HTTPS when you supply a
  domain + ACM cert (HTTP then 301-redirects to HTTPS).
- **Security** — WAF (AWS common rule set + 2000 req/IP rate limit), tight
  security groups (app reachable only from ALB; SSH from your IP only),
  IMDSv2-only, SSM Session Manager enabled.
- **Secrets** — Secrets Manager holds the app `.env`; instance role grants
  read-only to just that secret.
- **Backups** — Data Lifecycle Manager takes daily EBS snapshots, 7-day
  retention.
- **Monitoring** — CloudWatch alarm on unhealthy ALB targets → SNS email; AWS
  Budgets alarm at 80% actual / 100% forecast of your monthly limit.

## Run order

Two stages. The bootstrap creates the remote-state backend; the main infra uses
it.

### 1. Bootstrap remote state (once)

```bash
cd deploy/bootstrap
cp terraform.tfvars.example terraform.tfvars
# edit: set a globally-unique state_bucket_name
terraform init
terraform apply
# note the outputs: state_bucket, lock_table
```

### 2. Main infrastructure

First, wire the backend block in `deploy/infra/versions.tf` with the bucket and
lock table from step 1 (uncomment and fill the `backend "s3"` block).

```bash
cd ../infra
cp terraform.tfvars.example terraform.tfvars
# edit: key_pair_name, ssh_ingress_cidr (your IP/32), alarm_email,
#       budget_limit_usd, and optionally domain_name + acm_certificate_arn
terraform init      # prompts to migrate state to S3 — yes
terraform plan      # review carefully
terraform apply
```

### 3. Populate secrets and finish

```bash
# Put the real .env values into Secrets Manager (never commit them):
aws secretsmanager put-secret-value \
  --secret-id "$(terraform output -raw secret_name)" \
  --secret-string '{"AI_PROVIDER":"claude","ANTHROPIC_API_KEY":"sk-ant-...","AWS_ACCESS_KEY_ID":"...","AWS_SECRET_ACCESS_KEY":"...","AWS_DEFAULT_REGION":"us-east-1"}'

# The app is reachable at:
terraform output app_url
```

Confirm the SNS subscription email to start receiving alarms.

## Prerequisites

- An existing EC2 key pair (`key_pair_name`).
- Your public IP for `ssh_ingress_cidr` (e.g. `203.0.113.4/32`).
- For HTTPS: a domain and an ACM certificate in the same region.
- AWS credentials with permission to create the above (admin for first apply,
  or a scoped deploy role).

## Teardown

```bash
cd deploy/infra && terraform destroy
# The state bucket has prevent_destroy; empty + remove it manually if needed.
```

## Notes

- The EBS data volume is a **separate resource** from the instance root disk, so
  instance replacement by the ASG doesn't wipe your projects. (On first boot the
  user-data formats and mounts it; re-attachment logic for replacement is
  documented inline in `compute.tf` / `scripts/user_data.sh.tftpl`.)
- Single NAT gateway keeps cost down for a sandbox; add one per AZ for HA.
- Validated with `terraform validate` against AWS provider v5.
