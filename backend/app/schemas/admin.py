from pydantic import BaseModel, Field, EmailStr
from typing import Literal, Optional
from datetime import datetime
from uuid import UUID


class UserCreateRequest(BaseModel):
    """Request model for creating a user"""
    email: EmailStr = Field(..., description="User email address")
    password: str = Field(..., min_length=8, description="User password")
    role: Literal["admin", "viewer"] = Field("viewer", description="User role")


class UserRoleUpdateRequest(BaseModel):
    """Request model for updating user role"""
    role: Literal["admin", "viewer"] = Field(..., description="New user role")


class UserResponse(BaseModel):
    """Response model for user"""
    id: UUID
    email: str
    role: str
    created_at: datetime
    last_sign_in_at: Optional[datetime] = None


class UserListResponse(BaseModel):
    """Response model for user list"""
    users: list[UserResponse]
    total: int


class UserCreateResponse(BaseModel):
    """Response model for user creation"""
    id: UUID
    email: str
    role: str
    message: str
