"""
app/schemas/user.py
───────────────────
Pydantic v2 schemas for User-related request / response bodies.

Why separate schemas from models?
• ORM models define how data is STORED (tables, columns, constraints).
• Schemas define how data is TRANSFERRED (API contract).
• Keeping them separate means we never accidentally expose fields like
  `hashed_password` in API responses.
"""

from __future__ import annotations

from datetime import datetime
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, EmailStr, Field, field_validator


# ── Request schemas (inbound) ─────────────────────────────────────────────────
class UserRegisterRequest(BaseModel):
    """Payload for POST /auth/register."""

    email: EmailStr = Field(
        ..., description="Unique email address", example="alice@example.com"
    )
    username: str = Field(
        ...,
        min_length=3,
        max_length=50,
        pattern=r"^[a-zA-Z0-9_\-]+$",
        description="Alphanumeric username (letters, digits, _ and -)",
        example="alice_doe",
    )
    full_name: Optional[str] = Field(
        None, max_length=200, description="Display name", example="Alice Doe"
    )
    password: str = Field(
        ...,
        min_length=8,
        max_length=128,
        description="Password — minimum 8 characters",
        example="Str0ng!Pass",
    )

    @field_validator("password")
    @classmethod
    def _password_strength(cls, v: str) -> str:
        """Enforce a basic password complexity policy."""
        errors: list[str] = []
        if not any(c.isupper() for c in v):
            errors.append("at least one uppercase letter")
        if not any(c.islower() for c in v):
            errors.append("at least one lowercase letter")
        if not any(c.isdigit() for c in v):
            errors.append("at least one digit")
        if errors:
            raise ValueError(f"Password must contain {', '.join(errors)}")
        return v


class UserLoginRequest(BaseModel):
    """Payload for POST /auth/login."""

    email: EmailStr = Field(..., example="alice@example.com")
    password: str = Field(..., example="Str0ng!Pass")


# ── Response schemas (outbound) ───────────────────────────────────────────────
class UserResponse(BaseModel):
    """Safe user representation — never includes the password hash."""

    id: UUID
    email: EmailStr
    username: str
    full_name: Optional[str]
    is_active: bool
    is_verified: bool
    role: str
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}  # Enable ORM mode


class TokenResponse(BaseModel):
    """JWT token pair returned on successful login or register."""

    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int = Field(
        ...,
        description="Access token lifetime in seconds",
        example=1800,
    )


class TokenPayload(BaseModel):
    """Decoded JWT claims (internal use)."""

    sub: str   # Subject (user UUID)
    exp: int   # Expiration Unix timestamp
    iat: int   # Issued-at Unix timestamp
    type: str  # "access" | "refresh"
