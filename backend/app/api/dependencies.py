"""FastAPI authentication and RBAC authorization dependencies."""

from __future__ import annotations

from collections.abc import Callable

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.redis_client import redis_manager
from app.core.security import decode_token
from app.db.session import get_db
from app.models.user import User

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/login", auto_error=False)


async def _validate_access_token(token: str, db: Session) -> User:
    credentials_error = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid or expired authentication credentials.",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = decode_token(token)
    except jwt.PyJWTError:
        raise credentials_error

    if payload.get("type") != "access":
        raise credentials_error

    jti = payload.get("jti")
    if jti and await redis_manager.is_token_revoked(str(jti)):
        raise credentials_error

    user_id_raw = payload.get("sub")
    if not user_id_raw:
        raise credentials_error

    try:
        user_id = int(user_id_raw)
    except (TypeError, ValueError):
        raise credentials_error

    user = db.execute(select(User).where(User.id == user_id)).scalar_one_or_none()
    if user is None or not user.is_active:
        raise credentials_error
    return user


async def get_current_user(
    token: str | None = Depends(oauth2_scheme),
    db: Session = Depends(get_db),
) -> User:
    if not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication token is required.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return await _validate_access_token(token, db)


async def get_ws_user(
    token: str | None,
    db: Session,
) -> User | None:
    """Validate a token received in the WebSocket authentication frame."""
    if not token:
        return None
    try:
        return await _validate_access_token(token, db)
    except HTTPException:
        return None


def require_roles(*allowed_roles: str) -> Callable[[User], User]:
    """Require the authenticated user to hold one of the specified roles."""

    def _dependency(current_user: User = Depends(get_current_user)) -> User:
        role_name = current_user.role.name if current_user.role else ""
        if role_name not in allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Role '{role_name}' does not have permission for this operation.",
            )
        return current_user

    return _dependency


def require_permissions(*required_perms: str) -> Callable[[User], User]:
    """Require the authenticated user's role to possess all specified permission codes."""

    def _dependency(current_user: User = Depends(get_current_user)) -> User:
        user_perms = {p.code for p in current_user.role.permissions} if current_user.role else set()
        missing = [perm for perm in required_perms if perm not in user_perms]
        if missing:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Missing required permissions: {', '.join(missing)}",
            )
        return current_user

    return _dependency

