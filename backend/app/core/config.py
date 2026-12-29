from __future__ import annotations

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

    # --- Core application ---
    app_name: str = "CIRCUIT"
    app_env: Literal["development", "test", "production"] = "development"
    debug: bool = False
    version: str = "0.1.0"

    api_prefix: str = "/api/v1"

    database_url: str
    test_database_url: str | None = None
    migration_database_url: str | None = None
    worker_database_url: str | None = None
    readonly_database_url: str | None = None
    # Explicit allow-list for platform operations that affect global models.
    # Tenant ADMIN role alone never grants these powers.
    platform_operator_user_ids: list[str] = Field(default_factory=list)

    # --- Authentication / tokens ---
    jwt_secret_key: str
    jwt_algorithm: Literal["HS256"] = "HS256"
    access_token_expire_minutes: int = Field(default=15, ge=1, le=1440)
    refresh_token_expire_days: int = Field(default=7, ge=1, le=90)
    refresh_cookie_secure: bool = False
    refresh_cookie_name: str = "circuit_refresh_token"
    # MFA (TOTP) for administrators.
    mfa_issuer: str = "CIRCUIT"
    mfa_required_for_roles: str = "ADMIN"

    # --- Frontend / CORS / trusted hosts ---
    frontend_url: str = "http://localhost:5173"
    cors_origins: str = "http://localhost:5173"
    trusted_hosts: str = "localhost,127.0.0.1"

    # --- Redis (queues, rate limiting, caching) ---
    redis_url: str = "redis://localhost:6379/0"
    redis_queue_db: int = 0
    redis_rate_limit_db: int = 1
    redis_cache_db: int = 2

    # --- Background workers (Module A) ---
    worker_concurrency: int = Field(default=2, ge=1, le=32)
    job_default_max_attempts: int = Field(default=3, ge=1, le=20)
    job_base_backoff_seconds: float = Field(default=2.0, ge=0.1)
    job_max_backoff_seconds: float = Field(default=3600.0, ge=1.0)
    job_processing_timeout_seconds: int = Field(default=1800, ge=30, le=86400)
    ingestion_auto_process: bool = True

    # --- Document ingestion ---
    storage_backend: Literal["local", "s3"] = "local"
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

    # --- ML inference (Phase 3/5) ---
    # NuExtract3 is served locally with MLX-VLM on Apple Silicon.  The model
    # revision is pinned to a Hugging Face commit hash.
    ml_extraction_model_id: str = "numind/NuExtract3-mlx-5bits"
    ml_extraction_model_revision: str = "92fcde6df227e9c997cecb968ba527b0ef370bd5"
    ml_extraction_enabled: bool = True
    # Local OCR fallback used when no hosted inference service is available.
    ml_ocr_engine: str = "tesseract"
    # Name similarity model (bge-small-en-v1.5) for material name matching.
    ml_name_model_id: str = "BAAI/bge-small-en-v1.5"
    ml_name_model_revision: str = "5c38ec7c405ec4b44b94cc5a9bb96e735b38267a"
    # Master switch for every registered ML model (API starts without a GPU).
    ml_models_enabled: bool = True

    # --- Malware scanning (document security) ---
    malware_scan_enabled: bool = False
    malware_scan_engine: Literal["clamav"] = "clamav"
    clamav_binary: str = "clamscan"
    clamav_database_dir: str | None = None
    malware_scan_timeout_seconds: int = Field(default=30, ge=1, le=600)
    malware_scan_retries: int = Field(default=1, ge=0, le=5)

    # --- Transactional outbox (Module B) ---
    outbox_poll_interval_seconds: float = Field(default=5.0, ge=0.5)
    outbox_max_attempts: int = Field(default=5, ge=1, le=50)
    outbox_base_backoff_seconds: float = Field(default=10.0, ge=1.0)

    # --- Notifications (Module C) ---
    notification_max_attempts: int = Field(default=5, ge=1, le=50)
    notification_email_provider: Literal["stub", "smtp", "ses"] = "stub"
    notification_smtp_host: str | None = None
    notification_smtp_port: int = Field(default=587, ge=1, le=65535)
    notification_smtp_username: str | None = None
    notification_from_email: str = "noreply@circuit.local"

    # --- Security (Module E) ---
    rate_limit_enabled: bool = True
    rate_limit_login_per_minute: int = Field(default=5, ge=1)
    rate_limit_register_per_minute: int = Field(default=3, ge=1)
    rate_limit_refresh_per_minute: int = Field(default=10, ge=1)
    rate_limit_api_per_minute: int = Field(default=300, ge=1)
    csrf_enabled: bool = True
    csrf_token_name: str = "circuit_csrf_token"
    # Field-level encryption for sensitive columns.
    field_encryption_key: str | None = None

    # --- Observability (Module F) ---
    otel_service_name: str = "circuit-backend"
    otel_exporter_otlp_endpoint: str | None = None
    otel_enabled: bool = False

    # --- Database reliability (Module D) ---
    db_pool_size: int = Field(default=10, ge=1, le=200)
    db_max_overflow: int = Field(default=20, ge=0, le=200)
    db_pool_timeout: int = Field(default=30, ge=1, le=300)
    db_pool_recycle: int = Field(default=1800, ge=60, le=86400)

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

    @field_validator(
        "database_url",
        "test_database_url",
        "migration_database_url",
        "worker_database_url",
        "readonly_database_url",
    )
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

    @field_validator("redis_url")
    @classmethod
    def validate_redis_url(cls, value: str) -> str:
        if not value.startswith("redis://") and not value.startswith("rediss://"):
            raise ValueError("REDIS_URL must use the redis:// or rediss:// scheme.")
        return value

    @field_validator("field_encryption_key")
    @classmethod
    def validate_field_encryption_key(cls, value: str | None) -> str | None:
        if value is not None and len(value) < 32:
            raise ValueError("FIELD_ENCRYPTION_KEY must be at least 32 characters.")
        return value

    @model_validator(mode="after")
    def validate_environment(self) -> Settings:
        if self.app_env == "production":
            if self.debug:
                raise ValueError("DEBUG must be false in production.")
            if not self.refresh_cookie_secure:
                raise ValueError("REFRESH_COOKIE_SECURE must be true in production.")
            if not self.rate_limit_enabled:
                raise ValueError("RATE_LIMIT_ENABLED must be true in production.")
            if self.redis_url.startswith("redis://"):
                raise ValueError("REDIS_URL must use rediss:// in production.")
            if not self.malware_scan_enabled:
                raise ValueError(
                    "MALWARE_SCAN_ENABLED must be true in production "
                    "(fail-closed document malware scanning is mandatory)."
                )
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
    def trusted_host_list(self) -> list[str]:
        hosts = [host.strip() for host in self.trusted_hosts.split(",") if host.strip()]
        if not hosts:
            raise ValueError("TRUSTED_HOSTS must contain at least one host.")
        return hosts

    @property
    def refresh_cookie_max_age(self) -> int:
        return self.refresh_token_expire_days * 24 * 60 * 60

    @property
    def mfa_required_role_list(self) -> list[str]:
        return [
            role.strip()
            for role in self.mfa_required_for_roles.split(",")
            if role.strip()
        ]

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
