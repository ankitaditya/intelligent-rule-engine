"""
JWT Token Models

Pydantic schemas for JWT token requests and responses.
"""

from pydantic import BaseModel
from typing import Optional


class TokenPayload(BaseModel):
    """JWT token payload/claims"""
    email: str
    name: Optional[str] = None
    preferred_username: Optional[str] = None
    oid: str  # Entra ID object ID
    is_admin: bool = False  # Whether user is an admin
    user_status: str = "pending"  # User approval status
    token_type: str  # "access" or "refresh"
    exp: int  # Expiration timestamp


class TokenResponse(BaseModel):
    """Token exchange/refresh response"""
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int  # seconds
    refresh_expires_in: int  # seconds


class TokenRequest(BaseModel):
    """Token exchange request - Entra ID token to JWT"""
    entra_id_token: str


class RefreshTokenRequest(BaseModel):
    """Refresh token request"""
    refresh_token: str


class TokenRefreshResponse(BaseModel):
    """Refresh token response"""
    access_token: str
    token_type: str = "bearer"
    expires_in: int  # seconds
