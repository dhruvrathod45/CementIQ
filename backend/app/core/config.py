"""Application settings loaded from environment variables."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import List

from pydantic import Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

DEFAULT_JWT_SECRET_KEY = "dev-only-change-this-32-byte-minimum-secret-key-cementiq"
DEFAULT_DEMO_PASSWORDS = {
    "CementIQ!Admin2026",
    "CementIQ!Manager2026",
    "CementIQ!Engineer2026",
    "CementIQ!Viewer2026",
}


class Settings(BaseSettings):
    """Centralized configuration for the CementIQ backend."""

    model_config = SettingsConfigDict(
        env_file=(
            str(Path(__file__).resolve().parents[2] / ".env"),
            ".env",
        ),
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    app_name: str = "CementIQ"
    environment: str = "development"
    log_level: str = "INFO"
    api_v1_prefix: str = "/api/v1"

    database_url: str = "sqlite+pysqlite:///./cementiq_local.db"
    redis_url: str = "memory://"
    use_inmemory_redis_fallback: bool = True

    jwt_secret_key: str = DEFAULT_JWT_SECRET_KEY
    jwt_algorithm: str = "HS256"
    jwt_access_token_expire_minutes: int = 60
    jwt_refresh_token_expire_days: int = 7

    cors_origins: str = "http://localhost:5173,http://localhost:3000,http://127.0.0.1:5173"

    ml_model_dir: str = str(Path(__file__).resolve().parents[3] / "ml" / "models")
    risk_threshold_medium: float = Field(default=0.30, ge=0.0, le=1.0)
    risk_threshold_high: float = Field(default=0.60, ge=0.0, le=1.0)
    risk_threshold_critical: float = Field(default=0.80, ge=0.0, le=1.0)

    simulator_interval_seconds: int = Field(default=5, ge=1, le=300)
    simulator_auto_start: bool = False
    emission_factor_kg_co2_per_kwh: float = Field(default=0.72, gt=0.0)
    demo_plant_name: str = "CementIQ Demo Facility — Kiln Line A (Synthetic Data)"

    # Thresholds for automated alerting
    temp_warning_threshold_c: float = 115.0
    temp_critical_threshold_c: float = 135.0
    vibration_warning_threshold_mms: float = 4.2
    vibration_critical_threshold_mms: float = 5.5
    energy_anomaly_multiplier: float = 1.30

    # Development demo seed credentials (must be changed before any production deployment)
    demo_admin_email: str = "admin@cementiq.example.com"
    demo_admin_password: str = "CementIQ!Admin2026"
    demo_manager_email: str = "manager@cementiq.example.com"
    demo_manager_password: str = "CementIQ!Manager2026"
    demo_engineer_email: str = "engineer@cementiq.example.com"
    demo_engineer_password: str = "CementIQ!Engineer2026"
    demo_viewer_email: str = "viewer@cementiq.example.com"
    demo_viewer_password: str = "CementIQ!Viewer2026"

    @model_validator(mode="after")
    def validate_production_configuration(self) -> Settings:
        if self.environment.lower() not in {"prod", "production"}:
            return self

        requirements: list[str] = []
        if self.jwt_secret_key == DEFAULT_JWT_SECRET_KEY or len(self.jwt_secret_key) < 32:
            requirements.append("a unique JWT secret of at least 32 characters")
        if self.database_url.startswith("sqlite") or "cementiq_dev_password_change_me" in self.database_url:
            requirements.append("a non-development PostgreSQL connection")
        if self.redis_url.startswith("memory://") or self.use_inmemory_redis_fallback:
            requirements.append("Redis with the in-memory fallback disabled")
        demo_passwords = (
            self.demo_admin_password,
            self.demo_manager_password,
            self.demo_engineer_password,
            self.demo_viewer_password,
        )
        if any(password in DEFAULT_DEMO_PASSWORDS for password in demo_passwords) or len(
            set(demo_passwords)
        ) != len(demo_passwords):
            requirements.append("unique demo-account passwords")
        if any(origin.startswith(("http://localhost", "http://127.0.0.1")) for origin in self.cors_origin_list):
            requirements.append("non-local CORS origins")
        if self.simulator_auto_start:
            requirements.append("the synthetic sensor simulator disabled")
        if requirements:
            raise ValueError(
                "Invalid production configuration; set " + ", ".join(requirements) + "."
            )
        return self

    @property
    def cors_origin_list(self) -> List[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    @property
    def resolved_database_url(self) -> str:
        url = self.database_url
        prefix = "sqlite+pysqlite:///./"
        if url.startswith(prefix):
            rel = url[len(prefix) :]
            db_path = (Path(__file__).resolve().parents[2] / rel).resolve()
            return f"sqlite+pysqlite:///{db_path.as_posix()}"
        postgres_prefix = "postgresql://"
        if url.startswith(postgres_prefix):
            return f"postgresql+psycopg://{url[len(postgres_prefix):]}"
        return url

    @property
    def resolved_model_dir(self) -> Path:
        p = Path(self.ml_model_dir)
        if not p.is_absolute():
            p = (Path(__file__).resolve().parents[2] / p).resolve()
        return p


@lru_cache
def get_settings() -> Settings:
    """Return cached Settings instance."""
    return Settings()

