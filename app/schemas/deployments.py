"""Pydantic schemas for deployment records."""

from datetime import UTC, datetime
from uuid import UUID, uuid4

from pydantic import BaseModel, Field, field_validator


class DeploymentBase(BaseModel):
    """Shared fields for deployment records."""

    environment: str = Field(
        ...,
        description="Deployment environment",
        min_length=1,
        max_length=20,
    )
    image_tag: str = Field(
        ...,
        description="Docker image tag",
        min_length=1,
        max_length=255,
    )
    version: str = Field(
        ...,
        description="Application version",
        min_length=1,
        max_length=100,
    )
    status: str = Field(
        default="PENDING",
        description="Deployment status",
        min_length=1,
        max_length=20,
    )

    @field_validator("environment")
    @classmethod
    def validate_environment(cls, value: str) -> str:
        allowed = {"dev", "staging", "production"}
        if value not in allowed:
            raise ValueError(f"environment must be one of: {', '.join(sorted(allowed))}")
        return value

    @field_validator("status")
    @classmethod
    def validate_status(cls, value: str) -> str:
        allowed = {"PENDING", "IN_PROGRESS", "SUCCESS", "FAILED"}
        if value not in allowed:
            raise ValueError(f"status must be one of: {', '.join(sorted(allowed))}")
        return value


class DeploymentCreate(DeploymentBase):
    """Request schema for creating a deployment record."""

    pass


class DeploymentUpdate(BaseModel):
    """Request schema for updating a deployment status."""

    status: str = Field(
        ...,
        description="New deployment status",
        min_length=1,
        max_length=20,
    )

    @field_validator("status")
    @classmethod
    def validate_status(cls, value: str) -> str:
        allowed = {"PENDING", "IN_PROGRESS", "SUCCESS", "FAILED"}
        if value not in allowed:
            raise ValueError(f"status must be one of: {', '.join(sorted(allowed))}")
        return value


class DeploymentResponse(DeploymentBase):
    """Response schema for a deployment record."""

    id: UUID
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class DeploymentListResponse(BaseModel):
    """Paginated response schema for listing deployment records."""

    items: list[DeploymentResponse]
    next_token: str | None = None


def utc_now_iso() -> str:
    """Return the current UTC time as an ISO 8601 string."""
    return datetime.now(UTC).isoformat()


def new_deployment_id() -> UUID:
    """Generate a new UUID for a deployment record."""
    return uuid4()