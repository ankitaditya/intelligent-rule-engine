"""
JWT Authentication Configuration

Manages JWT token settings including secret key, algorithm, and expiration times.
Reads from environment variables or uses FastAPI settings.
"""

import os
from datetime import timedelta

# Try to read from environment variables first
JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY", "your-secret-key-change-in-production")
JWT_ALGORITHM = os.getenv("JWT_ALGORITHM", "HS256")
JWT_ACCESS_TOKEN_EXPIRE_MINUTES = int(os.getenv("JWT_ACCESS_TOKEN_EXPIRE_MINUTES", "15"))
JWT_REFRESH_TOKEN_EXPIRE_DAYS = int(os.getenv("JWT_REFRESH_TOKEN_EXPIRE_DAYS", "7"))

# Derived values
JWT_ACCESS_TOKEN_EXPIRE = timedelta(minutes=JWT_ACCESS_TOKEN_EXPIRE_MINUTES)
JWT_REFRESH_TOKEN_EXPIRE = timedelta(days=JWT_REFRESH_TOKEN_EXPIRE_DAYS)


def get_jwt_settings():
    """Get JWT settings from FastAPI settings (if available)"""
    try:
        from src.api.config import settings
        return {
            'secret_key': settings.jwt_secret_key,
            'algorithm': settings.jwt_algorithm,
            'access_token_expire_minutes': settings.jwt_access_token_expire_minutes,
            'refresh_token_expire_days': settings.jwt_refresh_token_expire_days,
        }
    except Exception:
        # Fallback to environment variables
        return {
            'secret_key': JWT_SECRET_KEY,
            'algorithm': JWT_ALGORITHM,
            'access_token_expire_minutes': JWT_ACCESS_TOKEN_EXPIRE_MINUTES,
            'refresh_token_expire_days': JWT_REFRESH_TOKEN_EXPIRE_DAYS,
        }

