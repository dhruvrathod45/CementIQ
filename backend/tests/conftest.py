"""Pytest fixtures providing isolated test database and authenticated FastAPI client."""

from __future__ import annotations

import os
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

BACKEND_DIR = Path(__file__).resolve().parents[1]
ROOT_DIR = BACKEND_DIR.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

os.environ.setdefault("REDIS_URL", "memory://")
os.environ.setdefault("USE_INMEMORY_REDIS_FALLBACK", "true")

from app.core.config import get_settings  # noqa: E402
from app.db.base import Base  # noqa: E402
from app.db.seed import seed_database  # noqa: E402
from app.db.session import get_db  # noqa: E402
from app.main import app  # noqa: E402


@pytest.fixture(scope="session")
def test_engine():
    engine = create_engine(
        "sqlite+pysqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
        future=True,
    )
    Base.metadata.create_all(bind=engine)
    return engine


@pytest.fixture(scope="session")
def seeded_session_factory(test_engine):
    TestingSessionLocal = sessionmaker(
        bind=test_engine, autocommit=False, autoflush=False, expire_on_commit=False
    )
    with TestingSessionLocal() as db:
        seed_database(db)
    return TestingSessionLocal


@pytest.fixture()
def db_session(seeded_session_factory):
    with seeded_session_factory() as db:
        yield db


@pytest.fixture()
def client(seeded_session_factory):
    def override_get_db():
        with seeded_session_factory() as db:
            yield db

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()


def _login_headers(client: TestClient, email: str, password: str) -> dict[str, str]:
    resp = client.post("/api/v1/auth/login", json={"email": email, "password": password})
    assert resp.status_code == 200, resp.text
    token = resp.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture()
def admin_headers(client: TestClient) -> dict[str, str]:
    s = get_settings()
    return _login_headers(client, s.demo_admin_email, s.demo_admin_password)


@pytest.fixture()
def engineer_headers(client: TestClient) -> dict[str, str]:
    s = get_settings()
    return _login_headers(client, s.demo_engineer_email, s.demo_engineer_password)


@pytest.fixture()
def viewer_headers(client: TestClient) -> dict[str, str]:
    s = get_settings()
    return _login_headers(client, s.demo_viewer_email, s.demo_viewer_password)

