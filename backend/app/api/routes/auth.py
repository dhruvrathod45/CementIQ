"""Authentication API routes."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user, oauth2_scheme
from app.core.config import get_settings
from app.db.session import get_db
from app.models.user import User
from app.schemas.auth import DemoAccountOut, LoginRequest, RefreshRequest, TokenResponse, UserOut
from app.schemas.common import MessageResponse
from app.services.auth_service import (
    authenticate_user,
    get_working_demo_accounts,
    refresh_access_token,
    revoke_jwt,
    serialize_user,
)

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.get("/demo-accounts", response_model=list[DemoAccountOut])
def list_demo_accounts(db: Session = Depends(get_db)) -> list[DemoAccountOut]:
    """List usable demo credentials only in development and test environments."""
    if get_settings().environment.lower() not in {"development", "test"}:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Demo account listing is not available.",
        )
    return get_working_demo_accounts(db)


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

