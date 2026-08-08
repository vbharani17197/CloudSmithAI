variable "region" {
  type    = string
  default = "us-east-1"
}

variable "environment" {
  type    = string
  default = "sandbox"
}

variable "vpc_cidr" {
  type    = string
  default = "10.20.0.0/16"
}

variable "az_count" {
  description = "Number of AZs to spread subnets across (ALB needs >= 2)"
  type        = number
  default     = 2
}

variable "instance_type" {
  type    = string
  default = "t3.small"
}

variable "data_volume_size" {
  description = "EBS data volume size in GiB (holds data/, workspaces/, state)"
  type        = number
  default     = 30
}

variable "key_pair_name" {
  description = "Existing EC2 key pair for SSH access"
  type        = string
}

variable "ssh_ingress_cidr" {
  description = "CIDR allowed to SSH to the instance (your IP/32)"
  type        = string
}

variable "domain_name" {
  description = "Domain for the ALB (leave empty to use ALB DNS only, HTTP)"
  type        = string
  default     = ""
}

variable "acm_certificate_arn" {
  description = "ACM cert ARN for HTTPS on the ALB (required if domain_name set)"
  type        = string
  default     = ""
}

variable "budget_limit_usd" {
  description = "Monthly budget alarm threshold in USD"
  type        = number
  default     = 50
}

variable "alarm_email" {
  description = "Email to receive CloudWatch/budget alarms"
  type        = string
}

variable "app_repo_url" {
  description = "Git URL of the CloudSmith app (cloned by user-data)"
  type        = string
  default     = ""
}
