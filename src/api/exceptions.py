"""
Custom Exceptions

Exception classes for API error handling and responses.

Author: Ankit Aditya
Date:   2024-11-20
"""

from fastapi import HTTPException
from typing import Any, Optional


class APIException(HTTPException):
    """Base exception for API errors"""

    def __init__(
        self,
        status_code: int,
        detail: str,
        error_code: Optional[str] = None,
        data: Optional[Any] = None,
    ):
        super().__init__(status_code=status_code, detail=detail)
        self.error_code = error_code or "INTERNAL_ERROR"
        self.data = data


class ValidationError(APIException):
    """Request validation error"""

    def __init__(self, detail: str, data: Optional[Any] = None):
        super().__init__(
            status_code=400,
            detail=detail,
            error_code="VALIDATION_ERROR",
            data=data,
        )


class NotFoundError(APIException):
    """Resource not found error"""

    def __init__(self, detail: str, resource: Optional[str] = None):
        super().__init__(
            status_code=404,
            detail=detail,
            error_code="NOT_FOUND",
            data={"resource": resource},
        )


class ConflictError(APIException):
    """Resource conflict error"""

    def __init__(self, detail: str, data: Optional[Any] = None):
        super().__init__(
            status_code=409,
            detail=detail,
            error_code="CONFLICT",
            data=data,
        )


class InternalServerError(APIException):
    """Internal server error"""

    def __init__(self, detail: str, data: Optional[Any] = None):
        super().__init__(
            status_code=500,
            detail=detail,
            error_code="INTERNAL_ERROR",
            data=data,
        )


class ServiceUnavailableError(APIException):
    """Service unavailable error"""

    def __init__(self, service: str, detail: Optional[str] = None):
        message = detail or f"{service} is currently unavailable"
        super().__init__(
            status_code=503,
            detail=message,
            error_code="SERVICE_UNAVAILABLE",
            data={"service": service},
        )


class EvaluationError(APIException):
    """Rule evaluation error"""

    def __init__(self, detail: str, data: Optional[Any] = None):
        super().__init__(
            status_code=400,
            detail=detail,
            error_code="EVALUATION_ERROR",
            data=data,
        )
