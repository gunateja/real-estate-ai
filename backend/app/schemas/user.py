from datetime import datetime
from typing import Optional
from pydantic import BaseModel, EmailStr, Field
from app.models.user import UserRole

class UserCreate(BaseModel):
    email:     EmailStr
    password:  str = Field(min_length=8)
    full_name: str = Field(min_length=2)
    phone:     Optional[str] = None

class UserUpdate(BaseModel):
    full_name:  Optional[str] = None
    phone:      Optional[str] = None
    is_active:  Optional[bool] = None

class UserResponse(BaseModel):
    id: str; email: str; full_name: str
    phone: Optional[str]; role: UserRole
    is_active: bool; created_at: datetime
    model_config = {"from_attributes": True}

class TokenResponse(BaseModel):
    access_token: str; token_type: str = "bearer"; user: UserResponse

class LoginRequest(BaseModel):
    email: EmailStr; password: str
