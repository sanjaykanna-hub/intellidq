"""
IntelliDQ application configuration.

All configuration is read from environment variables or a .env file.
No values are hardcoded — every default here is only for local development.

Uses Pydantic Settings v2 (pydantic-settings).
"""
from typing import List, Optional
from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # ── Application ───────────────────────────────────────────────────
    APP_NAME: str = "IntelliDQ"
    APP_VERSION: str = "0.1.0"
    ENVIRONMENT: str = "development"  # development | production | testing
    LOG_LEVEL: str = "INFO"

    # ── Database ──────────────────────────────────────────────────────
    DATABASE_URL: str = "postgresql+asyncpg://intellidq:intellidq_secret@localhost:5432/intellidq"
    # Sync URL for Alembic and Celery workers (no asyncpg)
    DATABASE_SYNC_URL: str = "postgresql+psycopg2://intellidq:intellidq_secret@localhost:5432/intellidq"

    # ── Redis ─────────────────────────────────────────────────────────
    REDIS_URL: str = "redis://localhost:6379/0"

    # ── Security ──────────────────────────────────────────────────────
    # Generate with: python -c "import secrets; print(secrets.token_hex(64))"
    SECRET_KEY: str = "please-change-this-to-a-random-64-byte-hex-string-in-production"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60

    # ── File Upload ───────────────────────────────────────────────────
    UPLOAD_DIR: str = "./uploads"
    MAX_UPLOAD_SIZE_MB: int = 100
    ALLOWED_EXTENSIONS: List[str] = ["csv", "xlsx"]

    # ── CORS ──────────────────────────────────────────────────────────
    # Accepts either a JSON array string '["http://localhost:5173"]'
    # or a comma-separated string "http://localhost:5173,http://localhost:3000"
    BACKEND_CORS_ORIGINS: List[str] = ["http://localhost:5173", "http://localhost:3000"]

    # ── Celery ────────────────────────────────────────────────────────
    CELERY_BROKER_URL: Optional[str] = None
    CELERY_RESULT_BACKEND: Optional[str] = None

    # ── Validators ────────────────────────────────────────────────────

    @field_validator("BACKEND_CORS_ORIGINS", mode="before")
    @classmethod
    def parse_cors_origins(cls, v):
        """
        Accept CORS origins as:
        - A list (when set programmatically in tests)
        - A JSON array string: '["http://localhost:5173"]'
        - A comma-separated string: "http://localhost:5173,http://localhost:3000"
        """
        if isinstance(v, list):
            return v
        if isinstance(v, str):
            v = v.strip()
            if v.startswith("["):
                import json
                return json.loads(v)
            return [origin.strip() for origin in v.split(",") if origin.strip()]
        return v

    @field_validator("ALLOWED_EXTENSIONS", mode="before")
    @classmethod
    def parse_allowed_extensions(cls, v):
        """Accept extensions as a list or comma-separated string."""
        if isinstance(v, list):
            return v
        if isinstance(v, str):
            v = v.strip()
            if v.startswith("["):
                import json
                return json.loads(v)
            return [ext.strip() for ext in v.split(",") if ext.strip()]
        return v

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",  # ignore unknown env vars
    )


settings = Settings()
