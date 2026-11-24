# ---------------------------------------------------------------------------
# Private ECR Repository
# ---------------------------------------------------------------------------
resource "aws_ecr_repository" "api" {
  name                 = "${var.environment}-cloud-platform-api"
  image_tag_mutability = "IMMUTABLE"
  force_delete         = true

  image_scanning_configuration {
    scan_on_push = true
  }

  tags = merge(var.tags, {
    Name = "${var.environment}-cloud-platform-api"
  })
}

# ---------------------------------------------------------------------------
# ECR Lifecycle Policy — retain only the 5 most recently pushed images
# ---------------------------------------------------------------------------
resource "aws_ecr_lifecycle_policy" "api" {
  repository = aws_ecr_repository.api.name

  policy = jsonencode({
    rules = [
      {
        rulePriority = 1
        description  = "Retain only the 5 most recently pushed images"
        selection = {
          tagStatus   = "any"
          countType   = "imageCountMoreThan"
          countNumber = 5
        }
        action = {
          type = "expire"
        }
      }
    ]
  })
}