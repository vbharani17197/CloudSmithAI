# ---------------------------------------------------------------------------
# EC2 app instance in a PRIVATE subnet, with a dedicated EBS data volume.
# Single instance (desired=min=max=1) per chosen architecture.
# ---------------------------------------------------------------------------

resource "aws_launch_template" "app" {
  name_prefix   = "${local.name}-lt-"
  image_id      = data.aws_ami.ubuntu.id
  instance_type = var.instance_type
  key_name      = var.key_pair_name

  iam_instance_profile {
    arn = aws_iam_instance_profile.app.arn
  }

  vpc_security_group_ids = [aws_security_group.app.id]

  user_data = base64encode(templatefile("${path.module}/scripts/user_data.sh.tftpl", {
    region       = var.region
    secret_name  = aws_secretsmanager_secret.app.name
    app_repo_url = var.app_repo_url
  }))

  metadata_options {
    http_tokens   = "required" # IMDSv2 only
    http_endpoint = "enabled"
  }

  tag_specifications {
    resource_type = "instance"
    tags          = { Name = "${local.name}-app" }
  }
}

resource "aws_autoscaling_group" "app" {
  name                      = "${local.name}-asg"
  min_size                  = 1
  max_size                  = 1
  desired_capacity          = 1
  vpc_zone_identifier       = aws_subnet.private[*].id
  target_group_arns         = [aws_lb_target_group.app.arn]
  health_check_type         = "ELB"
  health_check_grace_period = 300

  launch_template {
    id      = aws_launch_template.app.id
    version = "$Latest"
  }

  tag {
    key                 = "Name"
    value               = "${local.name}-app"
    propagate_at_launch = true
  }

  # Keep the EBS data volume across instance replacement by NOT putting
  # persistent data on the root volume. The data EBS is managed separately
  # and re-attached; see ebs.tf.
  instance_refresh {
    strategy = "Rolling"
  }
}

# ---- Dedicated EBS data volume (persistent, snapshot-backed) ----
resource "aws_ebs_volume" "data" {
  availability_zone = local.azs[0]
  size              = var.data_volume_size
  type              = "gp3"
  encrypted         = true
  tags              = { Name = "${local.name}-data" }
}
