variable "name" {
  type = string
}

variable "oidc_provider_arn" {
  type = string
}

variable "oidc_provider_url" {
  type = string
}

variable "namespace" {
  type    = string
  default = "meridian"
}

variable "service_account_name" {
  type    = string
  default = "core-api"
}

variable "secret_arns" {
  type        = list(string)
  description = "Secrets Manager ARNs core-api is allowed to read (DB URL, Plaid keys, etc.)"
}

variable "tags" {
  type    = map(string)
  default = {}
}
