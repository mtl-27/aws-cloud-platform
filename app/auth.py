"""API Key authentication for the Deployment Tracking API."""

import secrets
from fastapi import HTTPException, Header, status
from app.config import settings


async def verify_api_key(x_api_key: str | None = Header(None, alias="X-API-Key")) -> None:
    """
    Verify the API key from the X-API-Key header.

    Requirements:
    - API_KEY must be configured on the server (fail closed)
    - Client must supply X-API-Key header
    - Constant-time comparison using secrets.compare_digest
    - Return 401 if key is missing, invalid, or server not configured
    """
    # Fail closed: API_KEY must be configured on the server
    expected_key = settings.api_key
    if expected_key is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="API key not configured on server",
        )

    # Require client to supply the key
    if x_api_key is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing X-API-Key header",
        )

    # Constant-time byte comparison to prevent timing attacks.
    # Encoding also ensures non-ASCII client input is rejected safely as 401.
    if not secrets.compare_digest(
        x_api_key.encode("utf-8"),
        expected_key.encode("utf-8"),
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid API key",
        )