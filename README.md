# CloudSmith AI

> Describe cloud infrastructure in plain English. CloudSmith generates the Terraform, shows you the code and a live dependency graph, runs `plan`, and — only after you approve — deploys it to AWS or Azure. View outputs, then destroy it. Built cloud-native on AWS.

![Status](https://img.shields.io/badge/status-working-brightgreen) ![License](https://img.shields.io/badge/license-MIT-green) ![IaC](https://img.shields.io/badge/IaC-Terraform-purple) ![Cloud](https://img.shields.io/badge/cloud-AWS%20%7C%20Azure-orange) ![AI](https://img.shields.io/badge/AI-Bedrock%20%7C%20Claude%20%7C%20Ollama-blue)

---

## What problem does this solve?

Writing infrastructure-as-code is powerful but has a steep learning curve. To stand up even a simple environment you need to know Terraform's HCL syntax, each cloud provider's resource model, and the safe workflow (`init` → `validate` → `plan` → `apply`). That's a barrier for people who know *what* they want ("a VPC with a public subnet and a small VM") but not *how* to express it — and it's tedious even for those who do.

CloudSmith AI closes that gap. You describe the infrastructure in natural language; an AI model generates a complete, best-practice Terraform configuration; and the app walks it through the safe execution pipeline with a human approval gate before anything real is created. It turns "I need an EC2 instance and a VPC" into reviewed, deployable, destroyable infrastructure — without hand-writing HCL — while keeping you in control of every change that touches a real cloud account.

## Demo

Natural-language chat, generated Terraform rendered as a live dependency graph, a full execution pipeline, and a clean teardown — all in one screen:

![CloudSmith app — chat, infrastructure graph, and execution](docs/screenshot-app.png)

The generated Terraform provisions real infrastructure. Here's a VPC with public and private subnets across two availability zones, live in the AWS console:

![Provisioned VPC resource map in AWS](docs/screenshot-vpc.png)

![Provisioned subnets — Available in AWS](docs/screenshot-subnets.png)

## Architecture

```mermaid
flowchart TD
    User["User — Browser"]

    subgraph AWS["AWS Account — VPC · WAF · backups · alarms"]
        ALB["ALB + WAF<br/>Public subnets · TLS · rate limit"]

        subgraph EC2["EC2 Host — Private subnet · EBS · Docker Compose"]
            FE["Nginx + Frontend<br/>Next.js UI"]
            BE["Backend<br/>FastAPI orchestrator"]
            TR["Terraform Runner<br/>Isolated CLI exec"]
            AI["AI Provider<br/>Bedrock / Claude / Ollama"]
            ST["JSON Storage<br/>Projects · state"]
            SM["Secrets Manager<br/>config at boot"]
        end
    end

    Infra["Provisioned Infrastructure<br/>AWS / Azure — after approval"]

    User --> ALB --> FE --> BE
    BE --> TR
    BE --> AI
    BE --> ST
    BE --> SM
    TR --> Infra

    classDef gate fill:#fef2f2,stroke:#a32d2d,color:#501313;
    class Infra gate
```

> `apply` / `destroy` require explicit confirmation at the UI, backend, **and** the isolated runner.

The app runs four containers behind Nginx. The **backend** orchestrates everything and talks to the AI through a swappable provider layer. The **Terraform runner** is the only component that touches the Terraform CLI and state, and it accepts a fixed allowlist of commands — no shell, no arbitrary flags. State lives as JSON files; no database required.

## AWS services used

- **Amazon Bedrock** — managed foundation models (Claude, Llama, Titan) for Terraform generation, called via the instance IAM role. (The direct Anthropic Claude API is also supported.)
- **EC2** — the app host, in a private subnet, running the Docker Compose stack.
- **VPC** — public subnets (load balancer) and private subnets (app), across two AZs, with a NAT gateway for egress.
- **Application Load Balancer (ALB)** — internet-facing entry point with health checks; HTTPS when a domain + ACM cert are supplied.
- **AWS WAF** — managed common rule set plus IP rate limiting on the ALB.
- **EBS** — dedicated encrypted gp3 volume for project data, workspaces, and Terraform state.
- **Secrets Manager** — holds app configuration, read by the instance at boot.
- **IAM** — least-privilege instance role (Bedrock invoke, Secrets read, CloudWatch logs) plus SSM access.
- **SSM Session Manager** — browser/CLI shell into the private instance without opening SSH.
- **Data Lifecycle Manager (DLM)** — daily EBS snapshots, 7-day retention.
- **CloudWatch + SNS** — unhealthy-host alarm with email notification.
- **AWS Budgets** — monthly cost guardrail with email alerts.
- **S3 + DynamoDB** — remote Terraform state backend with locking (via `deploy/bootstrap`).

## Features

- **Natural-language → Terraform** — generates a full file set (`versions.tf`, `providers.tf`, `variables.tf`, `main.tf`, `outputs.tf`, `locals.tf`, `terraform.tfvars.example`, `README.md`).
- **Multi-cloud generation** — AWS and Azure; the prompt routes to the right provider (`aws` or `azurerm`) based on your request.
- **Pluggable AI providers** — Bedrock (default, AWS-native), direct Claude, Ollama (local), OpenAI, Gemini, OpenRouter. Swap with one env var.
- **Monaco code viewer** — read the generated HCL in-browser.
- **Live infrastructure graph** — a React Flow diagram of parsed resources and their dependencies (Code/Graph toggle).
- **Safe execution** — `fmt`, `init`, `validate`, `plan` run freely; `apply`/`destroy` require explicit confirmation enforced at three layers.
- **Isolated runner** — fixed Terraform command allowlist; no shell injection.
- **Project persistence** — projects, chat, and outputs stored as JSON; reopen any previous project.
- **One-command local run** — `docker compose up -d`.
- **Hardened AWS deployment** — full Terraform for a production-shaped single-instance deployment.

## Prerequisites

- An **AWS account** with billing enabled and a valid payment method (required for Bedrock Marketplace models).
- **Terraform** ≥ 1.5 and the **AWS CLI**, configured with credentials that can create the deployment resources.
- An **EC2 key pair** (optional if using SSM only) and your public IP for admin access.
- **Docker + Docker Compose** (for local runs).
- One AI source: **Bedrock model access** for your region, **or** an **Anthropic Claude API key** with credits, **or** local **Ollama** (needs ≥ 8 GB RAM for 8B models).
- For Azure generation: an **Azure service principal** (`ARM_CLIENT_ID`, `ARM_CLIENT_SECRET`, `ARM_SUBSCRIPTION_ID`, `ARM_TENANT_ID`).

### Enabling a Bedrock model

Serverless foundation models are enabled automatically on first invocation, but newer Claude models are **Marketplace-served** and require a one-time subscription completed by an identity with AWS Marketplace permissions, plus a valid account payment method. Newer models are also invoked via a **cross-region inference profile** — use the `us.` prefixed ID (e.g. `us.anthropic.claude-sonnet-4-6`), and grant the invoking role `bedrock:InvokeModel` / `bedrock:Converse`.

## Deployment steps

Two Terraform stages, then load the app.

**1. Remote state backend (once):**
```bash
cd deploy/bootstrap
cp terraform.tfvars.example terraform.tfvars   # set a globally-unique bucket name
terraform init && terraform apply
```
Wire the outputs into the `backend "s3"` block in `deploy/infra/versions.tf`.

**2. Infrastructure:**
```bash
cd ../infra
cp terraform.tfvars.example terraform.tfvars
# set: key_pair_name, ssh_ingress_cidr (your IP/32), alarm_email
terraform init && terraform plan   # review
terraform apply
```

**3. Load the app onto the private host (via SSM):**
```bash
aws ssm start-session --target <instance-id>
git clone <your-repo> /opt/cloudsmith-ai && cd /opt/cloudsmith-ai
cp .env.example .env       # pick your AI provider
docker compose up -d --build
terraform output app_url   # from the infra dir
```

**Teardown** (stops billing): `terraform destroy` in `deploy/infra`, then empty and remove the state bucket.

For local development, skip the deploy and run `docker compose up -d --build` with AWS credentials or a Claude API key in your `.env`.

## AI features added

- **Amazon Bedrock provider** — cloud-native generation using managed foundation models, authenticated by IAM (no API keys). Uses Bedrock's **Converse API**, which normalizes requests across model families, so switching between Claude, Llama, and Titan is a single config change.
- **Direct Anthropic Claude provider** — key-based alternative, with a raised token limit to fit full multi-file Terraform output in one response.
- **Provider abstraction** — every provider implements one `generate(messages)` method behind a factory; adding a new AI service is one file plus a registry line.
- **Robust JSON extraction** — the generator tolerates common model malformations (code fences, unescaped control characters) with a lenient parser and a repair fallback, and returns a clear, actionable error when output can't be salvaged.
- **Provider-aware prompting** — the system prompt routes generation to the correct Terraform provider (AWS `aws` vs Azure `azurerm`) based on the request, with sensible defaults per cloud.

## Future improvements

- **Streaming execution logs** — stream `plan`/`apply` output over WebSocket/SSE instead of returning on completion.
- **True horizontal scaling** — migrate JSON storage to DynamoDB/RDS and Terraform state to a per-project S3 backend with locking, then lift the single-instance constraint.
- **Authentication** — add login (OIDC or ALB auth) so the app isn't open to anyone with the URL.
- **Scoped provisioning IAM** — restrict what generated Terraform can create (instance types, regions, resource types) to bound blast radius.
- **Cost estimation** — integrate Infracost to show the price of a plan before approval.
- **Policy checks** — run `tfsec`/Checkov on generated Terraform and surface findings before apply.
- **More clouds** — extend verified support to GCP.
- **Plan diffing + drift detection** — visualize what changed between plans and detect out-of-band drift.

## Lessons learned

- **The AI is the pipeline's weakest link, and model choice dominates outcomes.** Small local models on CPU were slow and unreliable at the strict multi-file JSON contract. Moving generation to a managed/hosted model removed timeouts, memory limits, and malformed output. Build the abstraction so this choice is a config flag, not a rewrite.
- **"Works on paper" ≠ "works on a live box."** The gap between a validated build and a running deployment was full of environment-specific issues: container memory limits, reverse-proxy read timeouts on long requests, stale upstream IPs after restarts, model-string mismatches, and the full Bedrock access chain (IAM action → cross-region inference profile → Marketplace subscription → payment method). Layered health checks made each fast to isolate.
- **Cloud-native beats key management.** Using the instance IAM role for both AI and provisioning removed a class of secret-handling risk — but newer Bedrock models add real setup steps (Marketplace subscription, inference profiles) worth knowing up front.
- **Token limits truncate structured output silently.** A too-low `max_tokens` cut multi-file JSON mid-string, surfacing as a parse error rather than an obvious limit. Size the output budget to the artifact.
- **Match the deployment to how the app stores state.** The app keeps state on a local filesystem, so a naive "load-balanced + autoscaled" design would have corrupted it. Recognizing the architecture implied a single instance (with a documented path to scale) avoided a subtle, dangerous mistake.

## Tech stack

Next.js · React · TypeScript · TailwindCSS · Monaco Editor · React Flow · FastAPI · Python 3.12 · Pydantic · boto3 · Terraform · Docker Compose · Nginx · Amazon Bedrock · Anthropic Claude · Ollama

## License

MIT — see [LICENSE](LICENSE).
