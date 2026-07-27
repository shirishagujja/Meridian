terraform {
  required_version = ">= 1.5"

  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.0"
    }
  }

  # Local state is a deliberate choice for a single-operator portfolio
  # deployment — there's no team to coordinate locking with. Revisit if
  # that ever changes (see the commented S3 backend in envs/dev/main.tf
  # for the pattern).
}

provider "aws" {
  region  = var.aws_region
  profile = var.aws_profile

  default_tags {
    tags = local.tags
  }
}

locals {
  name = var.name
  tags = {
    Project     = "meridian"
    Environment = "portfolio-demo"
    ManagedBy   = "terraform"
  }
}

# --- Network: reuse the account's default VPC. This deployment doesn't ---
# --- justify a dedicated VPC — it's one box, and the security boundary ---
# --- that matters is the security group, not network isolation.       ---

data "aws_vpc" "default" {
  default = true
}

data "aws_subnets" "default" {
  filter {
    name   = "vpc-id"
    values = [data.aws_vpc.default.id]
  }
  filter {
    name   = "default-for-az"
    values = ["true"]
  }
}

data "aws_ami" "ubuntu" {
  most_recent = true
  owners      = ["099720109477"] # Canonical

  filter {
    name   = "name"
    values = ["ubuntu/images/hvm-ssd/ubuntu-jammy-22.04-amd64-server-*"]
  }
  filter {
    name   = "virtualization-type"
    values = ["hvm"]
  }
}

# --- Security group: 80/443 in, nothing else. No SSH port at all — ---
# --- access is via SSM Session Manager, which needs no inbound rule. ---

resource "aws_security_group" "web" {
  name        = "${local.name}-web"
  description = "Meridian portfolio host: HTTP/HTTPS only, no SSH, no direct DB/cache/broker/observability access"
  vpc_id      = data.aws_vpc.default.id

  ingress {
    description = "HTTP (redirects to HTTPS once a cert exists)"
    from_port   = 80
    to_port     = 80
    protocol    = "tcp"
    cidr_blocks = ["0.0.0.0/0"]
  }

  ingress {
    description = "HTTPS"
    from_port   = 443
    to_port     = 443
    protocol    = "tcp"
    cidr_blocks = ["0.0.0.0/0"]
  }

  egress {
    description = "Docker pulls, Plaid/OpenAI/market-data APIs, Lets Encrypt, SSM"
    from_port   = 0
    to_port     = 0
    protocol    = "-1"
    cidr_blocks = ["0.0.0.0/0"]
  }

  tags = local.tags
}

# --- IAM: only what SSM Session Manager needs. No S3, no Secrets ---
# --- Manager, no broad permissions — secrets are created directly on ---
# --- the host over an SSM session, never through an AWS API the role ---
# --- would need permission for.                                     ---

resource "aws_iam_role" "instance" {
  name = "${local.name}-ec2"
  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect    = "Allow"
      Principal = { Service = "ec2.amazonaws.com" }
      Action    = "sts:AssumeRole"
    }]
  })
  tags = local.tags
}

resource "aws_iam_role_policy_attachment" "ssm" {
  role       = aws_iam_role.instance.name
  policy_arn = "arn:aws:iam::aws:policy/AmazonSSMManagedInstanceCore"
}

resource "aws_iam_instance_profile" "instance" {
  name = "${local.name}-ec2"
  role = aws_iam_role.instance.name
}

# --- The instance itself ---------------------------------------------

resource "aws_instance" "this" {
  ami                    = data.aws_ami.ubuntu.id
  instance_type          = var.instance_type
  subnet_id              = data.aws_subnets.default.ids[0]
  vpc_security_group_ids = [aws_security_group.web.id]
  iam_instance_profile   = aws_iam_instance_profile.instance.name

  # No key_name — SSM Session Manager is the only access path (requirement 5).

  root_block_device {
    volume_type           = "gp3"
    volume_size           = var.root_volume_size_gb
    encrypted             = true
    delete_on_termination = true
    tags                  = merge(local.tags, { Name = "${local.name}-root" })
  }

  metadata_options {
    http_tokens   = "required" # IMDSv2 only
    http_endpoint = "enabled"
  }

  user_data                   = file("${path.module}/user_data.sh.tftpl")
  user_data_replace_on_change = true

  tags = merge(local.tags, { Name = local.name })
}

resource "aws_eip" "this" {
  instance = aws_instance.this.id
  domain   = "vpc"
  tags     = merge(local.tags, { Name = "${local.name}-eip" })
}

# --- Cost guardrail: email the moment spend crosses the threshold, ---
# --- and again at forecasted-to-exceed. Doesn't stop anything by   ---
# --- itself — it's a tripwire, not a hard cap.                     ---

resource "aws_budgets_budget" "monthly" {
  name         = "${local.name}-monthly"
  budget_type  = "COST"
  limit_amount = tostring(var.monthly_budget_usd)
  limit_unit   = "USD"
  time_unit    = "MONTHLY"

  notification {
    comparison_operator        = "GREATER_THAN"
    threshold                  = 80
    threshold_type             = "PERCENTAGE"
    notification_type          = "ACTUAL"
    subscriber_email_addresses = [var.alert_email]
  }

  notification {
    comparison_operator        = "GREATER_THAN"
    threshold                  = 100
    threshold_type             = "PERCENTAGE"
    notification_type          = "FORECASTED"
    subscriber_email_addresses = [var.alert_email]
  }
}

# --- DNS: only created if you hand me a domain. Off by default. ---

resource "aws_route53_zone" "this" {
  count = var.domain_name != "" && var.route53_zone_id == "" ? 1 : 0
  name  = var.domain_name
  tags  = local.tags
}

locals {
  zone_id = var.domain_name == "" ? "" : (var.route53_zone_id != "" ? var.route53_zone_id : aws_route53_zone.this[0].id)
}

resource "aws_route53_record" "this" {
  count   = var.domain_name != "" ? 1 : 0
  zone_id = local.zone_id
  name    = var.domain_name
  type    = "A"
  ttl     = 300
  records = [aws_eip.this.public_ip]
}
