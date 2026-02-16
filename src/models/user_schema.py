"""
User Schema

Pydantic models for user management and approval workflow.

Author: Ankit Aditya
Date:   2026-02-16
"""

from typing import Optional
from pydantic import BaseModel, Field
from datetime import datetime
from enum import Enum


class UserStatus(str, Enum):
    """User approval status"""
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"
    DEACTIVATED = "deactivated"


class UserCreate(BaseModel):
    """Request body for creating/registering a user"""
    email: str = Field(..., min_length=1, description="User email (from Entra ID)")
    display_name: str = Field(..., min_length=1, description="User display name")

    class Config:
        example = {
            "email": "user@company.com",
            "display_name": "John Doe"
        }


class UserResponse(BaseModel):
    """Response body for user operations"""
    id: str = Field(..., description="Unique identifier (UUID)")
    email: str = Field(..., description="User email")
    display_name: str = Field(..., description="User display name")
    status: UserStatus = Field(..., description="User approval status")
    is_admin: bool = Field(default=False, description="Whether user is an admin")
    approved_by: Optional[str] = Field(None, description="Email of approving admin")
    approved_at: Optional[str] = Field(None, description="ISO 8601 timestamp of approval")
    created_at: str = Field(..., description="ISO 8601 timestamp when created")
    last_login: Optional[str] = Field(None, description="ISO 8601 timestamp of last login")

    class Config:
        example = {
            "id": "550e8400-e29b-41d4-a716-446655440000",
            "email": "user@company.com",
            "display_name": "John Doe",
            "status": "approved",
            "is_admin": False,
            "approved_by": "admin@company.com",
            "approved_at": "2026-02-16T10:00:00Z",
            "created_at": "2026-02-15T09:00:00Z",
            "last_login": "2026-02-16T08:30:00Z"
        }


class UserListResponse(BaseModel):
    """Response for listing users"""
    users: list[UserResponse] = Field(..., description="List of users")
    total: int = Field(..., description="Total number of users")

    class Config:
        example = {
            "users": [],
            "total": 0
        }


class UserDatabase(BaseModel):
    """Database representation of user"""
    id: str
    email: str
    display_name: str
    status: UserStatus
    is_admin: bool = False
    approved_by: Optional[str] = None
    approved_at: Optional[datetime] = None
    created_at: datetime
    last_login: Optional[datetime] = None

    class Config:
        from_attributes = True
