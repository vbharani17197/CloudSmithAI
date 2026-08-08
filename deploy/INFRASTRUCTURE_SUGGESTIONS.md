# Infrastructure Suggestions

Ideas beyond the current single-instance deployment, grouped by what they buy
you. Roughly ordered by value-for-effort for a tool that *provisions cloud
infrastructure on your behalf* — where state safety and credential hygiene
matter more than they would for an ordinary web app.

## Already included in this deployment

S3 + DynamoDB remote state, Secrets Manager for the `.env`, private subnets +
NAT, WAF on the ALB, EBS snapshots via DLM, CloudWatch unhealthy-host alarm, and
an AWS Budgets guardrail. The rest below are future steps.

## Highest value next

**OIDC for CI/CD instead of long-lived keys.** When you add a pipeline (GitHub
Actions or CodePipeline), have it assume an IAM role via OIDC rather than storing
an AWS access key. Short-lived credentials, nothing to leak. This is the single
biggest security upgrade once automation enters the picture.

**Separate the "app identity" from the "provisioning identity."** Right now the
AWS keys the app uses to build customer infra live in Secrets Manager. Consider
giving the app a dedicated, tightly-scoped IAM user/role whose permissions are
limited to exactly the resource types you let users create (e.g. only EC2 + VPC
for the sandbox). This caps the blast radius if a generated Terraform plan or a
prompt-injected request tries to create something unexpected.

**Cost controls on provisioned infra, not just the app.** Because users can spin
up resources through CloudSmith, add: a hard budget action that *stops* (not just
alerts) when exceeded; Service Control Policies or IAM conditions restricting
instance types/regions; and mandatory tagging so you can attribute and clean up
what the app created.

## Path to true autoscaling (if you outgrow one instance)

The app must stop storing state on the local box first. In order:

1. **Project metadata + chat → DynamoDB** (or RDS Postgres). Replaces the JSON
   files; gives you concurrent-safe reads/writes across instances.
2. **Provisioned-infra Terraform state → S3 + DynamoDB remote backend, one state
   key per project.** This is the critical fix: it adds locking so two app
   instances can never `apply` the same workspace simultaneously.
3. **Shared workspace files → EFS** (NFS, multi-attach) instead of EBS, or keep
   workspaces ephemeral and rehydrate from remote state.
4. Only then raise the ASG `max_size` and add a scaling policy.

Until those land, more than one instance risks split-brain project lists and
corrupted state — which is why this deployment pins the ASG to 1.

## Reliability & operations

- **HA NAT**: one NAT gateway per AZ (current setup uses one, a single-AZ
  dependency).
- **Container log shipping**: a CloudWatch agent or Fluent Bit sidecar to push
  Docker logs to CloudWatch Logs, so logs survive instance replacement.
- **Health + synthetic checks**: a CloudWatch Synthetics canary hitting
  `/api/health` from outside, distinct from the ALB's internal check.
- **Automated AMI bakes**: pre-build the app image with Packer so instance boot
  is fast and deterministic instead of running a long user-data script.
- **Blue/green or rolling app deploys**: with remote state in place, a second
  target group + weighted listener lets you ship with no downtime.

## Security hardening

- **GuardDuty + Security Hub**: managed threat detection and posture scoring,
  low effort to enable.
- **VPC Flow Logs**: to S3/CloudWatch for network forensics.
- **KMS customer-managed keys**: for EBS, S3 state, and Secrets Manager, with
  rotation, instead of AWS-managed keys.
- **Private ALB + VPN/Client VPN or Cloudflare Tunnel**: if CloudSmith is
  internal-only, don't expose it to the internet at all.
- **Restrict the app's outbound**: the provisioning credentials are powerful;
  consider egress filtering so the instance can only reach AWS APIs and your AI
  provider.

## Cost optimization

- **Graviton (arm64) instances**: ~20% cheaper; needs arm64 Docker images and an
  arm64 Terraform/Ollama build.
- **Scheduled scale-to-zero**: stop the instance overnight for a sandbox via an
  EventBridge schedule + Lambda (or ASG scheduled action to 0/1).
- **gp3 tuning**: gp3 lets you pay for only the IOPS/throughput you need;
  defaults are fine for a sandbox.
- **S3 lifecycle on old state versions** and **snapshot retention tuning** to
  trim storage cost.

## Observability

- A small **CloudWatch dashboard**: ALB request count/latency/5xx, instance
  CPU/memory/disk, and per-project apply/destroy counts emitted as custom
  metrics from the backend.
- **Structured app metrics**: have the backend emit a metric each time a
  `terraform apply`/`destroy` runs, so you can alarm on unusual provisioning
  activity (a useful signal for a tool that creates real resources).

## A note specific to this app

Because CloudSmith turns natural language into infrastructure and then executes
it, two safeguards are worth more here than in a typical app: a **strict,
scoped provisioning IAM policy** (so the worst a bad generation can do is
bounded) and **provisioning activity alerting** (so you notice if something
starts creating resources unexpectedly). Both are cheap relative to the risk
they cover.
