"""Health check route for the AWS Cloud Platform API.

This endpoint is intentionally independent of DynamoDB so that a temporary
database outage does not cause ALB health check failures.
"""

from fastapi import APIRouter

router = APIRouter()


@router.get("/health", status_code=200)
def health_check() -> dict:
    """Return the health status of the application.

    Returns:
        dict: A JSON object with status and service name.
    """
    return {
        "status": "healthy",
        "service": "aws-cloud-platform-api",
    }