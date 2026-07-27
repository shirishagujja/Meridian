terraform {
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.0"
    }
  }
}

# IRSA: the core-api pod's Kubernetes service account assumes this role
# directly via the EKS OIDC provider — no long-lived AWS access keys stored
# in a Secret, and CloudTrail shows exactly which pod did what.
data "aws_iam_policy_document" "assume_role" {
  statement {
    effect  = "Allow"
    actions = ["sts:AssumeRoleWithWebIdentity"]

    principals {
      type        = "Federated"
      identifiers = [var.oidc_provider_arn]
    }

    condition {
      test     = "StringEquals"
      variable = "${var.oidc_provider_url}:sub"
      values   = ["system:serviceaccount:${var.namespace}:${var.service_account_name}"]
    }

    condition {
      test     = "StringEquals"
      variable = "${var.oidc_provider_url}:aud"
      values   = ["sts.amazonaws.com"]
    }
  }
}

resource "aws_iam_role" "core_api" {
  name               = "${var.name}-core-api-irsa"
  assume_role_policy = data.aws_iam_policy_document.assume_role.json
  tags               = var.tags
}

data "aws_iam_policy_document" "core_api_permissions" {
  statement {
    sid       = "ReadAppSecrets"
    effect    = "Allow"
    actions   = ["secretsmanager:GetSecretValue"]
    resources = var.secret_arns
  }

  statement {
    sid    = "EnvelopeEncryption"
    effect = "Allow"
    actions = [
      "kms:Decrypt",
      "kms:GenerateDataKey",
    ]
    resources = [aws_kms_key.encryption.arn]
  }
}

resource "aws_iam_role_policy" "core_api" {
  name   = "${var.name}-core-api-permissions"
  role   = aws_iam_role.core_api.id
  policy = data.aws_iam_policy_document.core_api_permissions.json
}

# Plaid access tokens' real envelope-encryption key (see
# docs/adr/0006-local-envelope-encryption-stand-in.md — this is the thing
# that ADR says replaces the local Fernet key in production).
resource "aws_kms_key" "encryption" {
  description             = "Envelope encryption key for Plaid access tokens"
  deletion_window_in_days = 30
  enable_key_rotation     = true
  tags                    = var.tags
}
