variable "name" {
  type        = string
  description = "Prefix for resource names, e.g. \"meridian-dev\""
}

variable "vpc_cidr" {
  type    = string
  default = "10.20.0.0/16"
}

variable "tags" {
  type    = map(string)
  default = {}
}
