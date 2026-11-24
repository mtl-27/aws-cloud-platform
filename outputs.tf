output "vpc_id" {
  description = "The ID of the custom VPC"
  value       = module.networking.vpc_id
}

output "vpc_cidr" {
  description = "The IPv4 CIDR block of the custom VPC"
  value       = module.networking.vpc_cidr
}

output "public_subnet_ids" {
  description = "The IDs of the public subnets"
  value       = module.networking.public_subnet_ids
}

output "private_subnet_ids" {
  description = "The IDs of the private subnets"
  value       = module.networking.private_subnet_ids
}

output "internet_gateway_id" {
  description = "The ID of the Internet Gateway"
  value       = module.networking.internet_gateway_id
}

output "dynamodb_vpc_endpoint_id" {
  description = "The ID of the DynamoDB Gateway VPC Endpoint"
  value       = module.networking.dynamodb_vpc_endpoint_id
}

output "dynamodb_vpc_endpoint_prefix_list_id" {
  description = "The prefix list ID associated with the DynamoDB VPC Endpoint"
  value       = module.networking.dynamodb_vpc_endpoint_prefix_list_id
}

output "alb_dns_name" {
  description = "The DNS name of the Application Load Balancer"
  value       = module.alb.alb_dns_name
}

output "ecs_cluster_name" {
  description = "The name of the ECS cluster"
  value       = module.ecs.cluster_name
}

output "ecs_service_name" {
  description = "The name of the ECS service"
  value       = module.ecs.service_name
}

output "dynamodb_table_name" {
  description = "The name of the DynamoDB table"
  value       = module.dynamodb.table_name
}

output "ecr_repository_url" {
  description = "The URL of the ECR repository"
  value       = module.ecr.repository_url
}

output "api_key_secret_name" {
  description = "Name of the Secrets Manager secret used by ECS for API_KEY"
  value       = aws_secretsmanager_secret.api_key.name
}