variable "environment" {
  description = "Environment name used for resource naming and tagging"
  type        = string
}

variable "vpc_cidr" {
  description = "IPv4 CIDR block for the custom VPC"
  type        = string
}

variable "public_subnet_cidrs" {
  description = "List of IPv4 CIDR blocks for public subnets"
  type        = list(string)
}

variable "private_subnet_cidrs" {
  description = "List of IPv4 CIDR blocks for private subnets"
  type        = list(string)
}

variable "availability_zones" {
  description = "List of availability zones in ap-south-1"
  type        = list(string)
}

variable "tags" {
  description = "Common tags applied to all resources"
  type        = map(string)
  default     = {}
}