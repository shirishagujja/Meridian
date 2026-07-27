variable "name" {
  type = string
}

variable "vpc_id" {
  type = string
}

variable "private_subnet_ids" {
  type = list(string)
}

variable "allowed_security_group_id" {
  type        = string
  description = "Security group ID allowed to reach Postgres on 5432 (the EKS node group's SG)"
}

variable "instance_class" {
  type    = string
  default = "db.t4g.micro" # dev-sized; production would size for real load
}

variable "allocated_storage_gb" {
  type    = number
  default = 20
}

variable "max_allocated_storage_gb" {
  type    = number
  default = 100
}

variable "multi_az" {
  type    = bool
  default = false # true in a real prod env; off here to keep dev cost down
}

variable "backup_retention_days" {
  type    = number
  default = 7
}

variable "deletion_protection" {
  type    = bool
  default = false
}

variable "tags" {
  type    = map(string)
  default = {}
}
