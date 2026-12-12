"""Authentication service handling login, refresh, and token revocation."""

from __future__ import annotations

from datetime import datetime, timezone

import jwt
from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.redis_client import redis_manager
from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    verify_password,
)
from app.models.user import User
from app.schemas.auth import DemoAccountOut, TokenResponse, UserOut

DEMO_ACCOUNT_ACCESS_LEVELS = {
    "Administrator": "Full access, including equipment deletion",
    "Plant Manager": "Full plant operations and equipment deletion",
    "Maintenance Engineer": "Operational access; no equipment deletion",
    "Viewer": "Read-only equipment and sensor access",
}


def serialize_user(user: User) -> UserOut:
    role_name = user.role.name if user.role else "Viewer"
    perms = sorted({p.code for p in user.role.permissions}) if user.role else []
    return UserOut(
        id=user.id,
        email=user.email,
        full_name=user.full_name,
        role=role_name,
        permissions=perms,
        is_active=user.is_active,
        created_at=user.created_at,
    )


def get_working_demo_accounts(db: Session) -> list[DemoAccountOut]:
    """Return configured demo credentials that match active seeded accounts."""
    settings = get_settings()
    configured_accounts = [
        (settings.demo_admin_email, settings.demo_admin_password, "Administrator"),
        (settings.demo_manager_email, settings.demo_manager_password, "Plant Manager"),
        (settings.demo_engineer_email, settings.demo_engineer_password, "Maintenance Engineer"),
        (settings.demo_viewer_email, settings.demo_viewer_password, "Viewer"),
    ]
    accounts: list[DemoAccountOut] = []
    seen_emails: set[str] = set()

    for email, password, expected_role in configured_accounts:
        normalized_email = email.lower().strip()
        if normalized_email in seen_emails:
            continue
        seen_emails.add(normalized_email)
        user = db.execute(select(User).where(User.email == normalized_email)).scalar_one_or_none()
        if (
            user is None
            or not user.is_active
            or user.role is None
            or user.role.name != expected_role
            or not verify_password(password, user.password_hash)
        ):
            continue
        accounts.append(
            DemoAccountOut(
                email=normalized_email,
                password=password,
                role=expected_role,
                access_level=DEMO_ACCOUNT_ACCESS_LEVELS[expected_role],
            )
        )
    return accounts


def authenticate_user(db: Session, email: str, password: str) -> TokenResponse:
    user = db.execute(select(User).where(User.email == email.lower().strip())).scalar_one_or_none()
    if user is None or not verify_password(password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
        )
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User account is inactive.",
        )

    role_name = user.role.name if user.role else "Viewer"
    access_token, _, _ = create_access_token(str(user.id), role_name)
    refresh_token, _, _ = create_refresh_token(str(user.id), role_name)
    settings = get_settings()

    return TokenResponse(
        access_token=access_token,
        refresh_token=refresh_token,
        expires_in_minutes=settings.jwt_access_token_expire_minutes,
        user=serialize_user(user),
    )


async def refresh_access_token(db: Session, refresh_token: str) -> TokenResponse:
    invalid_exc = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid or expired refresh token.",
    )
    try:
        payload = decode_token(refresh_token)
    except jwt.PyJWTError:
        raise invalid_exc

    if payload.get("type") != "refresh":
        raise invalid_exc

    jti = payload.get("jti")
    if jti and await redis_manager.is_token_revoked(str(jti)):
        raise invalid_exc

    user_id_raw = payload.get("sub")
    if not user_id_raw:
        raise invalid_exc

    try:
        user_id = int(user_id_raw)
    except (TypeError, ValueError):
        raise invalid_exc

    user = db.execute(select(User).where(User.id == user_id)).scalar_one_or_none()
    if user is None or not user.is_active:
        raise invalid_exc

    # Rotate refresh token by revoking the used JTI
    if jti and payload.get("exp"):
        ttl = max(1, int(payload["exp"]) - int(datetime.now(timezone.utc).timestamp()))
        await redis_manager.revoke_token(str(jti), ttl)

    role_name = user.role.name if user.role else "Viewer"
    new_access, _, _ = create_access_token(str(user.id), role_name)
    new_refresh, _, _ = create_refresh_token(str(user.id), role_name)
    settings = get_settings()

    return TokenResponse(
        access_token=new_access,
        refresh_token=new_refresh,
        expires_in_minutes=settings.jwt_access_token_expire_minutes,
        user=serialize_user(user),
    )


async def revoke_jwt(token: str) -> None:
    try:
        payload = decode_token(token)
    except jwt.PyJWTError:
        return
    jti = payload.get("jti")
    exp = payload.get("exp")
    if jti and exp:
        ttl = max(1, int(exp) - int(datetime.now(timezone.utc).timestamp()))
        await redis_manager.revoke_token(str(jti), ttl)

