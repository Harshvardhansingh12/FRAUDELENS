from datetime import datetime
from typing import Literal, Optional
from uuid import UUID

from pydantic import BaseModel, EmailStr, Field, field_validator


class RegisterRequest(BaseModel):
    name: str = Field(..., min_length=2, max_length=120)
    email: EmailStr
    password: str = Field(..., min_length=8, max_length=128)

    @field_validator("password")
    @classmethod
    def validate_password_strength(cls, v: str) -> str:
        if not any(c.isalpha() for c in v) or not any(c.isdigit() for c in v):
            raise ValueError("Password must include at least one letter and one number.")
        return v


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(..., min_length=1, max_length=128)


class UserPreferencesSchema(BaseModel):
    theme: Literal["dark", "light"] = "dark"
    language: Literal["en", "hi", "hinglish"] = "en"
    save_scan_history: bool = False
    allow_external_ai: bool = False
    retention_days: int = Field(default=30, ge=1, le=365)


class UserPreferencesUpdate(BaseModel):
    theme: Optional[Literal["dark", "light"]] = None
    language: Optional[Literal["en", "hi", "hinglish"]] = None
    save_scan_history: Optional[bool] = None
    allow_external_ai: Optional[bool] = None
    retention_days: Optional[int] = Field(default=None, ge=1, le=365)


class UserProfileUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=2, max_length=120)


class UserResponse(BaseModel):
    id: UUID
    name: str
    email: EmailStr
    role: str
    is_active: bool
    created_at: datetime
    preferences: UserPreferencesSchema


class AuthTokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int
    user: UserResponse


class MessageResponse(BaseModel):
    message: str
