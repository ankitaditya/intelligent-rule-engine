"""
API Key Schema

Pydantic models for API key management.

Author: Ankit Aditya
Date:   2026-02-13
"""

from typing import Optional, List
from pydantic import BaseModel, Field
from datetime import datetime


class ApiKeyCreate(BaseModel):
    """Request body for creating an API key"""
    name: str = Field(..., min_length=1, max_length=100, description="Name for the API key")
    expires_in_days: Optional[int] = Field(None, description="Number of days until the key expires (None = never expires)")

    class Config:
        example = {
            "name": "Production API Key",
            "expires_in_days": 90
        }


class ApiKeyResponse(BaseModel):
    """Response body for API key operations"""
    id: str = Field(..., description="Unique identifier for the API key")
    name: str = Field(..., description="Name of the API key")
    key_prefix: str = Field(..., description="First 10 characters of the key (e.g., sk_rule_abcd)")
    created_at: str = Field(..., description="ISO 8601 timestamp when created")
    expires_at: Optional[str] = Field(None, description="ISO 8601 timestamp when the key expires (None = never expires)")
    last_used: Optional[str] = Field(None, description="ISO 8601 timestamp of last use")
    is_active: bool = Field(default=True, description="Whether the API key is active")

    class Config:
        example = {
            "id": "key_550e8400-e29b-41d4-a716-446655440000",
            "name": "Production API Key",
            "key_prefix": "sk_rule_abcd...",
            "created_at": "2026-02-13T12:00:00Z",
            "expires_at": "2026-05-13T12:00:00Z",
            "last_used": None,
            "is_active": True
        }


class ApiKeyCreateResponse(BaseModel):
    """Response when creating a new API key (only shown once)"""
    id: str = Field(..., description="Unique identifier for the API key")
    name: str = Field(..., description="Name of the API key")
    key: str = Field(..., description="The actual API key (only shown once)")
    created_at: str = Field(..., description="ISO 8601 timestamp when created")

    class Config:
        example = {
            "id": "key_550e8400-e29b-41d4-a716-446655440000",
            "name": "Production API Key",
            "key": "sk_rule_F1gNR0EpCROwgbxTSCinXn28zIBiCxap",
            "created_at": "2026-02-13T12:00:00Z"
        }


class ApiKeyListResponse(BaseModel):
    """Response body for listing API keys"""
    api_keys: List[ApiKeyResponse] = Field(..., description="List of API keys")
    total: int = Field(..., description="Total number of API keys")

    class Config:
        example = {
            "api_keys": [
                {
                    "id": "key_550e8400-e29b-41d4-a716-446655440000",
                    "name": "Production API Key",
                    "key_prefix": "sk_rule_abcd...",
                    "created_at": "2026-02-13T12:00:00Z",
                    "last_used": None,
                    "is_active": True
                }
            ],
            "total": 1
        }


class ApiKeyDatabase(BaseModel):
    """Database representation of an API key"""
    id: str = Field(..., description="UUID for the API key")
    partition_key: str = Field(default="api_keys", description="CosmosDB partition key")
    key_hash: str = Field(..., description="SHA256 hash of the API key (secret)")
    key_prefix: str = Field(..., description="First 10 characters of the key for display")
    user_email: str = Field(..., description="Email of the user who owns this key")
    name: str = Field(..., description="User-defined name for the key")
    created_at: datetime = Field(..., description="Creation timestamp")
    expires_at: Optional[datetime] = Field(None, description="Expiration timestamp (None = never expires)")
    last_used: Optional[datetime] = Field(None, description="Last time this key was used")
    is_active: bool = Field(default=True, description="Whether the key is active")
    ts: Optional[int] = Field(None, alias="_ts", description="CosmosDB timestamp")

    class Config:
        populate_by_name = True  # Allow both 'ts' and '_ts'
        json_encoders = {
            datetime: lambda v: v.isoformat() if isinstance(v, datetime) else v
        }
