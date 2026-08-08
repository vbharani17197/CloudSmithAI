terraform {
  required_version = ">= 1.5"

  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.0"
    }
  }

  # Remote state backend. Fill in after running ./bootstrap.
  # Values come from the bootstrap outputs.
  backend "s3" {
    # bucket         = "cloudsmith-tfstate-CHANGE-ME-12345"
    # key            = "cloudsmith/app/terraform.tfstate"
    # region         = "us-east-1"
    # dynamodb_table = "cloudsmith-tf-lock"
    # encrypt        = true
  }
}

provider "aws" {
  region = var.region
  default_tags {
    tags = {
      Project   = "CloudSmith-AI"
      ManagedBy = "Terraform"
      Env       = var.environment
    }
  }
}
