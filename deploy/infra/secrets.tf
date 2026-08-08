# ---------------------------------------------------------------------------
# Secrets Manager: holds the app .env contents (AI keys + cloud creds the
# app uses to provision infra). Instance reads this at boot instead of a
# plaintext .env on disk.
# ---------------------------------------------------------------------------

resource "aws_secretsmanager_secret" "app" {
  name        = "${local.name}-app-env"
  description = "CloudSmith AI environment (.env) values"
}

# Placeholder version. Populate the real values via the AWS console/CLI
# after apply (do NOT commit secrets to Terraform).
resource "aws_secretsmanager_secret_version" "app" {
  secret_id = aws_secretsmanager_secret.app.id
  secret_string = jsonencode({
    AI_PROVIDER           = "claude"
    ANTHROPIC_API_KEY     = "REPLACE_ME"
    ANTHROPIC_MODEL       = "claude-sonnet-4-5"
    AWS_ACCESS_KEY_ID     = "REPLACE_ME"
    AWS_SECRET_ACCESS_KEY = "REPLACE_ME"
    AWS_DEFAULT_REGION    = var.region
  })

  lifecycle {
    ignore_changes = [secret_string] # so manual edits aren't reverted
  }
}
