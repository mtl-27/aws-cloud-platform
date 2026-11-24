"""DynamoDB repository for deployment records.

Uses lazy boto3 client initialization so importing this module does not
require AWS credentials or a live AWS connection.
"""

import base64
import json
import logging
from typing import Optional

import boto3
from botocore.client import BaseClient
from botocore.exceptions import ClientError

from app.config import settings
from app.schemas.deployments import (
    DeploymentCreate,
    DeploymentListResponse,
    DeploymentResponse,
    DeploymentUpdate,
    new_deployment_id,
    utc_now_iso,
)

logger = logging.getLogger(__name__)

# Sensible defaults for pagination
DEFAULT_PAGE_LIMIT = 20
MAX_PAGE_LIMIT = 100

# DynamoDB error codes
CONDITIONAL_CHECK_FAILED = "ConditionalCheckFailedException"


class DeploymentRepository:
    """Repository for deployment records stored in DynamoDB.

    The boto3 client is created lazily and cached after first creation so
    that importing this class (or the FastAPI app) does not require AWS
    credentials, while subsequent calls reuse the same instance.
    """

    def __init__(self, table_name: str | None = None, region_name: str | None = None) -> None:
        self._table_name = table_name or settings.dynamodb_table_name
        self._region_name = region_name or settings.aws_region
        self._client: BaseClient | None = None

    @property
    def client(self) -> BaseClient:
        """Return the boto3 DynamoDB client, creating it lazily on first access.

        The client is cached so that repeated calls reuse the same instance.
        Importing this class does not call boto3.client until .client is first
        accessed, so the FastAPI app can be imported without AWS credentials.
        """
        if self._client is None:
            self._client = boto3.client("dynamodb", region_name=self._region_name)
        return self._client

    @staticmethod
    def _encode_continuation_key(key: dict) -> str:
        """Encode a DynamoDB LastEvaluatedKey into a safe base64 string."""
        return base64.b64encode(json.dumps(key, separators=(",", ":")).encode("utf-8")).decode("utf-8")

    @staticmethod
    def _decode_continuation_key(token: str) -> dict:
        """Decode a base64 continuation token into a DynamoDB ExclusiveStartKey.

        Raises ValueError if the token is malformed.
        """
        try:
            decoded = base64.b64decode(token.encode("utf-8")).decode("utf-8")
            return json.loads(decoded)
        except (ValueError, json.JSONDecodeError) as exc:
            raise ValueError("Invalid continuation token") from exc

    def _item_to_response(self, item: dict) -> DeploymentResponse:
        """Convert a DynamoDB item to a DeploymentResponse."""
        return DeploymentResponse(
            id=item["id"]["S"],
            environment=item["environment"]["S"],
            image_tag=item["image_tag"]["S"],
            version=item["version"]["S"],
            status=item["status"]["S"],
            created_at=item["created_at"]["S"],
            updated_at=item["updated_at"]["S"],
        )

    def _handle_client_error(self, operation: str, exc: ClientError) -> None:
        """Log AWS errors internally and raise a generic safe exception.

        Never exposes raw AWS error codes, request IDs, or stack traces
        to API clients.
        """
        logger.error("DynamoDB %s failed: %s", operation, exc.response.get("Error", {}).get("Code", "Unknown"))
        raise RuntimeError(f"{operation} failed") from exc

    def create(self, deployment_in: DeploymentCreate) -> DeploymentResponse:
        """Create a new deployment record with status PENDING."""
        try:
            deployment_id = new_deployment_id()
            now = utc_now_iso()

            item = {
                "id": {"S": str(deployment_id)},
                "environment": {"S": deployment_in.environment},
                "image_tag": {"S": deployment_in.image_tag},
                "version": {"S": deployment_in.version},
                "status": {"S": "PENDING"},
                "created_at": {"S": now},
                "updated_at": {"S": now},
            }

            self.client.put_item(TableName=self._table_name, Item=item)

            return DeploymentResponse(
                id=deployment_id,
                environment=deployment_in.environment,
                image_tag=deployment_in.image_tag,
                version=deployment_in.version,
                status="PENDING",
                created_at=now,
                updated_at=now,
            )
        except ClientError as exc:
            self._handle_client_error("create", exc)

    def list(
        self, limit: int = DEFAULT_PAGE_LIMIT, exclusive_start_key: dict | None = None
    ) -> DeploymentListResponse:
        """List deployment records using a paginated DynamoDB Scan.

        Args:
            limit: Maximum number of items to return (1 to MAX_PAGE_LIMIT).
            exclusive_start_key: Optional DynamoDB key to resume from a previous page.

        Returns:
            DeploymentListResponse with items and optional next_token.
        """
        try:
            scan_kwargs: dict = {
                "TableName": self._table_name,
                "Limit": limit,
            }
            if exclusive_start_key is not None:
                scan_kwargs["ExclusiveStartKey"] = exclusive_start_key

            response = self.client.scan(**scan_kwargs)
            items = response.get("Items", [])

            # Sort by created_at descending (newest first) for consistent ordering
            items.sort(key=lambda i: i.get("created_at", {}).get("S", ""), reverse=True)

            last_evaluated_key = response.get("LastEvaluatedKey")
            next_token = self._encode_continuation_key(last_evaluated_key) if last_evaluated_key else None

            return DeploymentListResponse(
                items=[self._item_to_response(item) for item in items],
                next_token=next_token,
            )
        except ClientError as exc:
            self._handle_client_error("list", exc)

    def get(self, deployment_id: str) -> DeploymentResponse | None:
        """Retrieve a single deployment record by ID."""
        try:
            response = self.client.get_item(
                TableName=self._table_name,
                Key={"id": {"S": deployment_id}},
            )

            item = response.get("Item")
            if item is None:
                return None

            return self._item_to_response(item)
        except ClientError as exc:
            self._handle_client_error("get", exc)

    def update_status(
        self, deployment_id: str, status_update: DeploymentUpdate
    ) -> DeploymentResponse | None:
        """Update the status of an existing deployment record.

        Uses ConditionExpression="attribute_exists(id)" so that DynamoDB
        rejects updates to non-existent records. Returns None when the
        record does not exist.
        """
        try:
            now = utc_now_iso()

            response = self.client.update_item(
                TableName=self._table_name,
                Key={"id": {"S": deployment_id}},
                UpdateExpression="SET #s = :s, updated_at = :u",
                ExpressionAttributeNames={"#s": "status"},
                ExpressionAttributeValues={
                    ":s": {"S": status_update.status},
                    ":u": {"S": now},
                },
                ConditionExpression="attribute_exists(id)",
                ReturnValues="ALL_NEW",
            )

            attributes = response.get("Attributes")
            if attributes is None:
                return None

            return DeploymentResponse(
                id=deployment_id,
                environment=attributes["environment"]["S"],
                image_tag=attributes["image_tag"]["S"],
                version=attributes["version"]["S"],
                status=attributes["status"]["S"],
                created_at=attributes["created_at"]["S"],
                updated_at=attributes["updated_at"]["S"],
            )
        except ClientError as exc:
            error_code = exc.response.get("Error", {}).get("Code", "")
            if error_code == CONDITIONAL_CHECK_FAILED:
                # Record does not exist; return None so the route can return 404.
                return None
            self._handle_client_error("update_status", exc)

    def delete(self, deployment_id: str) -> bool:
        """Delete a deployment record by ID.

        Not currently wired to any route because the IAM policy does not
        grant DeleteItem. Kept for completeness.
        """
        try:
            self.client.delete_item(
                TableName=self._table_name,
                Key={"id": {"S": deployment_id}},
            )
            return True
        except ClientError:
            return False