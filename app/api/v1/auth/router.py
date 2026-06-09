"""app/api/v1/auth/router.py — Authentication endpoints."""
from __future__ import annotations
from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession
from app.api.v1.deps import get_current_user
from app.db.database import get_db
from app.models.user import User
from app.schemas.user import TokenResponse, UserLoginRequest, UserRegisterRequest, UserResponse
from app.services.auth import login_user, register_user

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post(
    "/register",
    response_model=TokenResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Register a new user account",
)
async def register(payload: UserRegisterRequest, db: AsyncSession = Depends(get_db)):
    """
    Create a new user account and return JWT tokens.

    - **email**: unique, valid email address
    - **username**: 3-50 alphanumeric characters
    - **password**: minimum 8 chars with uppercase, lowercase, digit
    """
    user = await register_user(payload, db)
    # Issue tokens immediately so the user is logged in after registering
    from app.schemas.user import UserLoginRequest as LR
    return await login_user(LR(email=payload.email, password=payload.password), db)


@router.post(
    "/login",
    response_model=TokenResponse,
    summary="Login and receive JWT tokens",
)
async def login(payload: UserLoginRequest, db: AsyncSession = Depends(get_db)):
    """
    Authenticate with email + password and receive an access token (30 min)
    and a refresh token (7 days).
    """
    return await login_user(payload, db)


@router.get(
    "/me",
    response_model=UserResponse,
    summary="Get the currently authenticated user",
)
async def get_me(current_user: User = Depends(get_current_user)):
    """Return the profile of the currently logged-in user."""
    return current_user
