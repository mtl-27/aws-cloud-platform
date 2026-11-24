# ---------------------------------------------------------------------------
# ALB Security Group
# ---------------------------------------------------------------------------
resource "aws_security_group" "alb" {
  name        = "${var.environment}-alb-sg"
  description = "Security group for the internet-facing Application Load Balancer"
  vpc_id      = var.vpc_id

  tags = merge(var.tags, {
    Name = "${var.environment}-alb-sg"
  })
}

# ---------------------------------------------------------------------------
# ECS Task Security Group
# ---------------------------------------------------------------------------
resource "aws_security_group" "ecs_task" {
  name        = "${var.environment}-ecs-task-sg"
  description = "Security group for ECS Fargate tasks running the FastAPI application"
  vpc_id      = var.vpc_id

  tags = merge(var.tags, {
    Name = "${var.environment}-ecs-task-sg"
  })
}

# ---------------------------------------------------------------------------
# ALB Inbound: HTTP from the configured public IPv4 CIDR
# ---------------------------------------------------------------------------
resource "aws_security_group_rule" "alb_inbound_http" {
  type              = "ingress"
  from_port         = 80
  to_port           = 80
  protocol          = "tcp"
  cidr_blocks       = [var.allowed_ingress_cidr]
  security_group_id = aws_security_group.alb.id
}

# ---------------------------------------------------------------------------
# ALB Outbound: TCP 8000 to ECS task security group
# ---------------------------------------------------------------------------
resource "aws_security_group_rule" "alb_outbound_to_ecs" {
  type                     = "egress"
  from_port                = 8000
  to_port                  = 8000
  protocol                 = "tcp"
  security_group_id        = aws_security_group.alb.id
  source_security_group_id = aws_security_group.ecs_task.id
}

# ---------------------------------------------------------------------------
# ECS Task Inbound: TCP 8000 from ALB security group only
# ---------------------------------------------------------------------------
resource "aws_security_group_rule" "ecs_inbound_from_alb" {
  type                     = "ingress"
  from_port                = 8000
  to_port                  = 8000
  protocol                 = "tcp"
  security_group_id        = aws_security_group.ecs_task.id
  source_security_group_id = aws_security_group.alb.id
}

# ---------------------------------------------------------------------------
# ECS Task Outbound: HTTPS to anywhere
# ---------------------------------------------------------------------------
resource "aws_security_group_rule" "ecs_outbound_https" {
  type              = "egress"
  from_port         = 443
  to_port           = 443
  protocol          = "tcp"
  cidr_blocks       = ["0.0.0.0/0"]
  security_group_id = aws_security_group.ecs_task.id
}