# ---------------------------------------------------------------------------
# Application Load Balancer
# ---------------------------------------------------------------------------
resource "aws_lb" "main" {
  name                       = "${var.environment}-cloud-platform-alb"
  internal                   = false
  load_balancer_type         = "application"
  security_groups            = [var.alb_security_group_id]
  subnets                    = var.public_subnet_ids
  enable_deletion_protection = false

  tags = merge(var.tags, {
    Name = "${var.environment}-cloud-platform-alb"
  })
}

# ---------------------------------------------------------------------------
# ALB Target Group
# ---------------------------------------------------------------------------
resource "aws_lb_target_group" "main" {
  name        = "${var.environment}-cloud-platform-tg"
  port        = 8000
  protocol    = "HTTP"
  target_type = "ip"
  vpc_id      = var.vpc_id

  health_check {
    path                = "/health"
    protocol            = "HTTP"
    matcher             = "200"
    healthy_threshold   = 2
    unhealthy_threshold = 3
    interval            = 30
    timeout             = 5
  }

  tags = merge(var.tags, {
    Name = "${var.environment}-cloud-platform-tg"
  })
}

# ---------------------------------------------------------------------------
# ALB HTTP Listener
# ---------------------------------------------------------------------------
resource "aws_lb_listener" "main" {
  load_balancer_arn = aws_lb.main.arn
  port              = "80"
  protocol          = "HTTP"

  default_action {
    target_group_arn = aws_lb_target_group.main.arn
    type             = "forward"
  }
}