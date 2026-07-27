terraform {
  required_version = ">= 1.5"

  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.0"
    }
  }

  # A real environment points this at an S3 bucket + DynamoDB lock table so
  # state is shared and locked, not sitting on one developer's laptop. Left
  # as the local backend here since this environment has never actually
  # been applied — see docs/adr/0010-terraform-written-not-applied.md.
  # backend "s3" {
  #   bucket         = "meridian-terraform-state"
  #   key            = "dev/terraform.tfstate"
  #   region         = "us-east-1"
  #   dynamodb_table = "meridian-terraform-locks"
  #   encrypt        = true
  # }
}

provider "aws" {
  region = var.aws_region
  default_tags {
    tags = local.tags
  }
}

locals {
  name = "meridian-${var.environment}"
  tags = {
    Project     = "meridian"
    Environment = var.environment
    ManagedBy   = "terraform"
  }
}

module "vpc" {
  source = "../../modules/vpc"

  name     = local.name
  vpc_cidr = var.vpc_cidr
  tags     = local.tags
}

module "eks" {
  source = "../../modules/eks"

  name                = local.name
  kubernetes_version  = var.kubernetes_version
  public_subnet_ids   = module.vpc.public_subnet_ids
  private_subnet_ids  = module.vpc.private_subnet_ids
  node_instance_types = var.node_instance_types
  node_desired_size   = var.node_desired_size
  tags                = local.tags
}

module "rds" {
  source = "../../modules/rds"

  name                      = local.name
  vpc_id                    = module.vpc.vpc_id
  private_subnet_ids        = module.vpc.private_subnet_ids
  allowed_security_group_id = data.aws_eks_cluster.this.vpc_config[0].cluster_security_group_id
  instance_class            = var.rds_instance_class
  multi_az                  = var.environment == "prod"
  deletion_protection       = var.environment == "prod"
  tags                      = local.tags
}

module "elasticache" {
  source = "../../modules/elasticache"

  name                      = local.name
  vpc_id                    = module.vpc.vpc_id
  private_subnet_ids        = module.vpc.private_subnet_ids
  allowed_security_group_id = data.aws_eks_cluster.this.vpc_config[0].cluster_security_group_id
  node_type                 = var.redis_node_type
  tags                      = local.tags
}

module "iam" {
  source = "../../modules/iam"

  name              = local.name
  oidc_provider_arn = module.eks.oidc_provider_arn
  oidc_provider_url = module.eks.oidc_provider_url
  namespace         = "meridian"
  secret_arns       = [module.rds.secret_arn]
  tags              = local.tags
}

# core-api reads accounts.institution_id / holdings via Postgres directly;
# statement/net-worth exports and Plaid webhook payload archival go to S3.
resource "aws_s3_bucket" "archival" {
  bucket = "${local.name}-archival"
  tags   = local.tags
}

resource "aws_s3_bucket_server_side_encryption_configuration" "archival" {
  bucket = aws_s3_bucket.archival.id
  rule {
    apply_server_side_encryption_by_default {
      sse_algorithm = "aws:kms"
    }
  }
}

data "aws_eks_cluster" "this" {
  name       = module.eks.cluster_name
  depends_on = [module.eks]
}
