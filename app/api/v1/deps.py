"""
app/api/v1/deps.py
──────────────────
FastAPI dependency injection: current user extraction from JWT.
"""
from __future__ import annotations

import logging
from uuid import UUID

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from jose import JWTError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import decode_token, validate_token_type, TokenType
from app.db.database import get_db
from app.models.user import User
from app.repositories.user import UserRepository

logger = logging.getLogger(__name__)

# Swagger will show a Bearer token field
security = HTTPBearer()


async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: AsyncSession = Depends(get_db),
) -> User:
    credentials_exc = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials.",
        headers={"WWW-Authenticate": "Bearer"},
    )

    try:
        # Extract actual JWT token string
        token = credentials.credentials

        payload = decode_token(token)

        if not validate_token_type(payload, TokenType.ACCESS):
            raise credentials_exc

        user_id = payload.get("sub")

        if not user_id:
            raise credentials_exc

    except JWTError:
        raise credentials_exc

    repo = UserRepository(db)
    user = await repo.get(UUID(user_id))

    if not user:
        raise credentials_exc

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Account is deactivated."
        )

    return user


async def get_current_admin(
    current_user: User = Depends(get_current_user),
) -> User:
    if current_user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin access required."
        )

    return current_user