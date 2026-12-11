"""Authentication API routes."""

from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user, oauth2_scheme
from app.db.session import get_db
from app.models.user import User
from app.schemas.auth import LoginRequest, RefreshRequest, TokenResponse, UserOut
from app.schemas.common import MessageResponse
from app.services.auth_service import (
    authenticate_user,
    refresh_access_token,
    revoke_jwt,
    serialize_user,
)

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post("/login", response_model=TokenResponse)
def login(payload: LoginRequest, db: Session = Depends(get_db)) -> TokenResponse:
    """Authenticate user with email and password and issue JWT access + refresh tokens."""
    return authenticate_user(db=db, email=payload.email, password=payload.password)


@router.post("/refresh", response_model=TokenResponse)
async def refresh(payload: RefreshRequest, db: Session = Depends(get_db)) -> TokenResponse:
    """Rotate refresh token and return fresh access + refresh tokens."""
    return await refresh_access_token(db=db, refresh_token=payload.refresh_token)


@router.post("/logout", response_model=MessageResponse)
async def logout(
    token: str | None = Depends(oauth2_scheme),
    _user: User = Depends(get_current_user),
) -> MessageResponse:
    """Revoke current access token via Redis/token denylist."""
    if token:
        await revoke_jwt(token)
    return MessageResponse(message="Logged out successfully.")


@router.get("/me", response_model=UserOut)
def get_me(current_user: User = Depends(get_current_user)) -> UserOut:
    """Return authenticated user profile and RBAC permissions."""
    return serialize_user(current_user)

