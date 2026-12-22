from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import Field, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parents[2]
PROJECT_ROOT = BACKEND_DIR.parent


class Settings(BaseSettings):
    """Application configuration loaded from environment variables and backend/.env."""

    model_config = SettingsConfigDict(
        env_file=str(BACKEND_DIR / ".env"),
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    app_name: str = "CIRCUIT"
    app_env: Literal["development", "test", "production"] = "development"
    debug: bool = False
    version: str = "0.1.0"

    api_prefix: str = "/api/v1"

    database_url: str
    test_database_url: str | None = None

    jwt_secret_key: str
    jwt_algorithm: Literal["HS256"] = "HS256"
    access_token_expire_minutes: int = Field(default=15, ge=1, le=1440)
    refresh_token_expire_days: int = Field(default=7, ge=1, le=90)
    refresh_cookie_secure: bool = False

    frontend_url: str = "http://localhost:5173"
    cors_origins: str = "http://localhost:5173"

    # Industrial document ingestion. Storage lives outside the frontend tree and is never
    # served by a static route; files are addressed by organisation/document UUID keys only.
    storage_backend: Literal["local"] = "local"
    document_storage_path: Path = PROJECT_ROOT / "storage" / "documents"
    upload_chunk_size_bytes: int = Field(
        default=1024 * 1024, ge=4096, le=16 * 1024 * 1024
    )
    max_upload_pdf_bytes: int = Field(default=25 * 1024 * 1024, ge=1024)
    max_upload_docx_bytes: int = Field(default=20 * 1024 * 1024, ge=1024)
    max_upload_xlsx_bytes: int = Field(default=20 * 1024 * 1024, ge=1024)
    max_upload_csv_bytes: int = Field(default=10 * 1024 * 1024, ge=1024)
    ingestion_max_csv_rows: int = Field(default=100_000, ge=1)
    ingestion_max_csv_columns: int = Field(default=256, ge=1)
    ingestion_max_csv_field_chars: int = Field(default=1_000_000, ge=1)
    ingestion_max_archive_entries: int = Field(default=2_000, ge=1)
    ingestion_max_uncompressed_bytes: int = Field(default=150 * 1024 * 1024, ge=1024)
    ingestion_max_compression_ratio: float = Field(default=100.0, gt=0)
    ingestion_max_attempts: int = Field(default=3, ge=1, le=10)
    ingestion_auto_process: bool = True

    @field_validator("document_storage_path")
    @classmethod
    def resolve_storage_path(cls, value: Path) -> Path:
        path = value if value.is_absolute() else PROJECT_ROOT / value
        return path.resolve()

    @field_validator("api_prefix")
    @classmethod
    def validate_api_prefix(cls, value: str) -> str:
        if not value.startswith("/") or value.endswith("/"):
            raise ValueError(
                "API_PREFIX must start with '/' and must not end with '/'."
            )
        return value

    @field_validator("database_url", "test_database_url")
    @classmethod
    def validate_database_url(cls, value: str | None) -> str | None:
        if value is not None and not value.startswith("postgresql+psycopg://"):
            raise ValueError("Database URLs must use the postgresql+psycopg:// driver.")
        return value

    @field_validator("jwt_secret_key")
    @classmethod
    def validate_jwt_secret(cls, value: str) -> str:
        if value == "CHANGE_ME" or len(value) < 32:
            raise ValueError(
                "JWT_SECRET_KEY must be at least 32 characters and must not be CHANGE_ME."
            )
        return value

    @model_validator(mode="after")
    def validate_environment(self) -> "Settings":
        if self.app_env == "production":
            if self.debug:
                raise ValueError("DEBUG must be false in production.")
            if not self.refresh_cookie_secure:
                raise ValueError("REFRESH_COOKIE_SECURE must be true in production.")
        return self

    @property
    def cors_origin_list(self) -> list[str]:
        origins = [
            origin.strip() for origin in self.cors_origins.split(",") if origin.strip()
        ]
        if not origins:
            raise ValueError("CORS_ORIGINS must contain at least one origin.")
        return origins

    @property
    def refresh_cookie_max_age(self) -> int:
        return self.refresh_token_expire_days * 24 * 60 * 60

    @property
    def upload_limits_by_format(self) -> dict[str, int]:
        return {
            "PDF": self.max_upload_pdf_bytes,
            "DOCX": self.max_upload_docx_bytes,
            "XLSX": self.max_upload_xlsx_bytes,
            "CSV": self.max_upload_csv_bytes,
        }

    @property
    def max_upload_bytes(self) -> int:
        return max(self.upload_limits_by_format.values())


@lru_cache
def get_settings() -> Settings:
    return Settings()
