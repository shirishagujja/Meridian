output "endpoint" {
  value = aws_db_instance.this.endpoint
}

output "secret_arn" {
  value       = aws_secretsmanager_secret.db_credentials.arn
  description = "Pods read the connection string from here via IRSA, never from a checked-in value"
}
