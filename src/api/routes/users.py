"""
User Management Routes

Admin-only endpoints for managing user approvals and access control.

Author: Ankit Aditya
Date:   2026-02-16
"""

from fastapi import APIRouter, HTTPException, status, Depends, Query
import logging

from src.auth.dependencies import get_current_admin, get_current_user
from src.auth.models import TokenPayload
from src.api.dependencies import get_user_repository
from src.infra.user_repository import UserRepository
from src.models.user_schema import UserResponse, UserListResponse

logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/users",
    tags=["User Management"],
)


@router.get(
    "/me",
    response_model=UserResponse,
    summary="Get current user info",
    description="Get the current authenticated user's information and approval status"
)
async def get_current_user_info(
    current_user: TokenPayload = Depends(get_current_user),
    user_repo: UserRepository = Depends(get_user_repository),
) -> UserResponse:
    """
    Get current user's information.
    
    **Returns:**
    - User details including email, display_name, status, and admin flag
    """
    try:
        user = user_repo.get_user(current_user.email)
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found",
            )
        return user
    except HTTPException:
        raise
    except Exception as e:
        logger.exception(f"Failed to get current user info: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve user information",
        )


@router.get(
    "",
    response_model=UserListResponse,
    summary="List all users (admin-only)",
    description="List all users with optional filtering by status"
)
async def list_users(
    status_filter: str = Query(None, description="Filter by status: pending, approved, rejected, deactivated"),
    limit: int = Query(100, ge=1, le=1000, description="Maximum number of results"),
    current_admin: TokenPayload = Depends(get_current_admin),
    user_repo: UserRepository = Depends(get_user_repository),
) -> UserListResponse:
    """
    List all users.
    
    **Query Parameters:**
    - `status_filter`: Optional filter by status (pending, approved, rejected, deactivated)
    - `limit`: Maximum number of results (default: 100)
    
    **Authorization:** Admin-only
    
    **Returns:**
    - List of UserResponse objects and total count
    """
    try:
        users, total = user_repo.list_users(status_filter=status_filter, limit=limit)
        return UserListResponse(users=users, total=total)
    except Exception as e:
        logger.exception(f"Failed to list users: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to list users",
        )


@router.post(
    "/{identifier}/approve",
    response_model=UserResponse,
    summary="Approve user (admin-only)",
    description="Approve a pending user for dashboard access"
)
async def approve_user(
    identifier: str,
    current_admin: TokenPayload = Depends(get_current_admin),
    user_repo: UserRepository = Depends(get_user_repository),
) -> UserResponse:
    """
    Approve a pending user.
    
    **Path Parameters:**
    - `identifier`: User email or user ID to approve
    
    **Authorization:** Admin-only
    
    **Returns:**
    - Updated UserResponse with approved status
    """
    try:
        user = user_repo.approve_user(identifier, approved_by=current_admin.email)
        logger.info(f"User {identifier} approved by {current_admin.email}")
        return user
    except ValueError as e:
        logger.warning(f"Approval failed: {e}")
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e),
        )
    except Exception as e:
        logger.exception(f"Failed to approve user {identifier}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to approve user",
        )


@router.post(
    "/{identifier}/reject",
    response_model=UserResponse,
    summary="Reject user (admin-only)",
    description="Reject a pending user from accessing the dashboard"
)
async def reject_user(
    identifier: str,
    current_admin: TokenPayload = Depends(get_current_admin),
    user_repo: UserRepository = Depends(get_user_repository),
) -> UserResponse:
    """
    Reject a pending user.
    
    **Path Parameters:**
    - `identifier`: User email or user ID to reject
    
    **Authorization:** Admin-only
    
    **Returns:**
    - Updated UserResponse with rejected status
    """
    try:
        user = user_repo.reject_user(identifier, approved_by=current_admin.email)
        logger.info(f"User {identifier} rejected by {current_admin.email}")
        return user
    except ValueError as e:
        logger.warning(f"Rejection failed: {e}")
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e),
        )
    except Exception as e:
        logger.exception(f"Failed to reject user {identifier}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to reject user",
        )


@router.post(
    "/{identifier}/deactivate",
    response_model=UserResponse,
    summary="Deactivate user (admin-only)",
    description="Deactivate an approved user to revoke access"
)
async def deactivate_user(
    identifier: str,
    current_admin: TokenPayload = Depends(get_current_admin),
    user_repo: UserRepository = Depends(get_user_repository),
) -> UserResponse:
    """
    Deactivate an approved user.
    
    **Path Parameters:**
    - `identifier`: User email or user ID to deactivate
    
    **Authorization:** Admin-only
    
    **Returns:**
    - Updated UserResponse with deactivated status
    """
    try:
        user = user_repo.deactivate_user(identifier)
        logger.info(f"User {identifier} deactivated by {current_admin.email}")
        return user
    except ValueError as e:
        logger.warning(f"Deactivation failed: {e}")
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e),
        )
    except Exception as e:
        logger.exception(f"Failed to deactivate user {identifier}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to deactivate user",
        )
