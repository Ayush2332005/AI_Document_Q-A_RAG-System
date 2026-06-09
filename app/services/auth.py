"""app/services/auth.py — Registration and login business logic."""
from __future__ import annotations
import logging
from datetime import timedelta
from sqlalchemy.ext.asyncio import AsyncSession
from fastapi import HTTPException, status
from app.core.config import settings
from app.core.security import create_access_token, create_refresh_token, hash_password, verify_password
from app.models.user import User
from app.repositories.user import UserRepository
from app.schemas.user import TokenResponse, UserRegisterRequest, UserLoginRequest

logger = logging.getLogger(__name__)


async def register_user(payload: UserRegisterRequest, db: AsyncSession) -> User:
    repo = UserRepository(db)

    if await repo.email_exists(payload.email):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Email already registered.")
    if await repo.username_exists(payload.username):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Username already taken.")

    user = await repo.create({
        "email": payload.email,
        "username": payload.username,
        "full_name": payload.full_name,
        "hashed_password": hash_password(payload.password),
        "is_active": True,
        "role": "user",
    })
    await db.commit()
    logger.info("User registered", extra={"user_id": str(user.id), "email": user.email})
    return user


async def login_user(payload: UserLoginRequest, db: AsyncSession) -> TokenResponse:
    repo = UserRepository(db)
    user = await repo.get_by_email(payload.email)

    if not user or not verify_password(payload.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    if not user.is_active:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Account is deactivated.")

    access_token = create_access_token(str(user.id), extra_claims={"role": user.role})
    refresh_token = create_refresh_token(str(user.id))

    logger.info("User logged in", extra={"user_id": str(user.id)})
    return TokenResponse(
        access_token=access_token,
        refresh_token=refresh_token,
        expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
    )
