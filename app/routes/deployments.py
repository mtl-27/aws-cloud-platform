"""Deployment tracking routes.

Endpoints:
- POST /deployments — create a deployment record
- GET /deployments — list deployment records (paginated)
- GET /deployments/{deployment_id} — retrieve one record
- PATCH /deployments/{deployment_id} — update its status

The health endpoint remains independent of DynamoDB.
All deployment endpoints require API key authentication via X-API-Key header.
"""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Path, Query, status

from app.auth import verify_api_key
from app.config import settings
from app.repositories.deployment_repository import (
    DEFAULT_PAGE_LIMIT,
    MAX_PAGE_LIMIT,
    DeploymentRepository,
)
from app.schemas.deployments import (
    DeploymentCreate,
    DeploymentListResponse,
    DeploymentResponse,
    DeploymentUpdate,
)

router = APIRouter(prefix="/deployments", tags=["deployments"], dependencies=[Depends(verify_api_key)])

_repository = DeploymentRepository(
    table_name=settings.dynamodb_table_name,
    region_name=settings.aws_region,
)


@router.post(
    "",
    response_model=DeploymentResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a deployment record",
)
def create_deployment(deployment_in: DeploymentCreate) -> DeploymentResponse:
    """Create a new deployment record.

    The server generates the ID, timestamps, and initial status (PENDING).
    """
    return _repository.create(deployment_in)


@router.get(
    "",
    response_model=DeploymentListResponse,
    summary="List deployment records",
)
def list_deployments(
    limit: Annotated[int, Query(ge=1, le=MAX_PAGE_LIMIT)] = DEFAULT_PAGE_LIMIT,
    next_token: Annotated[str | None, Query(description="Continuation token from previous page")] = None,
) -> DeploymentListResponse:
    """List deployment records with pagination.

    Args:
        limit: Maximum number of items to return (1 to MAX_PAGE_LIMIT).
        next_token: Continuation token from a previous page's next_token field.
    """
    from app.repositories.deployment_repository import DeploymentRepository

    exclusive_start_key = None
    if next_token is not None:
        try:
            exclusive_start_key = DeploymentRepository._decode_continuation_key(next_token)
        except ValueError:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid continuation token",
            )

    return _repository.list(limit=limit, exclusive_start_key=exclusive_start_key)


@router.get(
    "/{deployment_id}",
    response_model=DeploymentResponse,
    summary="Retrieve a deployment record",
)
def get_deployment(
    deployment_id: str = Path(..., description="Deployment record UUID"),
) -> DeploymentResponse:
    """Retrieve a single deployment record by ID."""
    record = _repository.get(deployment_id)
    if record is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Deployment {deployment_id} not found",
        )
    return record


@router.patch(
    "/{deployment_id}",
    response_model=DeploymentResponse,
    summary="Update a deployment status",
)
def update_deployment_status(
    deployment_in: DeploymentUpdate,
    deployment_id: str = Path(..., description="Deployment record UUID"),
) -> DeploymentResponse:
    """Update the status of an existing deployment record."""
    record = _repository.update_status(deployment_id, deployment_in)
    if record is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Deployment {deployment_id} not found",
        )
    return record