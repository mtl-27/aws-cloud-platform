"""Application configuration read from environment variables."""

import os


class Settings:
    """Configuration settings loaded from environment variables."""

    def __init__(self) -> None:
        pass

    @property
    def aws_region(self) -> str:
        return os.getenv("AWS_REGION", "ap-south-1")

    @property
    def dynamodb_table_name(self) -> str:
        return os.getenv("DYNAMODB_TABLE_NAME", "dev-cloud-platform-data")

    @property
    def api_key(self) -> str | None:
        """Return a usable API key or None so authentication fails closed."""
        value = os.getenv("API_KEY")
        if value is None:
            return None

        value = value.strip()
        return value if value else None


settings = Settings()