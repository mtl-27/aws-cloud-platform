variable "vpc_id" {
  description = "The ID of the VPC in which to create the security groups"
  type        = string
}

variable "allowed_ingress_cidr" {
  description = "Public IPv4 CIDR allowed to access the ALB over HTTP"
  type        = string
}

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