from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from uuid import UUID
import logging

from app.core.auth import get_current_admin_user
from app.core.supabase_client import supabase_client
from app.db.session import get_db
from app.schemas.admin import (
    UserCreateRequest,
    UserRoleUpdateRequest,
    UserResponse,
    UserListResponse,
    UserCreateResponse
)

router = APIRouter()
logger = logging.getLogger(__name__)


@router.post("/users", response_model=UserCreateResponse, status_code=status.HTTP_201_CREATED)
async def create_user(
    request: UserCreateRequest,
    current_admin: dict = Depends(get_current_admin_user),
    db: Session = Depends(get_db)
):
    """
    Create a new user (Admin only)
    
    - **email**: User email address
    - **password**: User password (min 8 characters)
    - **role**: User role (admin or viewer)
    
    Creates a new user in Supabase Auth with the specified role.
    """
    try:
        # Create user in Supabase
        user_response = supabase_client.auth.admin.create_user({
            "email": request.email,
            "password": request.password,
            "email_confirm": True,
            "user_metadata": {
                "role": request.role
            }
        })
        
        if not user_response or not user_response.user:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Failed to create user in Supabase"
            )
        
        logger.info(f"User created: {request.email} with role {request.role} by admin {current_admin['id']}")
        
        return UserCreateResponse(
            id=UUID(user_response.user.id),
            email=request.email,
            role=request.role,
            message="User created successfully"
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error creating user: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to create user: {str(e)}"
        )


@router.get("/users", response_model=UserListResponse)
async def list_users(
    current_admin: dict = Depends(get_current_admin_user),
    db: Session = Depends(get_db)
):
    """
    List all users (Admin only)
    
    Returns a list of all users in the system with their roles.
    """
    try:
        # Get all users from Supabase
        users_response = supabase_client.auth.admin.list_users()
        
        if not users_response:
            return UserListResponse(users=[], total=0)
        
        # Build user list
        users = []
        for user in users_response:
            user_data = UserResponse(
                id=UUID(user.id),
                email=user.email,
                role=user.user_metadata.get("role", "viewer") if user.user_metadata else "viewer",
                created_at=user.created_at,
                last_sign_in_at=user.last_sign_in_at
            )
            users.append(user_data)
        
        return UserListResponse(
            users=users,
            total=len(users)
        )
        
    except Exception as e:
        logger.error(f"Error listing users: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve users"
        )


@router.put("/users/{user_id}/role", response_model=UserResponse)
async def update_user_role(
    user_id: UUID,
    request: UserRoleUpdateRequest,
    current_admin: dict = Depends(get_current_admin_user),
    db: Session = Depends(get_db)
):
    """
    Update user role (Admin only)
    
    - **user_id**: User ID to update
    - **role**: New role (admin or viewer)
    
    Updates the user's role in Supabase Auth metadata.
    """
    try:
        # Prevent admin from demoting themselves
        if str(user_id) == current_admin["id"] and request.role != "admin":
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Cannot change your own admin role"
            )
        
        # Get user from Supabase
        user_response = supabase_client.auth.admin.get_user_by_id(str(user_id))
        
        if not user_response or not user_response.user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found"
            )
        
        # Update user metadata
        update_response = supabase_client.auth.admin.update_user_by_id(
            str(user_id),
            {
                "user_metadata": {
                    "role": request.role
                }
            }
        )
        
        if not update_response or not update_response.user:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Failed to update user role"
            )
        
        logger.info(f"User role updated: {user_id} to {request.role} by admin {current_admin['id']}")
        
        return UserResponse(
            id=user_id,
            email=update_response.user.email,
            role=request.role,
            created_at=update_response.user.created_at,
            last_sign_in_at=update_response.user.last_sign_in_at
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error updating user role: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to update user role: {str(e)}"
        )
