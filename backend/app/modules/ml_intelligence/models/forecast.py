"""Forecasting models (Phase 9C).

- ForecastRecord: persisted supply/demand forecast with status and metadata.
- ForecastAccuracy: stored backtest / rolling evaluation results.
"""

from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING, Any
from uuid import UUID

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.models.organisation import Organisation
    from app.modules.policy.models.dataset_version import DatasetVersion
    from app.modules.policy.models.model_registry import ModelRegistry


class ForecastRecord(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """A persisted supply/demand forecast."""

    __tablename__ = "forecast_records"
    __table_args__ = (
        CheckConstraint(
            "forecast_type IN ('supply','demand','balance')",
            name="ck_forecast_records_type_valid",
        ),
        CheckConstraint(
            "status IN ('current','stale','insufficient_data','degraded','failed')",
            name="ck_forecast_records_status_valid",
        ),
        CheckConstraint(
            "horizon_days > 0", name="ck_forecast_records_horizon_positive"
        ),
        Index("ix_forecast_records_organisation_id", "organisation_id"),
        Index(
            "ix_forecast_records_type_scope",
            "forecast_type",
            "material_category",
            "geographic_scope",
        ),
        Index("ix_forecast_records_status_generated", "status", "generated_at"),
    )

    organisation_id: Mapped[UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("organisations.id", ondelete="RESTRICT"),
        nullable=True,
        index=True,
    )
    forecast_type: Mapped[str] = mapped_column(String(16), nullable=False, index=True)
    material_category: Mapped[str | None] = mapped_column(
        String(128), nullable=True, index=True
    )
    geographic_scope: Mapped[str | None] = mapped_column(
        String(128), nullable=True, index=True
    )
    horizon_days: Mapped[int] = mapped_column(Integer, nullable=False)
    granularity: Mapped[str] = mapped_column(
        String(16), nullable=False, server_default=text("'daily'")
    )
    model_type: Mapped[str] = mapped_column(String(32), nullable=False)
    dataset_version_id: Mapped[UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("dataset_versions.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    model_id: Mapped[UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("model_registry.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    model_version: Mapped[str | None] = mapped_column(String(64), nullable=True)

    forecast_start: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, index=True
    )
    forecast_end: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )

    forecast_values: Mapped[list[float]] = mapped_column(
        JSONB, nullable=False, server_default=text("'[]'::jsonb")
    )
    forecast_dates: Mapped[list[str]] = mapped_column(
        JSONB, nullable=False, server_default=text("'[]'::jsonb")
    )
    confidence_interval_lower: Mapped[list[float]] = mapped_column(
        JSONB, nullable=False, server_default=text("'[]'::jsonb")
    )
    confidence_interval_upper: Mapped[list[float]] = mapped_column(
        JSONB, nullable=False, server_default=text("'[]'::jsonb")
    )

    historical_std: Mapped[float | None] = mapped_column(nullable=True)
    error_metrics: Mapped[dict[str, Any]] = mapped_column(
        JSONB, nullable=False, server_default=text("'{}'::jsonb")
    )
    train_samples: Mapped[int | None] = mapped_column(Integer, nullable=True)
    test_samples: Mapped[int | None] = mapped_column(Integer, nullable=True)
    data_sufficient: Mapped[bool] = mapped_column(
        nullable=False, server_default=text("false")
    )
    warning: Mapped[str | None] = mapped_column(Text, nullable=True)

    status: Mapped[str] = mapped_column(
        String(32), nullable=False, server_default=text("'current'"), index=True
    )
    generated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=text("now()"),
        index=True,
    )
    expires_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    # Relationships
    organisation: Mapped[Organisation | None] = relationship()
    dataset_version: Mapped[DatasetVersion | None] = relationship()
    model: Mapped[ModelRegistry | None] = relationship()
    accuracy_records: Mapped[list[ForecastAccuracy]] = relationship(
        back_populates="forecast_record", cascade="all, delete-orphan"
    )

    def __repr__(self) -> str:  # pragma: no cover - debug convenience
        return (
            f"<ForecastRecord {self.forecast_type} {self.material_category} "
            f"status={self.status}>"
        )


class ForecastAccuracy(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """Stored backtest / rolling evaluation results for a forecast."""

    __tablename__ = "forecast_accuracy"
    __table_args__ = (
        CheckConstraint(
            "mae IS NULL OR mae >= 0", name="ck_forecast_accuracy_mae_non_negative"
        ),
        CheckConstraint(
            "rmse IS NULL OR rmse >= 0", name="ck_forecast_accuracy_rmse_non_negative"
        ),
        Index("ix_forecast_accuracy_organisation_id", "organisation_id"),
        Index(
            "ix_forecast_accuracy_forecast_window", "forecast_record_id", "window_start"
        ),
    )

    organisation_id: Mapped[UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("organisations.id", ondelete="RESTRICT"),
        nullable=True,
        index=True,
    )
    forecast_record_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("forecast_records.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    window_start: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, index=True
    )
    window_end: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    mae: Mapped[float | None] = mapped_column(nullable=True)
    rmse: Mapped[float | None] = mapped_column(nullable=True)
    mape: Mapped[float | None] = mapped_column(nullable=True)
    wmape: Mapped[float | None] = mapped_column(nullable=True)
    bias: Mapped[float | None] = mapped_column(nullable=True)
    interval_coverage: Mapped[float | None] = mapped_column(nullable=True)
    test_samples: Mapped[int | None] = mapped_column(Integer, nullable=True)

    # Relationships
    organisation: Mapped[Organisation | None] = relationship()
    forecast_record: Mapped[ForecastRecord] = relationship(
        back_populates="accuracy_records"
    )

    def __repr__(self) -> str:  # pragma: no cover - debug convenience
        return f"<ForecastAccuracy forecast={self.forecast_record_id} mae={self.mae}>"
