import uuid
from datetime import datetime

from sqlalchemy import String, Float, ForeignKey, DateTime, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class BodyMeasurementLog(Base):
    """
    Append-only log of every body-shape extraction — one row per photo
    upload, not overwritten like Profile.body_shape is. This is the raw
    material for a future ML dataset: Profile always reflects the most
    recent result, but this table keeps the full history (including the
    exact ratios that led to each prediction), which you need for anything
    beyond "what's the user's shape right now" — e.g. "did our predictions
    get more consistent over time", or building a training set.
    """
    __tablename__ = "body_measurement_logs"

    id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id: Mapped[str] = mapped_column(UUID(as_uuid=False), ForeignKey("users.id"), index=True)

    shoulder_width_px: Mapped[float] = mapped_column(Float)
    waist_width_px: Mapped[float] = mapped_column(Float)
    hip_width_px: Mapped[float] = mapped_column(Float)
    shoulder_to_hip: Mapped[float] = mapped_column(Float)
    waist_to_hip: Mapped[float] = mapped_column(Float)
    waist_to_shoulder: Mapped[float] = mapped_column(Float)

    predicted_body_shape: Mapped[str] = mapped_column(String)
    confidence: Mapped[float] = mapped_column(Float)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    user = relationship("User", back_populates="measurement_logs")


class BodyShapeFeedback(Base):
    """
    User corrections to a body-shape prediction — "no, I'm actually a
    rectangle, not an hourglass". This is the labeled training data the
    rule-based classifier doesn't have today: once this table has a few
    hundred rows, train ml/training/train_classifier.py on it.
    """
    __tablename__ = "body_shape_feedback"

    id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id: Mapped[str] = mapped_column(UUID(as_uuid=False), ForeignKey("users.id"), index=True)
    measurement_log_id: Mapped[str | None] = mapped_column(
        UUID(as_uuid=False), ForeignKey("body_measurement_logs.id"), nullable=True
    )

    predicted_shape: Mapped[str] = mapped_column(String)
    predicted_confidence: Mapped[float] = mapped_column(Float)
    user_selected_shape: Mapped[str] = mapped_column(String)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    user = relationship("User", back_populates="body_shape_feedback")
