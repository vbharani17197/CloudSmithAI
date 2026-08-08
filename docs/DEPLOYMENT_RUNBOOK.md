# CloudSmith AI — AWS Deployment Runbook

End-to-end guide: from a fresh AWS account to provisioning a real VPC + EC2
through CloudSmith AI, viewing outputs, and tearing it down.

This runbook assumes:
- The **CloudSmith app** runs on an **Ubuntu 24.04 EC2 instance** (the "app host").
- **Ollama** runs directly on that same host.
- The **test infrastructure** CloudSmith provisions (VPC + EC2) goes into the
  same AWS account via an IAM user with scoped permissions.

> ⚠️ Everything here creates **real, billable** AWS resources. The test infra is
> tiny (one t3.micro + a VPC) and is destroyed at the end. The app host is a
> t3.small you keep running. Follow the teardown section to avoid charges.

---

## 0. Prerequisites

- An AWS account with billing enabled.
- A registered domain (optional but required for HTTPS). You can run on plain
  HTTP via the EC2 public IP for testing.
- A local machine with SSH and the AWS Console open.
- The CloudSmith AI source code (Phases 1–8) on your machine, ready to copy up.

---

## 1. Create the IAM user for Terraform (least-privilege-ish)

CloudSmith's Terraform Runner needs AWS credentials to create the VPC + EC2.
Do **not** use your root account keys.

1. AWS Console → **IAM → Users → Create user**. Name: `cloudsmith-terraform`.
2. Do **not** enable console access (programmatic only).
3. Attach permissions. For a first test, the simplest scoped path is the AWS
   managed policies:
   - `AmazonVPCFullAccess`
   - `AmazonEC2FullAccess`
   These are broad-but-bounded (VPC + EC2 only — no IAM, no billing, no S3).
   For tighter control later, replace with a custom policy limited to the exact
   actions your modules use.
4. After creating the user → **Security credentials → Create access key** →
   choose "Application running outside AWS" → copy the **Access key ID** and
   **Secret access key**. You will paste these into `.env` later.

Keep these secret. They are the keys that let the app build infrastructure.

---

## 2. Launch the app host (Ubuntu 24.04 EC2)

1. AWS Console → **EC2 → Launch instance**.
2. Name: `cloudsmith-app`.
3. AMI: **Ubuntu Server 24.04 LTS** (x86_64).
4. Instance type: **t3.small** (2 GB RAM minimum; if you run larger Ollama
   models, use t3.medium or bigger — local LLMs are memory-hungry).
5. Key pair: create/download one (e.g. `cloudsmith-key.pem`) for SSH.
6. Network settings → **Security group** inbound rules:
   - SSH (22) from **My IP** only.
   - HTTP (80) from Anywhere (0.0.0.0/0).
   - HTTPS (443) from Anywhere (only if using a domain/TLS).
7. Storage: 30 GB gp3 (Terraform + Docker images + Ollama models need room).
8. Launch. Note the **public IPv4 address** (and associate an Elastic IP if you
   want it stable across reboots).

SSH in:
```bash
chmod 600 cloudsmith-key.pem
ssh -i cloudsmith-key.pem ubuntu@YOUR_EC2_PUBLIC_IP
```

---

## 3. Install Docker + Compose on the app host

```bash
sudo apt-get update && sudo apt-get upgrade -y
sudo apt-get install -y ca-certificates curl gnupg

# Docker official repo
sudo install -m 0755 -d /etc/apt/keyrings
curl -fsSL https://download.docker.com/linux/ubuntu/gpg | \
  sudo gpg --dearmor -o /etc/apt/keyrings/docker.gpg
sudo chmod a+r /etc/apt/keyrings/docker.gpg
echo "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.gpg] \
  https://download.docker.com/linux/ubuntu $(. /etc/os-release && echo $VERSION_CODENAME) stable" | \
  sudo tee /etc/apt/sources.list.d/docker.list > /dev/null

sudo apt-get update
sudo apt-get install -y docker-ce docker-ce-cli containerd.io \
  docker-buildx-plugin docker-compose-plugin

# Run docker without sudo (log out/in after)
sudo usermod -aG docker $USER
newgrp docker

docker --version
docker compose version
```

---

## 4. Install Ollama on the host (NOT in a container)

```bash
curl -fsSL https://ollama.com/install.sh | sh
```

Make Ollama listen on all interfaces so the backend container can reach it via
`host.docker.internal`:

```bash
sudo mkdir -p /etc/systemd/system/ollama.service.d
sudo tee /etc/systemd/system/ollama.service.d/override.conf > /dev/null <<'EOF'
[Service]
Environment="OLLAMA_HOST=0.0.0.0:11434"
EOF

sudo systemctl daemon-reload
sudo systemctl restart ollama

# Pull a model (llama3.1 is a reasonable default; ~4.7GB)
ollama pull llama3.1

# Verify
curl http://localhost:11434/api/tags
```

> **Reality check on local models:** small local models are unreliable at the
> strict-JSON, 8-file Terraform contract. For your *first* end-to-end test, I
> strongly recommend pointing `AI_PROVIDER` at a cloud model (Claude or OpenAI)
> to confirm the whole pipeline works, then switch back to Ollama once you know
> the plumbing is sound. The toggle is in step 6.

---

## 5. Copy the application to the host

From your **local machine**, copy the source up (replace path/IP):
```bash
scp -i cloudsmith-key.pem -r ./cloudsmith-ai ubuntu@YOUR_EC2_PUBLIC_IP:~/cloudsmith-ai
```

Or `git clone` it on the host if it's in a repo. Then SSH back in and:
```bash
cd ~/cloudsmith-ai
```

---

## 6. Configure environment

```bash
cp .env.example .env
nano .env
```

Set these values:

```bash
# Use a cloud model for the first test (RECOMMENDED), e.g. Claude:
AI_PROVIDER=claude
ANTHROPIC_API_KEY=sk-ant-...your-key...
ANTHROPIC_MODEL=claude-sonnet-4-5

# ...OR keep Ollama (after confirming the pipeline works):
# AI_PROVIDER=ollama
# OLLAMA_BASE_URL=http://host.docker.internal:11434
# OLLAMA_MODEL=llama3.1

# AWS credentials for the Terraform Runner (from step 1):
AWS_ACCESS_KEY_ID=AKIA...
AWS_SECRET_ACCESS_KEY=...your-secret...
AWS_DEFAULT_REGION=us-east-1

# Leave Azure blank for an AWS-only test.
```

Save and exit (Ctrl+O, Enter, Ctrl+X).

---

## 7. Bring the stack up

```bash
docker compose up -d --build
```

First build takes a few minutes (Terraform CLI download, npm install, Next.js
build). Watch progress:
```bash
docker compose logs -f
```

Verify each layer **in order** (this is how you pinpoint a problem fast):

```bash
# 1. Runner is alive and has Terraform
docker compose exec terraform-runner curl -s http://localhost:8001/health
# expect: {"service":"terraform-runner","status":"ok","terraform_available":true}

# 2. Backend is alive and can reach the runner
curl -s http://localhost/api/health
curl -s http://localhost/api/hello
# expect "runner":"ok"

# 3. Frontend serves
curl -sI http://localhost/ | head -1   # expect 200
```

Now open **http://YOUR_EC2_PUBLIC_IP/** in a browser — you should see the
Project Explorer.

### Common first-run fixes
- `runner: unreachable` → `docker compose logs terraform-runner`; usually still
  building. Wait and retry.
- Ollama unreachable from backend → confirm `OLLAMA_HOST=0.0.0.0:11434` override
  applied and `extra_hosts: host.docker.internal:host-gateway` is in compose
  (it is). Test from inside: `docker compose exec backend curl http://host.docker.internal:11434/api/tags`.
- Frontend build fails on types → ensure `@types/react-dom` is in
  `frontend/package.json` devDependencies (it is in the Phase 5 version).

---

## 8. (Optional) Enable HTTPS with a domain

Skip if testing on the raw IP.

1. Point an A record for `YOUR_DOMAIN` at the EC2 public IP (use an Elastic IP).
2. Edit `nginx/nginx-tls.conf`, replacing `YOUR_DOMAIN`.
3. Obtain a certificate (one-time, using certbot on the host):
   ```bash
   sudo apt-get install -y certbot
   sudo certbot certonly --standalone -d YOUR_DOMAIN   # stop nginx container first if 80 is busy
   ```
4. Mount certs and swap the Nginx config in `docker-compose.yml`:
   ```yaml
   nginx:
     volumes:
       - ./nginx/nginx-tls.conf:/etc/nginx/nginx.conf:ro
       - /etc/letsencrypt:/etc/letsencrypt:ro
       - /var/www/certbot:/var/www/certbot
     ports:
       - "80:80"
       - "443:443"
   ```
5. `docker compose up -d nginx`. Visit `https://YOUR_DOMAIN/`.

---

## 9. Provision real infrastructure (VPC + EC2)

In the browser UI:

1. **Create a project** — name it `vpc-ec2-test`.
2. Open it. In **Chat**, type:
   > Create a VPC with one public subnet and a single t3.micro EC2 instance
   > running Ubuntu in us-east-1.
   Click **Send** to confirm the AI understood, then **Generate TF**.
3. The **Monaco viewer** populates with `versions.tf`, `providers.tf`,
   `variables.tf`, `main.tf`, `outputs.tf`, etc. Review them — especially
   `main.tf` (the actual resources) and `variables.tf` (region, CIDRs, AMI).
4. Run the read-only pipeline, in order, watching the log panel:
   - **fmt** → formats the files.
   - **init** → downloads the AWS provider (first run is slow).
   - **validate** → must say the configuration is valid.
   - **plan** → **READ THIS CAREFULLY.** Confirm it shows roughly: 1 VPC, 1
     subnet, 1 internet gateway/route as needed, 1 EC2 instance — and **0 to
     destroy**. The plan is your safety review.

> If `init` complains about credentials, the AWS keys in `.env` are wrong or the
> runner didn't pick them up. `docker compose restart terraform-runner` after
> fixing `.env`.

---

## 10. Approve and apply

1. Click **apply ⚠**. A confirmation dialog appears — this is the approval gate
   the spec requires. Both the UI *and* the backend independently require
   explicit confirmation; the runner will reject an unconfirmed apply.
2. Confirm. Watch the log panel stream the apply. On success you'll see
   `Apply complete! Resources: N added`.
3. The **Outputs** panel populates (e.g. instance ID, public IP, VPC ID).
4. Verify in the AWS Console → EC2 → Instances, and VPC → Your VPCs. You should
   see the new instance and VPC matching the outputs.

You have now gone from natural language → live AWS infrastructure.

---

## 11. Reopen a previous project

Go back to the Explorer (the root URL). Your project is listed with its status
(`deployed`) and last-deploy time. Click it — chat history, generated Terraform,
and outputs all reload from JSON storage. This satisfies the "reopen previous
projects" requirement.

---

## 12. Destroy the test infrastructure (IMPORTANT — stops billing)

1. In the project, click **destroy ⚠**.
2. Confirm at the dialog (same gate).
3. Watch the log: `Destroy complete! Resources: N destroyed`.
4. Verify in the AWS Console that the EC2 instance and VPC are gone. The Outputs
   panel clears and the project status becomes `destroyed`.

Always destroy test infra when you're done to avoid ongoing EC2 charges.

---

## 13. Stop or remove the app host

- To stop the app temporarily: `docker compose down` on the host.
- To stop billing for the app host itself: **stop or terminate** the
  `cloudsmith-app` EC2 instance in the AWS Console. Terminating also releases
  storage; stopping keeps the disk (small EBS charge) so you can restart later.
- If you created an Elastic IP and terminate the instance, **release the
  Elastic IP** too (unattached EIPs incur a charge).

---

## 14. Switching back to Ollama (after a successful cloud-model test)

Once the pipeline is proven end-to-end:
```bash
nano .env       # set AI_PROVIDER=ollama
docker compose restart backend
```
Re-test generation. If a local model produces malformed Terraform JSON, either
try a larger model (`ollama pull llama3.1:70b` if the host has the RAM) or keep
a cloud provider for generation while using Ollama for chat.

---

## Quick command reference

```bash
docker compose up -d --build      # start / rebuild
docker compose logs -f backend    # tail a service
docker compose restart backend    # reload after .env change
docker compose down               # stop everything
docker compose ps                 # status
```

API smoke test (from the host):
```bash
curl -s http://localhost/api/health
curl -s -X POST http://localhost/api/projects \
  -H 'content-type: application/json' -d '{"name":"smoke","description":""}'
curl -s http://localhost/api/projects
```

---

## Safety recap

- `apply` and `destroy` never run without explicit confirmation — enforced at
  both the UI and backend, and rejected by the runner if unconfirmed.
- The runner only executes a fixed allowlist of Terraform commands; no arbitrary
  shell, no user-supplied flags.
- Always review the **plan** before approving.
- Always **destroy** test infra and stop/terminate unused instances.
