variable "environment" {
  description = "Environment name used for resource naming and tagging"
  type        = string
  default     = "dev"
}

variable "tags" {
  description = "Common tags applied to all resources"
  type        = map(string)
  default     = {}
}

variable "github_owner" {
  description = "GitHub repository owner"
  type        = string
  default     = "mtl-27"
}

variable "github_repository" {
  description = "GitHub repository name"
  type        = string
  default     = "aws-cloud-platform"
}

variable "dynamodb_table_arn" {
  description = "ARN of the DynamoDB table for ECS task role permissions. Set after the DynamoDB table is created."
  type        = string
  default     = null
}

variable "ecr_repository_arn" {
  description = "ARN of the ECR repository for GitHub Actions deployment permissions"
  type        = string
}

variable "ecs_cluster_arn" {
  description = "ARN of the ECS cluster for GitHub Actions deployment permissions. Set after the ECS cluster is created."
  type        = string
  default     = null
}

variable "ecs_service_arn" {
  description = "ARN of the ECS service for GitHub Actions deployment permissions. Set after the ECS service is created."
  type        = string
  default     = null
}

variable "api_key_secret_arn" {
  description = "ARN of the Secrets Manager secret containing the API key"
  type        = string
}