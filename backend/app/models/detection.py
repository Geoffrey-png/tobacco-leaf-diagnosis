from datetime import datetime, timezone
from enum import Enum

from sqlalchemy import DateTime, Enum as SqlEnum, Float, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.db.session import Base


class DetectionStatus(str, Enum):
    pending_model = "pending_model"
    completed = "completed"
    failed = "failed"


class DetectionRecord(Base):
    __tablename__ = "detection_records"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    original_filename: Mapped[str] = mapped_column(String(255), nullable=False)
    stored_filename: Mapped[str] = mapped_column(String(255), nullable=False)
    content_type: Mapped[str] = mapped_column(String(120), nullable=False)
    image_path: Mapped[str] = mapped_column(String(500), nullable=False)
    output_path: Mapped[str | None] = mapped_column(String(500), nullable=True)
    status: Mapped[DetectionStatus] = mapped_column(SqlEnum(DetectionStatus), nullable=False)
    message: Mapped[str] = mapped_column(String(255), nullable=False)
    risk_level: Mapped[str] = mapped_column(String(50), nullable=False, default="unknown")
    result_code: Mapped[str] = mapped_column(String(80), nullable=False, default="model_not_ready")
    boxes_json: Mapped[str] = mapped_column(Text, nullable=False, default="[]")
    inference_ms: Mapped[float | None] = mapped_column(Float, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=lambda: datetime.now(timezone.utc), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
        nullable=False,
    )
