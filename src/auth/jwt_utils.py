"""
JWT Token Utilities

Functions for generating, validating, and decoding JWT tokens.
"""

from datetime import datetime, timedelta
from typing import Optional, Dict, Any
import jwt
import logging

from src.auth.config import (
    JWT_SECRET_KEY,
    JWT_ALGORITHM,
    JWT_ACCESS_TOKEN_EXPIRE,
    JWT_REFRESH_TOKEN_EXPIRE,
)
from src.auth.models import TokenPayload

logger = logging.getLogger(__name__)


def create_access_token(email: str, name: Optional[str] = None, 
                       preferred_username: Optional[str] = None,
                       oid: str = "", is_admin: bool = False, 
                       user_status: str = "pending",
                       expires_delta: Optional[timedelta] = None) -> str:
    """
    Create a JWT access token.
    
    Args:
        email: User email from Entra ID
        name: User display name from Entra ID
        preferred_username: User username from Entra ID
        oid: Entra ID object ID
        is_admin: Whether user is an admin
        user_status: User approval status (pending, approved, rejected, deactivated)
        expires_delta: Custom expiration time
    
    Returns:
        Encoded JWT token string
    """
    if expires_delta is None:
        expires_delta = JWT_ACCESS_TOKEN_EXPIRE
    
    expire = datetime.utcnow() + expires_delta
    payload = {
        "email": email,
        "name": name,
        "preferred_username": preferred_username,
        "oid": oid,
        "is_admin": is_admin,
        "user_status": user_status,
        "token_type": "access",
        "exp": expire,
    }
    
    encoded_jwt = jwt.encode(payload, JWT_SECRET_KEY, algorithm=JWT_ALGORITHM)
    logger.debug(f"Created access token for user: {email}, admin={is_admin}, status={user_status}")
    return encoded_jwt


def create_refresh_token(email: str, oid: str = "", expires_delta: Optional[timedelta] = None) -> str:
    """
    Create a JWT refresh token.
    
    Args:
        email: User email from Entra ID
        oid: Entra ID object ID
        expires_delta: Custom expiration time
    
    Returns:
        Encoded JWT token string
    """
    if expires_delta is None:
        expires_delta = JWT_REFRESH_TOKEN_EXPIRE
    
    expire = datetime.utcnow() + expires_delta
    payload = {
        "email": email,
        "oid": oid,
        "token_type": "refresh",
        "exp": expire,
    }
    
    encoded_jwt = jwt.encode(payload, JWT_SECRET_KEY, algorithm=JWT_ALGORITHM)
    logger.debug(f"Created refresh token for user: {email}")
    return encoded_jwt


def verify_token(token: str) -> Optional[Dict[str, Any]]:
    """
    Verify and decode a JWT token.
    
    Args:
        token: JWT token string
    
    Returns:
        Decoded token payload or None if invalid
    """
    try:
        payload = jwt.decode(token, JWT_SECRET_KEY, algorithms=[JWT_ALGORITHM])
        return payload
    except jwt.ExpiredSignatureError:
        logger.warning("Token has expired")
        return None
    except jwt.InvalidTokenError as e:
        logger.warning(f"Invalid token: {e}")
        return None


def decode_token(token: str) -> Optional[TokenPayload]:
    """
    Decode and validate a JWT token, returning a TokenPayload object.
    
    Args:
        token: JWT token string
    
    Returns:
        TokenPayload object or None if invalid
    """
    payload = verify_token(token)
    if payload is None:
        return None
    
    try:
        token_payload = TokenPayload(**payload)
        return token_payload
    except Exception as e:
        logger.warning(f"Failed to parse token payload: {e}")
        return None


def extract_user_from_entra_token(entra_token: str) -> Optional[Dict[str, Any]]:
    """
    Extract user information from Entra ID token without verification.
    
    In production, you should verify the token signature against Azure's public keys.
    For now, we do basic decoding and validate structure.
    
    Args:
        entra_token: Entra ID JWT token
    
    Returns:
        User info dict with email, name, oid, preferred_username or None if invalid
    """
    try:
        # Decode without verification (in production, verify signature)
        payload = jwt.decode(entra_token, options={"verify_signature": False})
        
        # Log all available email-like claims for debugging
        logger.debug(f"Entra token claims - email: {payload.get('email')}, upn: {payload.get('upn')}, "
                    f"preferred_username: {payload.get('preferred_username')}, "
                    f"unique_name: {payload.get('unique_name')}")
        
        # Extract relevant claims from Entra ID token
        # Priority: email > upn > unique_name > preferred_username
        email = (payload.get("email") or 
                payload.get("unique_name") or 
                payload.get("upn") or 
                payload.get("preferred_username") or 
                "unknown@company.com")
        
        user_info = {
            "email": email,
            "name": payload.get("name"),
            "preferred_username": payload.get("preferred_username"),
            "oid": payload.get("oid", ""),
        }
        
        logger.info(f"Extracted user info from Entra token: email={user_info['email']}, oid={user_info['oid']}")
        return user_info
        
    except Exception as e:
        logger.error(f"Failed to extract user from Entra token: {e}")
        return None


def get_token_expiry_seconds(token_type: str = "access") -> int:
    """Get token expiry in seconds"""
    if token_type == "access":
        return JWT_ACCESS_TOKEN_EXPIRE.total_seconds()
    else:
        return JWT_REFRESH_TOKEN_EXPIRE.total_seconds()
