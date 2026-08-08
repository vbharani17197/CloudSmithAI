output "alb_dns_name" {
  description = "Public DNS of the load balancer"
  value       = aws_lb.app.dns_name
}

output "app_url" {
  value = local.enable_https ? "https://${var.domain_name}" : "http://${aws_lb.app.dns_name}"
}

output "vpc_id" {
  value = aws_vpc.main.id
}

output "data_volume_id" {
  value = aws_ebs_volume.data.id
}

output "secret_name" {
  value = aws_secretsmanager_secret.app.name
}

output "asg_name" {
  value = aws_autoscaling_group.app.name
}
