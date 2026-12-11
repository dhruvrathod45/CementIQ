"""Authentication, token refresh, revocation, and RBAC permission tests."""

from __future__ import annotations

from fastapi.testclient import TestClient
from sqlalchemy import select

from app.core.config import get_settings
from app.core.security import verify_password
from app.db.seed import seed_rbac_and_users
from app.models.user import User


def test_login_and_me(client: TestClient) -> None:
    s = get_settings()
    resp = client.post(
        "/api/v1/auth/login",
        json={"email": s.demo_admin_email, "password": s.demo_admin_password},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["token_type"] == "bearer"
    assert data["user"]["role"] == "Administrator"

    me = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {data['access_token']}"})
    assert me.status_code == 200
    assert me.json()["email"] == s.demo_admin_email
    assert me.json()["full_name"] == "Dhruv Alpesh Rathod"
    assert me.json()["role"] == "Administrator"


def test_invalid_login_rejected(client: TestClient) -> None:
    resp = client.post(
        "/api/v1/auth/login",
        json={"email": "admin@cementiq.example.com", "password": "wrong-password"},
    )
    assert resp.status_code == 401


def test_refresh_rotation_and_logout_revocation(client: TestClient) -> None:
    s = get_settings()
    login_resp = client.post(
        "/api/v1/auth/login",
        json={"email": s.demo_engineer_email, "password": s.demo_engineer_password},
    )
    tokens = login_resp.json()

    # Refresh issues a new token pair and revokes old refresh token
    refresh_resp = client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": tokens["refresh_token"]},
    )
    assert refresh_resp.status_code == 200
    new_tokens = refresh_resp.json()
    assert new_tokens["access_token"] != tokens["access_token"]

    # Reusing old refresh token must fail
    reuse_resp = client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": tokens["refresh_token"]},
    )
    assert reuse_resp.status_code == 401

    # Logout revokes current access token
    logout_resp = client.post(
        "/api/v1/auth/logout",
        headers={"Authorization": f"Bearer {new_tokens['access_token']}"},
    )
    assert logout_resp.status_code == 200

    me_after = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {new_tokens['access_token']}"},
    )
    assert me_after.status_code == 401


def test_viewer_rbac_restrictions(client: TestClient, viewer_headers: dict[str, str]) -> None:
    # Viewer can read equipment
    res_get = client.get("/api/v1/equipment", headers=viewer_headers)
    assert res_get.status_code == 200

    # Viewer cannot mutate equipment or run simulator
    res_post = client.post(
        "/api/v1/equipment",
        headers=viewer_headers,
        json={
            "id": "EQ-777",
            "name": "Unauthorized Mill",
            "equipment_type": "Raw Mill",
            "plant_section": "Raw Meal Preparation",
            "installation_date": "2024-01-01",
        },
    )
    assert res_post.status_code == 403

    res_sim = client.post("/api/v1/simulator/start", headers=viewer_headers)
    assert res_sim.status_code == 403


def test_admin_seed_updates_only_the_admin_name_and_is_idempotent(db_session) -> None:
    settings = get_settings()
    admin = db_session.execute(
        select(User).where(User.email == settings.demo_admin_email)
    ).scalar_one()
    admin.full_name = "Previous profile name"
    db_session.commit()
    admin_password_hash = admin.password_hash

    other_users = db_session.execute(
        select(User).where(User.email != settings.demo_admin_email)
    ).scalars().all()
    other_user_state = {
        user.email: (user.full_name, user.role_id, user.password_hash) for user in other_users
    }

    seed_rbac_and_users(db_session)
    seed_rbac_and_users(db_session)

    updated_admin = db_session.execute(
        select(User).where(User.email == settings.demo_admin_email)
    ).scalar_one()
    assert updated_admin.full_name == "Dhruv Alpesh Rathod"
    assert updated_admin.password_hash == admin_password_hash
    assert verify_password(settings.demo_admin_password, updated_admin.password_hash)
    assert {
        user.email: (user.full_name, user.role_id, user.password_hash)
        for user in db_session.execute(
            select(User).where(User.email != settings.demo_admin_email)
        ).scalars().all()
    } == other_user_state
