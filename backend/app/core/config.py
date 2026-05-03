"""Application configuration powered by pydantic-settings.

All values are read from environment variables (or a .env file) so no secrets
are hardcoded. The settings object is instantiated once and imported anywhere
configuration is needed.
"""
from __future__ import annotations

from functools import lru_cache
from typing import List, Optional

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Strongly-typed application settings."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # --- App ---------------------------------------------------------------
    APP_NAME: str = "AI Invoice Extraction API"
    APP_VERSION: str = "1.0.0"
    ENVIRONMENT: str = "development"

    # --- Database ----------------------------------------------------------
    DATABASE_URL: str = "postgresql://postgres:postgres@postgres:5432/invoice_db"
    SQLITE_DATABASE_URL: str = "sqlite:///./invoice_dev.db"
    USE_SQLITE: bool = False

    # --- Uploads -----------------------------------------------------------
    UPLOAD_DIR: str = "uploads"
    MAX_UPLOAD_SIZE_MB: int = 10
    ALLOWED_EXTENSIONS: List[str] = Field(
        default_factory=lambda: ["pdf", "png", "jpg", "jpeg", "csv"]
    )

    # --- CORS --------------------------------------------------------------
    BACKEND_CORS_ORIGINS: str = "http://localhost:5173"

    # --- LLM (optional) ----------------------------------------------------
    LLM_PROVIDER: Optional[str] = None
    LLM_API_KEY: Optional[str] = None
    LLM_MODEL: Optional[str] = None
    LLM_BASE_URL: Optional[str] = None

    @property
    def cors_origins(self) -> List[str]:
        """Normalize comma-separated CORS origins into a list."""
        return [
            origin.strip()
            for origin in self.BACKEND_CORS_ORIGINS.split(",")
            if origin.strip()
        ]

    @property
    def max_upload_bytes(self) -> int:
        return self.MAX_UPLOAD_SIZE_MB * 1024 * 1024

    @property
    def llm_enabled(self) -> bool:
        return bool(self.LLM_API_KEY and self.LLM_MODEL)

    @field_validator("ENVIRONMENT")
    @classmethod
    def _normalize_env(cls, v: str) -> str:
        return v.lower().strip()


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return a cached Settings instance (singleton)."""
    return Settings()


settings = get_settings()
