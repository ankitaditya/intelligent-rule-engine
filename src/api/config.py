"""
API Configuration

Settings and environment variable management for the FastAPI server.

Author: Ankit Aditya
Date:   2024-11-20
"""

import logging
from pydantic import Field
from pydantic_settings import BaseSettings
from typing import Optional, List
import json
import os

logger = logging.getLogger(__name__)

def parse_list_env(value: Optional[str], default: List[str]) -> List[str]:
    """
    Supports:
    - JSON arrays: '["https://example.com"]'
    - Comma-separated: 'https://a.com,https://b.com'
    """
    if not value:
        return default

    try:
        return json.loads(value)
    except json.JSONDecodeError:
        return [v.strip() for v in value.split(",") if v.strip()]


def parse_bool_env(value: Optional[str], default: bool) -> bool:
    if value is None:
        return default
    return value.lower() in {"true", "1", "yes", "on"}


class Settings(BaseSettings):
    """API Configuration Settings"""

    # Application
    app_name: str = "Intelligent Rule Engine API"
    app_version: str = "1.0.0"
    phase: str = "3"
    debug: bool = False

    # Server
    host: str = "0.0.0.0"
    port: int = int(os.getenv("PORT")) if os.getenv("PORT") else 8000

    # --------------------
    # CORS Configuration
    # --------------------
    cors_origins: List[str] = Field(
        default_factory=lambda: parse_list_env(
            os.getenv("CORS_ORIGINS"),
            default=["*"]
        )
    )

    cors_credentials: bool = Field(
        default_factory=lambda: parse_bool_env(
            os.getenv("CORS_CREDENTIALS"),
            default=True
        )
    )

    cors_methods: List[str] = Field(
        default_factory=lambda: parse_list_env(
            os.getenv("CORS_METHODS"),
            default=["*"]
        )
    )

    cors_headers: List[str] = Field(
        default_factory=lambda: parse_list_env(
            os.getenv("CORS_HEADERS"),
            default=["*"]
        )
    )

    # --------------------
    # Azure Vision
    # --------------------
    azure_vision_api_key: Optional[str] = Field(None, env="AZURE_VISION_API_KEY")
    azure_vision_endpoint: Optional[str] = Field(None, env="AZURE_VISION_ENDPOINT")

    vite_api_url: Optional[str] = Field(None, env="VITE_API_URL")

    # CosmosDB
    cosmos_endpoint: Optional[str] = Field(None, env="COSMOS_ENDPOINT", description="Azure Cosmos DB endpoint (optional)")
    cosmos_key: Optional[str] = Field(None, env="COSMOS_KEY", description="Azure Cosmos DB key (optional)")
    cosmos_database: Optional[str] = Field(None, env="COSMOS_DATABASE", description="Azure Cosmos DB database name (optional)")

    # Batch Processing
    batch_task_timeout: int = 3600  # 1 hour
    max_batch_size: int = 1000

    # --------------------
    # JWT Configuration
    # --------------------
    jwt_secret_key: str = Field("your-secret-key-change-in-production", env="JWT_SECRET_KEY")
    jwt_algorithm: str = Field("HS256", env="JWT_ALGORITHM")
    jwt_access_token_expire_minutes: int = Field(15, env="JWT_ACCESS_TOKEN_EXPIRE_MINUTES")
    jwt_refresh_token_expire_days: int = Field(7, env="JWT_REFRESH_TOKEN_EXPIRE_DAYS")

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = False
        extra = "ignore"  # Ignore extra fields


# Create global settings instance
settings = Settings()


def validate_settings() -> bool:
    """Validate critical settings at startup"""
    logger.info(f"API Version: {settings.app_version}")
    logger.info(f"Phase: {settings.phase}")
    logger.info(f"Debug Mode: {settings.debug}")
    logger.info(f"Allowed Origins: {settings.cors_origins}")
    logger.info(f"Allowed Methors: {settings.cors_methods}")
    return True
