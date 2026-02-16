"""
Authentication Routes

Handles token generation, refresh endpoints for JWT authentication,
and API key management endpoints.
"""

from fastapi import APIRouter, HTTPException, status, Depends
import logging
from datetime import datetime

from src.auth.models import (
    TokenRequest,
    TokenResponse,
    RefreshTokenRequest,
    TokenRefreshResponse,
)
from src.auth.jwt_utils import (
    create_access_token,
    create_refresh_token,
    decode_token,
    extract_user_from_entra_token,
    get_token_expiry_seconds,
)
from src.auth.dependencies import get_current_user
from src.api.dependencies import get_api_key_repository, get_user_repository
from src.models.api_key_schema import ApiKeyCreate, ApiKeyCreateResponse, ApiKeyListResponse
from src.auth.models import TokenPayload

logger = logging.getLogger(__name__)

router = APIRouter(tags=["Authentication"])


@router.post(
    "/auth/token",
    response_model=TokenResponse,
    summary="Exchange Entra ID token for JWT",
    description="Exchange an Entra ID token for access and refresh JWT tokens"
)
async def token_exchange(
    request: TokenRequest,
    user_repo = Depends(get_user_repository),
):
    """
    Exchange an Entra ID token for JWT tokens.
    
    **Request Body:**
    - `entra_id_token`: Token obtained from Entra ID login
    
    **Returns:**
    - `access_token`: Short-lived JWT for API authentication
    - `refresh_token`: Long-lived JWT for refreshing access tokens
    - `expires_in`: Access token expiration time in seconds
    - `refresh_expires_in`: Refresh token expiration time in seconds
    
    **Example:**
    ```json
    {
      "entra_id_token": "eyJ0eXAiOiJKV1QiLCJhbGc..."
    }
    ```
    """
    try:
        # Extract user info from Entra ID token
        user_info = extract_user_from_entra_token(request.entra_id_token)
        
        if not user_info:
            logger.warning("Failed to extract user info from Entra ID token")
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid Entra ID token",
            )
        
        # Register/get user and update last_login
        user = user_repo.create_or_get_user(
            email=user_info["email"],
            display_name=user_info.get("name", user_info["email"])
        )
        
        logger.info(f"User login: {user_info['email']} (status: {user.status}, admin: {user.is_admin})")
        
        # Create JWT tokens (include is_admin and user_status in payload)
        access_token = create_access_token(
            email=user_info["email"],
            name=user_info.get("name"),
            preferred_username=user_info.get("preferred_username"),
            oid=user_info.get("oid", ""),
            is_admin=user.is_admin,
            user_status=user.status,
        )
        
        refresh_token = create_refresh_token(
            email=user_info["email"],
            oid=user_info.get("oid", ""),
        )
        
        logger.info(f"Token exchange successful for user: {user_info['email']}, admin={user.is_admin}, status={user.status}")
        
        return TokenResponse(
            access_token=access_token,
            refresh_token=refresh_token,
            expires_in=int(get_token_expiry_seconds("access")),
            refresh_expires_in=int(get_token_expiry_seconds("refresh")),
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Token exchange failed: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Token exchange failed",
        )


@router.post(
    "/auth/refresh",
    response_model=TokenRefreshResponse,
    summary="Refresh access token",
    description="Refresh an expired access token using a valid refresh token"
)
async def refresh_token(request: RefreshTokenRequest):
    """
    Refresh an expired access token using a refresh token.
    
    **Request Body:**
    - `refresh_token`: Valid refresh token obtained from token_exchange
    
    **Returns:**
    - `access_token`: New short-lived JWT for API authentication
    - `expires_in`: Access token expiration time in seconds
    
    **Example:**
    ```json
    {
      "refresh_token": "eyJ0eXAiOiJKV1QiLCJhbGc..."
    }
    ```
    """
    try:
        # Verify refresh token
        payload = decode_token(request.refresh_token)
        
        if not payload or payload.token_type != "refresh":
            logger.warning("Invalid or expired refresh token")
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid or expired refresh token",
            )
        
        # Create new access token
        new_access_token = create_access_token(
            email=payload.email,
            preferred_username=payload.preferred_username,
            oid=payload.oid,
        )
        
        logger.info(f"Token refresh successful for user: {payload.email}")
        
        return TokenRefreshResponse(
            access_token=new_access_token,
            expires_in=int(get_token_expiry_seconds("access")),
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Token refresh failed: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Token refresh failed",
        )


@router.get(
    "/auth/me",
    summary="Get current user info",
    description="Get information about the currently authenticated user"
)
async def get_me(request = None):
    """
    Get information about the currently authenticated user.
    
    This endpoint requires a valid JWT token in the Authorization header.
    
    **Returns:**
    - User information from the JWT token claims
    """
    # Note: In actual usage, this would have: current_user: TokenPayload = Depends(get_current_user)
    # For now, it's a placeholder showing the endpoint exists
    return {
        "message": "Protected endpoint - requires valid JWT token",
        "note": "This will be protected with @Depends(get_current_user)"
    }


# ============================================================================
# API Key Management Endpoints
# ============================================================================


@router.post(
    "/auth/api-keys",
    response_model=ApiKeyCreateResponse,
    summary="Generate a new API key",
    description="Create a new API key for the current user"
)
async def create_api_key(
    request: ApiKeyCreate,
    current_user: TokenPayload = Depends(get_current_user)
) -> ApiKeyCreateResponse:
    """
    Generate a new API key for the authenticated user.
    
    **Authentication:** Requires valid JWT token or API key in Authorization header
    
    **Request Body:**
    ```json
    {
        "name": "Production API Key",
        "expires_in_days": 90
    }
    ```
    
    **Response (only shown once):**
    ```json
    {
        "id": "key_...",
        "name": "Production API Key",
        "key": "sk_rule_...",
        "created_at": "2026-02-13T12:00:00Z"
    }
    ```
    
    **Important:** The API key is only displayed once. Store it securely!
    """
    try:
        repo = get_api_key_repository()
        api_key, key_id = repo.create(current_user.email, request.name, request.expires_in_days)
        
        logger.info(f"API key created: {key_id} for user {current_user.email}")
        
        return ApiKeyCreateResponse(
            id=key_id,
            name=request.name,
            key=api_key,
            created_at=datetime.utcnow().isoformat()
        )
    
    except Exception as e:
        logger.error(f"Failed to create API key: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to create API key"
        )


@router.get(
    "/auth/api-keys",
    response_model=ApiKeyListResponse,
    summary="List user's API keys",
    description="Get all API keys for the current user"
)
async def list_api_keys(
    current_user: TokenPayload = Depends(get_current_user)
) -> ApiKeyListResponse:
    """
    List all API keys for the authenticated user.
    
    **Authentication:** Requires valid JWT token or API key in Authorization header
    
    **Response:**
    ```json
    {
        "api_keys": [
            {
                "id": "key_...",
                "name": "Production API Key",
                "key_prefix": "sk_rule_abcd...",
                "created_at": "2026-02-13T12:00:00Z",
                "last_used": null,
                "is_active": true
            }
        ],
        "total": 1
    }
    ```
    """
    try:
        repo = get_api_key_repository()
        api_keys = repo.list_by_user(current_user.email)
        
        logger.info(f"Listed {len(api_keys)} API keys for user {current_user.email}")
        
        return ApiKeyListResponse(
            api_keys=api_keys,
            total=len(api_keys)
        )
    
    except Exception as e:
        logger.error(f"Failed to list API keys: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to list API keys"
        )


@router.delete(
    "/auth/api-keys/{key_id}",
    summary="Delete an API key",
    description="Revoke/delete an API key"
)
async def delete_api_key(
    key_id: str,
    current_user: TokenPayload = Depends(get_current_user)
):
    """
    Delete/revoke an API key for the authenticated user.
    
    **Authentication:** Requires valid JWT token or API key in Authorization header
    
    **Path Parameters:**
    - `key_id`: ID of the API key to delete
    
    **Response:**
    ```json
    {
        "success": true,
        "message": "API key deleted"
    }
    ```
    
    **Errors:**
    - 403: Unauthorized (key belongs to another user)
    - 404: API key not found
    """
    try:
        repo = get_api_key_repository()
        repo.delete(key_id, current_user.email)
        
        logger.info(f"API key deleted: {key_id} by {current_user.email}")
        
        return {
            "success": True,
            "message": "API key deleted"
        }
    
    except PermissionError:
        logger.warning(f"Unauthorized delete attempt: {current_user.email} for key {key_id}")
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only the owner can delete an API key"
        )
    
    except Exception as e:
        logger.error(f"Failed to delete API key {key_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to delete API key"
        )
