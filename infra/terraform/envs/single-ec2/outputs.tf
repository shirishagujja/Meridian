output "public_ip" {
  value = aws_eip.this.public_ip
}

output "instance_id" {
  value = aws_instance.this.id
}

output "url" {
  value = var.domain_name != "" ? "https://${var.domain_name}" : "http://${aws_eip.this.public_ip}"
}

output "connect_command" {
  value = "aws ssm start-session --target ${aws_instance.this.id} --profile ${var.aws_profile} --region ${var.aws_region}"
}

output "route53_name_servers" {
  value       = var.domain_name != "" && var.route53_zone_id == "" ? aws_route53_zone.this[0].name_servers : []
  description = "If a new zone was created, point your domain registrar at these."
}
