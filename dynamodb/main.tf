# ---------------------------------------------------------------------------
# DynamoDB Table — On-Demand Billing
# ---------------------------------------------------------------------------
resource "aws_dynamodb_table" "main" {
  name         = "${var.environment}-cloud-platform-data"
  billing_mode = "PAY_PER_REQUEST"
  hash_key     = "id"


  attribute {
    name = "id"
    type = "S"
  }

  # Point-in-time recovery disabled
  point_in_time_recovery {
    enabled = false
  }

  # Deletion protection disabled for disposable learning project
  deletion_protection_enabled = false

  tags = merge(var.tags, {
    Name = "${var.environment}-cloud-platform-data"
  })
}