"""
FastAPI Dependencies for JWT and API Key Authentication

Provides dependency injection for protecting endpoints with JWT or API key validation.
"""

from fastapi import Depends, HTTPException, status, Request
from fastapi.security import HTTPBearer
import logging

from src.auth.jwt_utils import decode_token
from src.auth.models import TokenPayload
from src.infra.api_key_repository import ApiKeyRepository
from src.infra.user_repository import UserRepository

logger = logging.getLogger(__name__)

security = HTTPBearer(auto_error=False)


def _get_api_key_repository() -> ApiKeyRepository:
    """Get API key repository (lazy loaded)"""
    from src.api.dependencies import get_api_key_repository
    return get_api_key_repository()


def _get_user_repository() -> UserRepository:
    """Get user repository (lazy loaded)"""
    from src.api.dependencies import get_user_repository
    return get_user_repository()


async def get_current_user(request: Request, credentials = Depends(security)) -> TokenPayload:
    """
    Dependency for validating JWT token or API key from Authorization header.
    
    Accepts both:
    - JWT tokens: standard OAuth/JWT tokens
    - API keys: sk_rule_* format keys stored in database
    
    Returns:
        TokenPayload object containing user information
    
    Raises:
        HTTPException: If token is invalid or missing
    """
    from datetime import datetime, timedelta
    import time
    
    token = credentials.credentials if credentials else None
    if not token:
        # Support API key via X-API-Key header as well
        token = request.headers.get("x-api-key") or request.headers.get("X-API-Key")
    if not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing credentials",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    # Try API key first (faster path, no JWT parsing needed)
    if token.startswith("sk_rule_"):
        try:
            repo = _get_api_key_repository()
            user_email = repo.verify(token)
            
            if user_email:
                logger.debug(f"API key authentication successful for {user_email}")
                # Create TokenPayload for API key auth (exp as Unix timestamp)
                return TokenPayload(
                    email=user_email,
                    name=user_email,
                    preferred_username=user_email,
                    oid="",
                    token_type="api_key",
                    exp=int(time.time()) + (24 * 3600)  # 24 hours from now as Unix timestamp
                )
        except Exception as e:
            logger.warning(f"API key verification failed: {e}")
    
    # Fall back to JWT token validation
    payload = decode_token(token)
    if payload is None:
        logger.warning("Invalid or expired token provided")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    # Ensure it's an access token
    if payload.token_type != "access":
        logger.warning(f"Non-access token used for API call: {payload.token_type}")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token type",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    return payload


async def get_user_email(current_user: TokenPayload = Depends(get_current_user)) -> str:
    """
    Dependency to get current user's email from JWT or API key.
    
    Returns:
        User email
    """
    return current_user.email


async def get_user_oid(current_user: TokenPayload = Depends(get_current_user)) -> str:
    """
    Dependency to get current user's Entra ID object ID from JWT.
    Note: API keys don't have OID.
    
    Returns:
        User OID or empty string for API key auth
    """
    return current_user.oid


async def get_current_admin(current_user: TokenPayload = Depends(get_current_user)) -> TokenPayload:
    """
    Dependency for ensuring current user is an approved admin.
    
    Returns:
        TokenPayload of the admin user
    
    Raises:
        HTTPException: If user is not an admin or not approved
    """
    try:
        repo = _get_user_repository()
        
        # Check if user is approved
        if not repo.is_approved(current_user.email):
            logger.warning(f"Unapproved user attempted admin access: {current_user.email}")
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="User account not approved for access",
            )
        
        # Check if user is admin
        if not repo.is_admin(current_user.email):
            logger.warning(f"Non-admin user attempted admin access: {current_user.email}")
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Admin privileges required",
            )
        
        return current_user
    
    except HTTPException:
        raise
    except Exception as e:
        logger.exception(f"Failed to verify admin status: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to verify permissions",
        )
