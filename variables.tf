variable "environment" {
  description = "Environment name used for resource naming and tagging"
  type        = string
  default     = "dev"
}

variable "vpc_cidr" {
  description = "IPv4 CIDR block for the custom VPC"
  type        = string
  default     = "10.0.0.0/16"
}

variable "allowed_ingress_cidr" {
  description = "Public IPv4 CIDR allowed to access the ALB over HTTP"
  type        = string
}

variable "public_subnet_cidrs" {
  description = "List of IPv4 CIDR blocks for public subnets"
  type        = list(string)
  default = [
    "10.0.1.0/24",
    "10.0.2.0/24",
  ]
}

variable "private_subnet_cidrs" {
  description = "List of IPv4 CIDR blocks for private subnets"
  type        = list(string)
  default = [
    "10.0.3.0/24",
    "10.0.4.0/24",
  ]
}

variable "availability_zones" {
  description = "List of availability zones in ap-south-1"
  type        = list(string)
  default = [
    "ap-south-1a",
    "ap-south-1b",
  ]
}

variable "tags" {
  description = "Common tags applied to all resources"
  type        = map(string)
  default = {
    Project   = "resume-aws-cloud-platform"
    ManagedBy = "terraform"
  }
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

variable "api_key_secret_name" {
  description = "Name of the AWS Secrets Manager secret that stores the API key"
  type        = string
  default     = "dev-cloud-platform-api-key"
}