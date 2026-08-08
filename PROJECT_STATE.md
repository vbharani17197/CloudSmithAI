# PROJECT_STATE.md

## Current Phase

Phases 1–8 built — **feature-complete against the MVP Definition of Done**.
Not yet run end-to-end; first deployment will be performed via
DEPLOYMENT_RUNBOOK.md and is expected to surface a few environment-specific
fixes (Ollama reachability, AWS credential scoping, TLS).

## Architecture Decisions

- **AD-001** — Terraform execution is isolated in a dedicated Terraform Runner
  service (sandboxing, restartability, single point that touches the TF CLI).
- **AD-002** — JSON-file storage only for the MVP. No PostgreSQL/Redis/queues.
  Atomic writes via temp-file-then-rename to avoid corruption.
- **AD-003** — AI providers sit behind an abstraction layer; Ollama is default,
  config-swappable via `AI_PROVIDER`. Each provider isolated in its own module.
- **AD-004** — Single-VPS deployment via Docker Compose; Nginx terminates TLS;
  only Nginx is publicly exposed.
- **AD-005** — `apply` / `destroy` require explicit confirmation, enforced at the
  UI, the backend, and the runner (defense in depth). Never auto-run.
- **AD-006** — Per-project workspaces hold Terraform files, state, logs, outputs.
- **AD-007** — Runner executes only a fixed command allowlist (fmt/init/validate/
  plan/apply/destroy); no shell, no user-supplied flags → no command injection.
- **AD-008** — Generation uses a strict JSON contract (filename → contents) so
  model output is machine-usable, not prose. Cloud models recommended for first
  test because small local models are unreliable at strict JSON.
- **AD-009** — Ollama runs on the host (not containerized), reached via
  `host.docker.internal`, per deployment choice.

## Completed Features

**Foundation (Phase 1)**
- Repo folder structure.
- FastAPI backend scaffold (`/health`, `/hello`).
- Terraform Runner scaffold (TF CLI baked into image).
- Next.js frontend scaffold.
- Dockerfiles for all three services; docker-compose; Nginx; `.env.example`.
- End-to-end Hello World chain (browser → Nginx → frontend → backend → runner).

**Storage & Projects (Phase 2)**
- JSON persistence layer with atomic writes.
- Sequential project IDs; metadata/chat/outputs files per project.
- Project CRUD endpoints (`POST/GET /projects`, `GET /projects/{id}`).

**AI Provider Layer + Chat (Phase 3)**
- Provider abstraction + factory.
- Five providers: Ollama (default), OpenRouter, Claude, OpenAI, Gemini.
- `POST /chat` with persisted session context.

**Terraform Generation (Phase 4)**
- NL → full 8-file Terraform set via strict-JSON prompt.
- Files written to per-project workspace; path-traversal guarded.
- `POST /terraform/generate`, `GET /terraform/files/{id}`.

**Viewer + Explorer (Phase 5)**
- Project Explorer UI (list/create/open).
- Project workspace: chat + Monaco read-only viewer + execution panel.
- Tailwind + Monaco wired in; typed API client.

**Execution (Phases 6–7)**
- Runner executor: subprocess exec in workspace, captures stdout/stderr/exit,
  appends per-project logs.
- Read-only ops: fmt/init/validate/plan.
- Mutating ops: apply/destroy behind double-enforced approval gate.
- Outputs capture into `outputs.json`; deployment history into `history.json`.
- `GET /outputs/{id}`, `GET /logs/{id}`.

**Hardening (Phase 8)**
- Command allowlist (injection-safe).
- TLS Nginx config + certbot path documented in runbook.

**Documentation**
- README.md, this file, TASKS.md, DEPLOYMENT_RUNBOOK.md.

## Pending / Deferred Features

- **Infrastructure graph (React Flow)** — optional in the spec; deferred. Does
  not affect the Definition of Done. Can be added as a standalone follow-up.
- **Real-time log streaming** — current execution returns full stdout/stderr on
  completion; a WebSocket/SSE stream for live token-by-token logs is a possible
  enhancement (the spec's "real time" is satisfied at command granularity).
- **First end-to-end run** — pending; performed via the runbook.

## Definition of Done — status

| Capability                         | Status |
|------------------------------------|--------|
| Enter infrastructure requests      | Built  |
| Generate Terraform                 | Built  |
| View Terraform                     | Built  |
| Execute `terraform plan`           | Built  |
| Approve deployment                 | Built  |
| Execute `terraform apply`          | Built  |
| View outputs                       | Built  |
| Destroy infrastructure             | Built  |
| Reopen previous projects           | Built  |

All built; pending first live verification on AWS.

---

## Update: AWS Deployment Automation + Infra Graph

**Added:**
- `deploy/bootstrap/` — S3 + DynamoDB remote-state backend (versioned,
  encrypted, locked).
- `deploy/infra/` — single-instance hardened AWS deployment: VPC with public +
  private subnets across 2 AZs, NAT, ALB (HTTP/HTTPS), WAF (managed rules + rate
  limit), EC2 in private subnet via launch template + ASG (size 1), dedicated
  encrypted gp3 EBS data volume, Secrets Manager for `.env`, least-privilege IAM
  instance role + SSM, DLM daily EBS snapshots, CloudWatch unhealthy-host alarm
  + SNS email, AWS Budgets guardrail. Validated with `terraform validate`
  (AWS provider v5).
- `deploy/README.md` — run order (bootstrap → infra → secrets).
- `deploy/INFRASTRUCTURE_SUGGESTIONS.md` — prioritized further improvements,
  including the storage-migration path required before true horizontal
  autoscaling.
- **Infrastructure graph (React Flow)** — `frontend/lib/tfGraph.ts` parses
  generated Terraform into nodes/edges; `frontend/components/InfraGraph.tsx`
  renders a categorized, auto-laid-out graph. Wired into the project workspace
  as a Code/Graph toggle. Frontend builds clean; parser unit-tested.

**Architecture decision AD-010:** Deployment is single-instance (ASG min=max=1)
because the app stores state on a local filesystem; multi-instance would risk
split project state and concurrent-apply state corruption. Horizontal scaling
requires migrating storage to DynamoDB/RDS + S3 remote backend first.

T-018 (React Flow graph) is now **Done** (was Deferred).

---

## Update: Bedrock, cloud-native, and Azure

**Added:**
- **Amazon Bedrock provider** (`backend/app/providers/bedrock_provider.py`) — IAM-based, Converse API, async-safe (boto3 offloaded via `asyncio.to_thread`). Now the **default** `AI_PROVIDER`.
- **Cloud-native auth** — `.env.example` restructured so AWS deployments use the instance IAM role for both Bedrock and provisioning; plaintext AWS keys demoted to an explicit local-dev-only section.
- **Bedrock IAM permission** added to the EC2 instance role in `deploy/infra/iam.tf` (`bedrock:InvokeModel`/`Converse`). Infra re-validated.
- **Azure generation support** — system prompt now routes to the `azurerm` provider for Azure requests (resource group, VNet, VM) with `eastus` default; `ARM_*` credentials already flow to the runner via `env_file`.
- **Comprehensive README** — problem statement, architecture (Mermaid), AWS services, features, prerequisites (incl. Bedrock model-access steps), deployment steps, screenshot placeholders, AI features, future improvements, lessons learned.

**Architecture decision AD-011:** AI generation defaults to Amazon Bedrock (managed, IAM-authenticated) rather than a local model, resolving the reliability/latency issues of CPU-bound local inference. Other providers remain available via config.

**Cloud coverage:** AWS is the primary, tested path. Azure generation is supported (prompt + credential passthrough) and should be verified with an end-to-end test (resource group + VNet).
