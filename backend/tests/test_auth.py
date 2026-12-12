"""Authentication, token refresh, revocation, and RBAC permission tests."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select

from app.core.config import get_settings
from app.core.security import verify_password
from app.db.seed import seed_rbac_and_users
from app.models.user import User


@pytest.mark.parametrize(
    ("email_setting", "password_setting", "expected_role", "expected_permissions"),
    [
        (
            "demo_admin_email",
            "demo_admin_password",
            "Administrator",
            {
                "equipment:read",
                "equipment:write",
                "equipment:delete",
                "sensors:read",
                "sensors:write",
                "predictions:run",
                "alerts:manage",
                "maintenance:write",
                "simulator:control",
            },
        ),
        (
            "demo_manager_email",
            "demo_manager_password",
            "Plant Manager",
            {
                "equipment:read",
                "equipment:write",
                "equipment:delete",
                "sensors:read",
                "sensors:write",
                "predictions:run",
                "alerts:manage",
                "maintenance:write",
                "simulator:control",
            },
        ),
        (
            "demo_engineer_email",
            "demo_engineer_password",
            "Maintenance Engineer",
            {
                "equipment:read",
                "equipment:write",
                "sensors:read",
                "sensors:write",
                "predictions:run",
                "alerts:manage",
                "maintenance:write",
                "simulator:control",
            },
        ),
        (
            "demo_viewer_email",
            "demo_viewer_password",
            "Viewer",
            {"equipment:read", "sensors:read"},
        ),
    ],
)
def test_each_demo_account_authenticates_with_its_role_permissions(
    client: TestClient,
    email_setting: str,
    password_setting: str,
    expected_role: str,
    expected_permissions: set[str],
) -> None:
    settings = get_settings()
    email = getattr(settings, email_setting)
    password = getattr(settings, password_setting)

    response = client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": password},
    )

    assert response.status_code == 200
    data = response.json()
    assert data["user"]["role"] == expected_role
    assert set(data["user"]["permissions"]) == expected_permissions
    me = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {data['access_token']}"},
    )
    assert me.status_code == 200
    assert me.json()["email"] == email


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


def test_demo_account_listing_contains_only_working_seeded_credentials(client: TestClient) -> None:
    settings = get_settings()
    response = client.get("/api/v1/auth/demo-accounts")

    assert response.status_code == 200
    accounts = {account["role"]: account for account in response.json()}
    assert set(accounts) == {
        "Administrator",
        "Plant Manager",
        "Maintenance Engineer",
        "Viewer",
    }
    for email_setting, password_setting, role in (
        ("demo_admin_email", "demo_admin_password", "Administrator"),
        ("demo_manager_email", "demo_manager_password", "Plant Manager"),
        ("demo_engineer_email", "demo_engineer_password", "Maintenance Engineer"),
        ("demo_viewer_email", "demo_viewer_password", "Viewer"),
    ):
        account = accounts[role]
        assert account["email"] == getattr(settings, email_setting)
        assert account["password"] == getattr(settings, password_setting)
        assert client.post(
            "/api/v1/auth/login",
            json={"email": account["email"], "password": account["password"]},
        ).status_code == 200


def test_demo_account_listing_is_disabled_outside_development(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(get_settings(), "environment", "production")

    response = client.get("/api/v1/auth/demo-accounts")

    assert response.status_code == 404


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
