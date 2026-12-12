"""Configuration guardrails for production deployments."""

from __future__ import annotations

from types import SimpleNamespace

import pytest
from pydantic import ValidationError

from app.core.config import Settings
from app.db import seed


@pytest.mark.parametrize(
    ("database_url", "expected_url"),
    [
        (
            "postgresql://db-user:db-password@ep-example.neon.tech/cementiq?sslmode=require",
            "postgresql+psycopg://db-user:db-password@ep-example.neon.tech/cementiq?sslmode=require",
        ),
        (
            "postgresql+psycopg://db-user:db-password@ep-example.neon.tech/cementiq?sslmode=require",
            "postgresql+psycopg://db-user:db-password@ep-example.neon.tech/cementiq?sslmode=require",
        ),
    ],
)
def test_postgresql_url_uses_psycopg_driver(
    database_url: str,
    expected_url: str,
) -> None:
    assert Settings(database_url=database_url).resolved_database_url == expected_url


def test_production_settings_reject_development_defaults() -> None:
    with pytest.raises(ValidationError, match="Invalid production configuration"):
        Settings(environment="production")


def test_production_settings_accept_explicit_secure_values() -> None:
    settings = Settings(
        environment="production",
        database_url="postgresql+psycopg://cementiq:strong-db-secret@postgres:5432/cementiq",
        redis_url="redis://redis:6379/0",
        use_inmemory_redis_fallback=False,
        jwt_secret_key="a-unique-production-signing-secret-with-48-bytes",
        cors_origins="https://cementiq.example.com",
        demo_admin_password="Admin-unique-production-secret-1",
        demo_manager_password="Manager-unique-production-secret-2",
        demo_engineer_password="Engineer-unique-production-secret-3",
        demo_viewer_password="Viewer-unique-production-secret-4",
        simulator_auto_start=False,
    )

    assert settings.environment == "production"


def test_synthetic_seed_is_blocked_outside_development_and_test(db_session, monkeypatch) -> None:
    monkeypatch.setattr(
        seed,
        "get_settings",
        lambda: SimpleNamespace(environment="production"),
    )

    with pytest.raises(RuntimeError, match="only in development or test"):
        seed.seed_database(db_session)
