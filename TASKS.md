# TASKS.md

Status legend: Done · Deferred · Pending

| ID    | Task                                          | Priority | Status   | Depends On |
|-------|-----------------------------------------------|----------|----------|------------|
| T-001 | Repo folder structure                         | High     | Done     | —          |
| T-002 | Backend FastAPI scaffold                       | High     | Done     | T-001      |
| T-003 | Frontend Next.js scaffold                      | High     | Done     | T-001      |
| T-004 | Terraform Runner scaffold                      | High     | Done     | T-001      |
| T-005 | Dockerfiles (frontend/backend/runner)          | High     | Done     | T-002,3,4  |
| T-006 | docker-compose.yml + Nginx + .env.example      | High     | Done     | T-005      |
| T-007 | End-to-end Hello World validation              | High     | Done     | T-006      |
| T-008 | JSON storage layer (atomic writes)             | High     | Done     | T-007      |
| T-009 | Project CRUD + Explorer UI                     | High     | Done     | T-008      |
| T-010 | AI provider abstraction + Ollama               | High     | Done     | T-007      |
| T-011 | Additional providers (OpenRouter/Claude/       | Medium   | Done     | T-010      |
|       |   OpenAI/Gemini)                               |          |          |            |
| T-012 | POST /chat with session context                | High     | Done     | T-010      |
| T-013 | Terraform generation (8-file set, strict JSON) | High     | Done     | T-012      |
| T-014 | Monaco Terraform viewer                        | Medium   | Done     | T-013      |
| T-015 | Execution: fmt/init/validate/plan + logs       | High     | Done     | T-013      |
| T-016 | Execution: apply/destroy + approval gate       | High     | Done     | T-015      |
| T-017 | Outputs capture + display                      | Medium   | Done     | T-016      |
| T-018 | Deployment history                             | Low      | Done     | T-016      |
| T-019 | Command allowlist (injection-safe runner)      | High     | Done     | T-015      |
| T-020 | HTTPS / TLS config + certbot path              | Medium   | Done     | T-006      |
| T-021 | Documentation (README/STATE/TASKS/RUNBOOK)     | High     | Done     | —          |
| T-022 | Optional React Flow infrastructure graph       | Low      | Deferred | T-013      |
| T-023 | Real-time (streaming) execution logs           | Low      | Pending  | T-015      |
| T-024 | First end-to-end AWS verification              | High     | Pending  | T-021      |

## Notes

- **T-022 (graph)** — deferred deliberately; optional in spec, outside the
  Definition of Done. Trivial to add later as a self-contained component.
- **T-023 (streaming logs)** — current implementation returns complete output
  per command. Live streaming via SSE/WebSocket is an enhancement, not a gap
  against the MVP.
- **T-024 (first verification)** — to be done by the user following
  DEPLOYMENT_RUNBOOK.md. Expect 2–3 environment fixes on first integration.

## Update: deployment automation + graph

| ID    | Task                                          | Priority | Status | Depends On |
|-------|-----------------------------------------------|----------|--------|------------|
| T-022 | React Flow infrastructure graph               | Low      | Done   | T-013      |
| T-025 | Remote state backend (S3 + DynamoDB)          | High     | Done   | —          |
| T-026 | AWS deploy infra (VPC/ALB/EC2/EBS, validated) | High     | Done   | T-025      |
| T-027 | WAF + Secrets Manager + IAM least-priv        | High     | Done   | T-026      |
| T-028 | Backups (DLM) + CloudWatch alarm + Budget     | Medium   | Done   | T-026      |
| T-029 | Infra suggestions doc                         | Low      | Done   | —          |
