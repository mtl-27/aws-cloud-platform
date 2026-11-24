"""Tests for deployment tracking API using mocked DynamoDB.

These tests do not require an AWS account, live DynamoDB table, or credentials.
"""

import base64
import json
import os
from datetime import UTC, datetime
from unittest.mock import MagicMock, patch

import pytest
from botocore.exceptions import ClientError
from fastapi.testclient import TestClient

from app.main import create_app
from app.repositories.deployment_repository import DeploymentRepository
from app.routes.deployments import _repository
from app.schemas.deployments import DeploymentCreate, DeploymentUpdate


# Test API key for authentication tests
TEST_API_KEY = "test-api-key-12345"


@pytest.fixture
def client() -> TestClient:
    """Create a FastAPI test client with mocked DynamoDB and API key configured."""
    with patch.dict(os.environ, {"API_KEY": TEST_API_KEY}):
        app = create_app()
        with TestClient(app) as test_client:
            yield test_client


@pytest.fixture
def client_no_api_key() -> TestClient:
    """Create a FastAPI test client with mocked DynamoDB but NO API_KEY configured."""
    with patch.dict(os.environ, {}, clear=False):
        os.environ.pop("API_KEY", None)
        app = create_app()
        with TestClient(app) as test_client:
            yield test_client


def auth_headers(api_key: str = TEST_API_KEY) -> dict:
    """Return headers with valid API key."""
    return {"X-API-Key": api_key}


@pytest.fixture
def mock_dynamodb_client() -> MagicMock:
    """Create a mock DynamoDB client with in-memory storage."""
    # Reset the repository's cached client so the patched mock is used
    _repository._client = None

    store: dict[str, dict] = {}
    client = MagicMock()
    client._test_store = store

    def put_item(TableName, Item):
        pk = Item["id"]["S"]
        store[pk] = dict(Item)
        return {}

    def scan(TableName, **kwargs):
        items = list(store.values())
        limit = kwargs.get("Limit", 20)
        exclusive_start_key = kwargs.get("ExclusiveStartKey")
        start_index = 0
        if exclusive_start_key:
            start_key_id = exclusive_start_key.get("id", {}).get("S", "")
            for i, item in enumerate(items):
                if item.get("id", {}).get("S") == start_key_id:
                    start_index = i + 1
                    break
        page_items = items[start_index : start_index + limit]
        last_key = None
        # Return LastEvaluatedKey only when more records remain after this page
        # Use full DynamoDB primary-key structure: {"id": {"S": "uuid"}}
        if start_index + limit < len(items) and page_items:
            last_key = {"id": page_items[-1]["id"]}
        return {"Items": page_items, "LastEvaluatedKey": last_key}

    def get_item(TableName, Key):
        pk = Key["id"]["S"]
        item = store.get(pk)
        if item is None:
            return {}
        return {"Item": item}

    def update_item(TableName, Key, UpdateExpression, ExpressionAttributeNames, ExpressionAttributeValues, ReturnValues, ConditionExpression=None):
        pk = Key["id"]["S"]
        if pk not in store:
            if ConditionExpression == "attribute_exists(id)":
                raise ClientError(
                    {"Error": {"Code": "ConditionalCheckFailedException", "Message": "The conditional request failed"}},
                    "UpdateItem",
                )
            return {}
        item = store[pk]
        if ":s" in ExpressionAttributeValues:
            item["status"]["S"] = ExpressionAttributeValues[":s"]["S"]
        if ":u" in ExpressionAttributeValues:
            item["updated_at"]["S"] = ExpressionAttributeValues[":u"]["S"]
        store[pk] = item
        return {"Attributes": item}

    client.put_item.side_effect = put_item
    client.scan.side_effect = scan
    client.get_item.side_effect = get_item
    client.update_item.side_effect = update_item

    return client


@patch("app.repositories.deployment_repository.boto3.client")
def test_create_deployment(mock_boto3, client, mock_dynamodb_client):
    """POST /deployments should create a record and return 201."""
    mock_boto3.return_value = mock_dynamodb_client

    response = client.post(
        "/deployments",
        json={
            "environment": "dev",
            "image_tag": "abc123def",
            "version": "1.0.0",
        },
        headers=auth_headers(),
    )

    assert response.status_code == 201
    data = response.json()
    assert data["environment"] == "dev"
    assert data["image_tag"] == "abc123def"
    assert data["version"] == "1.0.0"
    assert data["status"] == "PENDING"
    assert "id" in data
    assert "created_at" in data
    assert "updated_at" in data
    assert data["created_at"] == data["updated_at"]


@patch("app.repositories.deployment_repository.boto3.client")
def test_create_deployment_invalid_environment(mock_boto3, client):
    """POST /deployments should reject invalid environment values."""
    mock_boto3.return_value = MagicMock()

    response = client.post(
        "/deployments",
        json={
            "environment": "invalid-env",
            "image_tag": "abc123",
            "version": "1.0.0",
        },
        headers=auth_headers(),
    )
    assert response.status_code == 422


@patch("app.repositories.deployment_repository.boto3.client")
def test_create_deployment_empty_image_tag(mock_boto3, client):
    """POST /deployments should reject empty image_tag."""
    mock_boto3.return_value = MagicMock()

    response = client.post(
        "/deployments",
        json={
            "environment": "dev",
            "image_tag": "",
            "version": "1.0.0",
        },
        headers=auth_headers(),
    )
    assert response.status_code == 422

@patch("app.repositories.deployment_repository.boto3.client")
def test_list_deployments_empty(mock_boto3, client, mock_dynamodb_client):
    """GET /deployments should return an empty list when no records exist."""
    mock_boto3.return_value = mock_dynamodb_client
    mock_dynamodb_client._test_store.clear()

    response = client.get("/deployments", headers=auth_headers())
    assert response.status_code == 200
    data = response.json()
    assert data["items"] == []
    assert data["next_token"] is None


@patch("app.repositories.deployment_repository.boto3.client")
def test_get_deployment_not_found(mock_boto3, client, mock_dynamodb_client):
    """GET /deployments/{id} should return 404 for missing records."""
    mock_boto3.return_value = mock_dynamodb_client

    response = client.get(
        "/deployments/00000000-0000-0000-0000-000000000000",
        headers=auth_headers(),
    )
    assert response.status_code == 404


@patch("app.repositories.deployment_repository.boto3.client")
def test_get_and_patch_deployment(mock_boto3, client, mock_dynamodb_client):
    """GET and PATCH should work for an existing record."""
    mock_boto3.return_value = mock_dynamodb_client

    create_response = client.post(
        "/deployments",
        json={
            "environment": "staging",
            "image_tag": "v1.2.3",
            "version": "1.2.3",
        },
        headers=auth_headers(),
    )
    assert create_response.status_code == 201
    deployment_id = create_response.json()["id"]

    get_response = client.get(f"/deployments/{deployment_id}", headers=auth_headers())
    assert get_response.status_code == 200
    assert get_response.json()["id"] == deployment_id
    assert get_response.json()["status"] == "PENDING"

    patch_response = client.patch(
        f"/deployments/{deployment_id}",
        json={"status": "SUCCESS"},
        headers=auth_headers(),
    )
    assert patch_response.status_code == 200
    assert patch_response.json()["status"] == "SUCCESS"
    assert patch_response.json()["id"] == deployment_id


@patch("app.repositories.deployment_repository.boto3.client")
def test_patch_deployment_invalid_status(mock_boto3, client):
    """PATCH /deployments/{id} should reject invalid status values."""
    mock_boto3.return_value = mock_dynamodb_client = MagicMock()

    mock_dynamodb_client.put_item.return_value = {}
    mock_dynamodb_client.scan.return_value = {"Items": []}
    mock_dynamodb_client.get_item.return_value = {
        "Item": {
            "id": {"S": "test-id"},
            "environment": {"S": "dev"},
            "image_tag": {"S": "tag"},
            "version": {"S": "1.0"},
            "status": {"S": "PENDING"},
            "created_at": {"S": "2024-01-01T00:00:00Z"},
            "updated_at": {"S": "2024-01-01T00:00:00Z"},
        }
    }

    response = client.patch(
        "/deployments/test-id",
        json={"status": "INVALID_STATUS"},
        headers=auth_headers(),
    )
    assert response.status_code == 422


@patch("app.repositories.deployment_repository.boto3.client")
def test_patch_deployment_not_found(mock_boto3, client, mock_dynamodb_client):
    """PATCH /deployments/{id} should return 404 for missing records."""
    mock_boto3.return_value = mock_dynamodb_client

    response = client.patch(
        "/deployments/00000000-0000-0000-0000-000000000000",
        json={"status": "SUCCESS"},
        headers=auth_headers(),
    )
    assert response.status_code == 404


@patch("app.repositories.deployment_repository.boto3.client")
def test_health_endpoint_still_works(mock_boto3, client_no_api_key):
    """GET /health should remain independent of DynamoDB and public (no auth required)."""
    mock_boto3.return_value = mock_dynamodb_client = MagicMock()

    # Health endpoint should work without API key
    response = client_no_api_key.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "healthy", "service": "aws-cloud-platform-api"}


def test_deployment_endpoint_requires_api_key(client_no_api_key):
    """Protected deployment endpoints reject a missing X-API-Key header."""
    response = client_no_api_key.get("/deployments")
    assert response.status_code == 401
    assert response.json()["detail"] == "API key not configured on server"


@pytest.mark.parametrize("api_key", ["", "   "])
def test_server_rejects_missing_or_empty_api_key(api_key):
    """An absent or whitespace-only server key fails closed."""
    with patch.dict(os.environ, {"API_KEY": api_key}):
        app = create_app()
        with TestClient(app) as test_client:
            response = test_client.get("/deployments", headers={"X-API-Key": TEST_API_KEY})

    assert response.status_code == 401
    assert response.json()["detail"] == "API key not configured on server"


def test_deployment_endpoint_rejects_missing_header(client):
    """A configured server rejects protected requests without X-API-Key."""
    response = client.get("/deployments")
    assert response.status_code == 401
    assert response.json()["detail"] == "Missing X-API-Key header"


def test_deployment_endpoint_rejects_invalid_key(client):
    """A configured server rejects an incorrect API key."""
    response = client.get("/deployments", headers=auth_headers("invalid-key"))
    assert response.status_code == 401
    assert response.json()["detail"] == "Invalid API key"


def test_create_deployment_without_aws():
    """Verify that importing and using the app does not require AWS credentials."""
    from unittest.mock import patch

    from app.repositories.deployment_repository import DeploymentRepository

    # Verify that creating the repository does not call boto3.client
    with patch("app.repositories.deployment_repository.boto3.client") as mock_client:
        repo = DeploymentRepository(table_name="test-table", region_name="ap-south-1")
        mock_client.assert_not_called()


# ---------------------------------------------------------------------------
# Additional list deployment tests
# ---------------------------------------------------------------------------


@patch("app.repositories.deployment_repository.boto3.client")
def test_list_deployments_with_pagination(mock_boto3, client, mock_dynamodb_client):
    """GET /deployments should paginate using limit and next_token."""
    mock_boto3.return_value = mock_dynamodb_client
    mock_dynamodb_client._test_store.clear()

    # Use fixed valid UUIDs for deterministic pagination testing.
    # 6 items with limit=2 gives exactly 3 pages of 2 items each.
    # The third (final) page correctly returns no next_token.
    fixed_uuids = [
        "a0a0a0a0-0000-0000-0000-000000000000",
        "a1a1a1a1-1111-1111-1111-111111111111",
        "a2a2a2a2-2222-2222-2222-222222222222",
        "a3a3a3a3-3333-3333-3333-333333333333",
        "a4a4a4a4-4444-4444-4444-444444444444",
        "a5a5a5a5-5555-5555-5555-555555555555",
    ]

    now = "2024-01-01T00:00:00+00:00"
    for i in range(6):
        mock_dynamodb_client._test_store[fixed_uuids[i]] = {
            "id": {"S": fixed_uuids[i]},
            "environment": {"S": "dev"},
            "image_tag": {"S": f"tag-{i}"},
            "version": {"S": "1.0.0"},
            "status": {"S": "PENDING"},
            "created_at": {"S": now},
            "updated_at": {"S": now},
        }

    # Page 1: first 2 items
    response = client.get("/deployments?limit=2", headers=auth_headers())
    assert response.status_code == 200
    data = response.json()
    assert len(data["items"]) == 2
    assert data["next_token"] is not None

    # Page 2: next 2 items
    response = client.get(
        f"/deployments?limit=2&next_token={data['next_token']}",
        headers=auth_headers(),
    )
    assert response.status_code == 200
    data2 = response.json()
    assert len(data2["items"]) == 2
    assert data2["next_token"] is not None

    # Page 3: last 2 items (final page, no next_token)
    response = client.get(
        f"/deployments?limit=2&next_token={data2['next_token']}",
        headers=auth_headers(),
    )
    assert response.status_code == 200
    data3 = response.json()
    assert len(data3["items"]) == 2
    assert data3["next_token"] is None


@patch("app.repositories.deployment_repository.boto3.client")
def test_list_deployments_invalid_next_token(mock_boto3, client, mock_dynamodb_client):
    """GET /deployments with invalid next_token should return 400."""
    mock_boto3.return_value = mock_dynamodb_client

    response = client.get(
        "/deployments?next_token=not-valid-base64-json",
        headers=auth_headers(),
    )
    assert response.status_code == 400


@patch("app.repositories.deployment_repository.boto3.client")
def test_list_deployments_limit_validation(mock_boto3, client, mock_dynamodb_client):
    """GET /deployments should validate limit parameter."""
    mock_boto3.return_value = mock_dynamodb_client

    response = client.get("/deployments?limit=0", headers=auth_headers())
    assert response.status_code == 422

    response = client.get("/deployments?limit=101", headers=auth_headers())
    assert response.status_code == 422


# ---------------------------------------------------------------------------
# Patch deployment tests
# ---------------------------------------------------------------------------


@patch("app.repositories.deployment_repository.boto3.client")
def test_patch_deployment_nonexistent_returns_404(mock_boto3, client, mock_dynamodb_client):
    """PATCH /deployments/{id} should return 404 for missing records without creating one."""
    mock_boto3.return_value = mock_dynamodb_client

    assert len(mock_dynamodb_client._test_store) == 0

    response = client.patch(
        "/deployments/00000000-0000-0000-0000-000000000000",
        json={"status": "SUCCESS"},
        headers=auth_headers(),
    )
    assert response.status_code == 404

    assert len(mock_dynamodb_client._test_store) == 0


# ---------------------------------------------------------------------------
# Client lifecycle tests
# ---------------------------------------------------------------------------


def test_client_initialized_lazily_and_reused():
    """Verify that boto3.client is called lazily and the same client is reused."""
    from unittest.mock import patch

    from app.repositories.deployment_repository import DeploymentRepository

    with patch("app.repositories.deployment_repository.boto3.client") as mock_client:
        repo = DeploymentRepository(table_name="test-table", region_name="ap-south-1")
        mock_client.assert_not_called()

        _ = repo.client
        mock_client.assert_called_once()

        _ = repo.client
        mock_client.assert_called_once()


# ---------------------------------------------------------------------------
# UTC timestamp tests
# ---------------------------------------------------------------------------


def test_utc_timestamps_are_timezone_aware():
    """Verify that utc_now_iso() returns timezone-aware ISO 8601 strings."""
    from app.schemas.deployments import utc_now_iso

    iso_str = utc_now_iso()
    parsed = datetime.fromisoformat(iso_str)
    assert parsed.tzinfo is not None
    assert parsed.tzinfo == UTC