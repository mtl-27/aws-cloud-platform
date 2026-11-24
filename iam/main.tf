# ---------------------------------------------------------------------------
# Data: Current AWS account ID (needed for OIDC provider ARN in trust policy)
# ---------------------------------------------------------------------------
data "aws_caller_identity" "current" {}

# ---------------------------------------------------------------------------
# Locals: Conditional ECS policy statements
# ---------------------------------------------------------------------------
# The task definition statement is always included because RegisterTaskDefinition
# creates new ARNs on every revision and DescribeTaskDefinition requires wildcard.
# Service and cluster statements are included only when their ARNs are non-null,
# preventing IAM policy statements with Resource = null.
locals {
  ecs_policy_statements = concat([
    {
      Sid    = "ECSTaskDefinitionActions"
      Effect = "Allow"
      Action = [
        "ecs:RegisterTaskDefinition",
        "ecs:DescribeTaskDefinition",
      ]
      Resource = "*"
    }
    ], var.ecs_service_arn != null ? [
    {
      Sid    = "ECSServiceActions"
      Effect = "Allow"
      Action = [
        "ecs:DescribeServices",
        "ecs:UpdateService",
      ]
      Resource = var.ecs_service_arn
    }
    ] : [], var.ecs_cluster_arn != null ? [
    {
      Sid    = "ECSClusterActions"
      Effect = "Allow"
      Action = [
        "ecs:DescribeClusters",
      ]
      Resource = var.ecs_cluster_arn
    }
  ] : [])
}

# ---------------------------------------------------------------------------
# 1. ECS Task Execution Role
# ---------------------------------------------------------------------------
resource "aws_iam_role" "ecs_execution" {
  name = "${var.environment}-ecs-execution-role"
  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect = "Allow"
        Principal = {
          Service = "ecs-tasks.amazonaws.com"
        }
        Action = "sts:AssumeRole"
      }
    ]
  })

  tags = merge(var.tags, {
    Name = "${var.environment}-ecs-execution-role"
  })
}

# ---------------------------------------------------------------------------
# Attach AWS-managed ECS Task Execution Role Policy
# Grants: ECR image pulls, CloudWatch Logs
# ---------------------------------------------------------------------------
resource "aws_iam_role_policy_attachment" "ecs_execution_managed" {
  role       = aws_iam_role.ecs_execution.name
  policy_arn = "arn:aws:iam::aws:policy/service-role/AmazonECSTaskExecutionRolePolicy"
}

# ---------------------------------------------------------------------------
# 2. ECS Application Task Role
# ---------------------------------------------------------------------------
resource "aws_iam_role" "ecs_task" {
  name = "${var.environment}-ecs-task-role"
  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect = "Allow"
        Principal = {
          Service = "ecs-tasks.amazonaws.com"
        }
        Action = "sts:AssumeRole"
      }
    ]
  })

  tags = merge(var.tags, {
    Name = "${var.environment}-ecs-task-role"
  })
}

# ---------------------------------------------------------------------------
# Custom DynamoDB policy for ECS task role
# The DynamoDB table is always provisioned, so this policy is created unconditionally.
# ---------------------------------------------------------------------------
resource "aws_iam_policy" "ecs_task_dynamodb" {
  name        = "${var.environment}-ecs-task-dynamodb-policy"
  description = "Least-privilege DynamoDB permissions for ECS FastAPI task"

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect = "Allow"
        Action = [
          "dynamodb:GetItem",
          "dynamodb:PutItem",
          "dynamodb:UpdateItem",
          "dynamodb:Query",
          "dynamodb:Scan"
        ]
        Resource = var.dynamodb_table_arn
      }
    ]
  })

  tags = merge(var.tags, {
    Name = "${var.environment}-ecs-task-dynamodb-policy"
  })
}

# ---------------------------------------------------------------------------
# Attach DynamoDB policy to ECS task role
# ---------------------------------------------------------------------------
resource "aws_iam_role_policy_attachment" "ecs_task_dynamodb" {
  role       = aws_iam_role.ecs_task.name
  policy_arn = aws_iam_policy.ecs_task_dynamodb.arn
}

# ---------------------------------------------------------------------------
# ECS task execution Secret Manager permission
# ---------------------------------------------------------------------------
# Secrets injected through ECS are retrieved by the task execution role,
# not the application task role.
resource "aws_iam_policy" "ecs_execution_secrets" {
  name        = "${var.environment}-ecs-execution-secrets-policy"
  description = "Allow ECS task execution to retrieve only the API key secret"

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect   = "Allow"
        Action   = ["secretsmanager:GetSecretValue"]
        Resource = var.api_key_secret_arn
      }
    ]
  })

  tags = merge(var.tags, {
    Name = "${var.environment}-ecs-execution-secrets-policy"
  })
}

resource "aws_iam_role_policy_attachment" "ecs_execution_secrets" {
  role       = aws_iam_role.ecs_execution.name
  policy_arn = aws_iam_policy.ecs_execution_secrets.arn
}

# ---------------------------------------------------------------------------
# 3. GitHub Actions OIDC Provider
# ---------------------------------------------------------------------------
# PREREQUISITE: Before applying, verify no OIDC provider for
# https://token.actions.githubusercontent.com already exists in this AWS account.
# Use: aws iam list-open-id-connect-providers
# If one already exists (created by another project or manually), do NOT apply
# this resource as-is. Either import the existing provider into Terraform state
# or manage it outside Terraform to avoid a "DuplicateProvider" error.
# In provider version 5.100.0, thumbprint_list is optional and may be omitted.
resource "aws_iam_openid_connect_provider" "github" {
  client_id_list = ["sts.amazonaws.com"]
  url            = "https://token.actions.githubusercontent.com"

  tags = merge(var.tags, {
    Name = "${var.environment}-github-actions-oidc"
  })
}

# ---------------------------------------------------------------------------
# 4. GitHub Actions Deployment Role
# ---------------------------------------------------------------------------
resource "aws_iam_role" "github_actions" {
  name = "${var.environment}-github-actions-deploy-role"
  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect = "Allow"
        Principal = {
          Federated = aws_iam_openid_connect_provider.github.arn
        }
        Action = "sts:AssumeRoleWithWebIdentity"
        Condition = {
          StringEquals = {
            "token.actions.githubusercontent.com:aud" = "sts.amazonaws.com"
            "token.actions.githubusercontent.com:sub" = "repo:${var.github_owner}/${var.github_repository}:ref:refs/heads/main"
          }
        }
      }
    ]
  })

  tags = merge(var.tags, {
    Name = "${var.environment}-github-actions-deploy-role"
  })
}

# ---------------------------------------------------------------------------
# 5. GitHub Actions Deployment Permissions Policy
# ---------------------------------------------------------------------------
resource "aws_iam_policy" "github_actions_deployment" {
  name        = "${var.environment}-github-actions-deployment-policy"
  description = "Least-privilege deployment permissions for GitHub Actions OIDC role"

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = concat([
      {
        Sid      = "ECRGetAuthToken"
        Effect   = "Allow"
        Action   = "ecr:GetAuthorizationToken"
        Resource = "*"
      },
      {
        Sid    = "ECRRepositoryPushActions"
        Effect = "Allow"
        Action = [
          "ecr:BatchCheckLayerAvailability",
          "ecr:PutImage",
          "ecr:InitiateLayerUpload",
          "ecr:UploadLayerPart",
          "ecr:CompleteLayerUpload"
        ]
        Resource = var.ecr_repository_arn
      }
      ], local.ecs_policy_statements, [
      {
        Sid    = "IAMPassRoleForECS"
        Effect = "Allow"
        Action = "iam:PassRole"
        Resource = [
          aws_iam_role.ecs_execution.arn,
          aws_iam_role.ecs_task.arn
        ]
        Condition = {
          StringEquals = {
            "iam:PassedToService" = "ecs-tasks.amazonaws.com"
          }
        }
      }
    ])
  })

  tags = merge(var.tags, {
    Name = "${var.environment}-github-actions-deployment-policy"
  })
}

# ---------------------------------------------------------------------------
# Attach deployment policy to GitHub Actions role
# ---------------------------------------------------------------------------
resource "aws_iam_role_policy_attachment" "github_actions_deployment" {
  role       = aws_iam_role.github_actions.name
  policy_arn = aws_iam_policy.github_actions_deployment.arn
}