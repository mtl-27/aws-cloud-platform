output "alb_security_group_id" {
  description = "The ID of the ALB security group"
  value       = aws_security_group.alb.id
}

output "ecs_task_security_group_id" {
  description = "The ID of the ECS task security group"
  value       = aws_security_group.ecs_task.id
}