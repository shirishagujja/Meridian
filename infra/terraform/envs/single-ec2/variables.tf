variable "aws_profile" {
  type        = string
  default     = "meridian"
  description = "AWS CLI/SSO profile to use — never long-lived IAM user keys."
}

variable "aws_region" {
  type    = string
  default = "us-east-1"
}

variable "name" {
  type    = string
  default = "meridian-portfolio"
}

variable "instance_type" {
  type        = string
  default     = "t3.large"
  description = <<-EOT
    t3.large (2 vCPU, 8GiB) is the sized default — see docs/adr/0011 for the
    measured-memory justification. Do not drop to t3.medium (4GiB) without
    re-doing that math; at last measurement the safe resource-limit sum
    already exceeds 4GiB before OS overhead.
  EOT
}

variable "root_volume_size_gb" {
  type    = number
  default = 40
}

variable "alert_email" {
  type        = string
  description = "Where AWS Budgets sends the cost-threshold notification."
}

variable "monthly_budget_usd" {
  type    = number
  default = 80
}

variable "domain_name" {
  type        = string
  default     = ""
  description = "Leave empty to skip Route 53 entirely and use the Elastic IP directly."
}

variable "route53_zone_id" {
  type        = string
  default     = ""
  description = "Existing hosted zone ID, if domain_name is already delegated elsewhere. Leave empty to create a new zone."
}
