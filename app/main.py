"""AWS Cloud Platform API - FastAPI application entry point."""

from fastapi import FastAPI

from app.config import settings
from app.routes.deployments import router as deployments_router
from app.routes.health import router as health_router


def create_app() -> FastAPI:
    """Application factory for the AWS Cloud Platform API."""
    app = FastAPI(
        title="AWS Cloud Platform API",
        description=(
            "A resume-worthy AWS Cloud Infrastructure project built with "
            "Python FastAPI, Docker, ECS Fargate, ECR, ALB, DynamoDB, "
            "and Terraform with GitHub Actions OIDC."
        ),
        version="1.0.0",
    )

    app.include_router(health_router)
    app.include_router(deployments_router)

    return app


app = create_app()