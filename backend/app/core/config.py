"""Externalized application configuration loaded from environment variables."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from urllib.parse import urlparse

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_ENV_FILE = BACKEND_ROOT / ".env"


class Settings(BaseSettings):
    """Application settings sourced from environment variables or backend/.env."""

    model_config = SettingsConfigDict(
        env_file=DEFAULT_ENV_FILE,
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    app_name: str = Field(default="AarogyaMesh AI")
    app_env: str = Field(default="development")
    app_version: str = Field(default="0.1.0")
    log_level: str = Field(default="INFO")

    database_url: str = Field(
        ...,
        description="PostgreSQL SQLAlchemy URL using psycopg driver.",
    )
    postgres_bin_dir: str = Field(
        default=r"C:\Program Files\PostgreSQL\16\bin",
        description="Optional Windows PostgreSQL bin fallback directory containing signed libpq.dll.",
    )
    db_pool_size: int = Field(default=5, ge=1, le=50)
    db_max_overflow: int = Field(default=10, ge=0, le=50)
    db_pool_timeout: int = Field(default=30, ge=1, le=120)
    db_pool_recycle: int = Field(default=1800, ge=60)
    db_echo: bool = Field(default=False)

    cors_origins: str = Field(
        default="http://localhost:5173,http://127.0.0.1:5173"
    )

    gemini_api_key: str = Field(default="")
    gemini_model: str = Field(default="gemini-3.5-flash-lite")
    gemini_timeout_seconds: float = Field(default=12.0, gt=0.5, le=60.0)
    agent_max_steps: int = Field(default=6, ge=2, le=20)

    @property
    def cors_origin_list(self) -> list[str]:
        """Return normalized CORS origin URLs."""
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    @property
    def safe_database_target(self) -> str:
        """Return redacted host:port/db string safe for logs and diagnostics."""
        parsed = urlparse(self.database_url)
        host = parsed.hostname or "unknown-host"
        port = parsed.port or 5432
        db_name = parsed.path.lstrip("/") or "unknown-db"
        return f"{host}:{port}/{db_name}"


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return cached application settings instance."""
    return Settings()
