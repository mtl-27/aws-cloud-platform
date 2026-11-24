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

variable "execution_role_arn" {
  description = "ARN of the ECS task execution role from the IAM module"
  type        = string
}

variable "task_role_arn" {
  description = "ARN of the ECS task role from the IAM module"
  type        = string
}

variable "container_image" {
  description = "Docker image URI for the FastAPI container (placeholder until ECR image is built)"
  type        = string
  default     = "public.ecr.aws/docker/library/python:3.12-slim"
}

variable "public_subnet_ids" {
  description = "List of public subnet IDs for ECS task placement"
  type        = list(string)
}

variable "ecs_task_security_group_id" {
  description = "The ID of the ECS task security group"
  type        = string
}

variable "target_group_arn" {
  description = "The ARN of the ALB target group for ECS service attachment"
  type        = string
}

variable "desired_count" {
  description = "Number of ECS tasks to run. Set to 0 for initial infrastructure creation, then 1 after image is deployed."
  type        = number
  default     = 0
}

variable "api_key_secret_arn" {
  description = "ARN of the Secrets Manager secret injected into ECS as API_KEY"
  type        = string
}