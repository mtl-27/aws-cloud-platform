# ---------------------------------------------------------------------------
# Data: Current AWS account ID (for constructing ECS ARNs without circular deps)
# ---------------------------------------------------------------------------
data "aws_caller_identity" "current" {}

data "aws_region" "current" {}

module "networking" {
  source = "./networking"

  environment          = var.environment
  vpc_cidr             = var.vpc_cidr
  public_subnet_cidrs  = var.public_subnet_cidrs
  private_subnet_cidrs = var.private_subnet_cidrs
  availability_zones   = var.availability_zones
  tags                 = var.tags
}

module "security_groups" {
  source = "./security_groups"

  vpc_id               = module.networking.vpc_id
  environment          = var.environment
  allowed_ingress_cidr = var.allowed_ingress_cidr
  tags                 = var.tags
}

module "ecr" {
  source = "./ecr"

  environment = var.environment
  tags        = var.tags
}

module "dynamodb" {
  source = "./dynamodb"

  environment = var.environment
  tags        = var.tags
}

module "alb" {
  source = "./alb"

  environment           = var.environment
  tags                  = var.tags
  vpc_id                = module.networking.vpc_id
  public_subnet_ids     = module.networking.public_subnet_ids
  alb_security_group_id = module.security_groups.alb_security_group_id
}

module "ecs" {
  source = "./ecs"

  environment                = var.environment
  tags                       = var.tags
  execution_role_arn         = module.iam.ecs_execution_role_arn
  task_role_arn              = module.iam.ecs_task_role_arn
  public_subnet_ids          = module.networking.public_subnet_ids
  ecs_task_security_group_id = module.security_groups.ecs_task_security_group_id
  target_group_arn           = module.alb.target_group_arn
  api_key_secret_arn         = aws_secretsmanager_secret.api_key.arn
  depends_on                 = [module.alb]
}

module "iam" {
  source = "./iam"

  environment        = var.environment
  tags               = var.tags
  github_owner       = var.github_owner
  github_repository  = var.github_repository
  ecr_repository_arn = module.ecr.repository_arn
  dynamodb_table_arn = module.dynamodb.table_arn
  api_key_secret_arn = aws_secretsmanager_secret.api_key.arn
  ecs_cluster_arn    = "arn:aws:ecs:${data.aws_region.current.name}:${data.aws_caller_identity.current.account_id}:cluster/${var.environment}-cloud-platform-cluster"
  ecs_service_arn    = "arn:aws:ecs:${data.aws_region.current.name}:${data.aws_caller_identity.current.account_id}:service/${var.environment}-cloud-platform-cluster/${var.environment}-cloud-platform-service"
}

resource "aws_secretsmanager_secret" "api_key" {
  name                    = var.api_key_secret_name
  description             = "API key used by the Deployment Tracking API"
  recovery_window_in_days = 7

  tags = merge(var.tags, {
    Name = var.api_key_secret_name
  })
}