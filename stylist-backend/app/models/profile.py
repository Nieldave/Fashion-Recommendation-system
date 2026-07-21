import uuid
from datetime import datetime

from sqlalchemy import String, Integer, Float, ForeignKey, DateTime, func, JSON
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class Profile(Base):
    __tablename__ = "profiles"

    id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id: Mapped[str] = mapped_column(UUID(as_uuid=False), ForeignKey("users.id"), unique=True)

    photo_url: Mapped[str | None] = mapped_column(String, nullable=True)
    body_shape: Mapped[str | None] = mapped_column(String, nullable=True)   # e.g. "hourglass" — set by vision pipeline
    body_shape_confidence: Mapped[float | None] = mapped_column(Float, nullable=True)  # 0-1, from classifier.py
    latest_measurement_log_id: Mapped[str | None] = mapped_column(String, nullable=True)  # FK-like ref to body_measurement_logs, see BodyShapeFeedbackCreate
    skin_tone: Mapped[str | None] = mapped_column(String, nullable=True)    # e.g. "warm"
    skin_tone_confidence: Mapped[float | None] = mapped_column(Float, nullable=True)  # 0-1, from skin_tone.py

    age: Mapped[int | None] = mapped_column(Integer, nullable=True)
    gender: Mapped[str | None] = mapped_column(String, nullable=True)
    height_cm: Mapped[float | None] = mapped_column(Float, nullable=True)
    weight_kg: Mapped[float | None] = mapped_column(Float, nullable=True)
    occupation: Mapped[str | None] = mapped_column(String, nullable=True)

    favorite_colors: Mapped[list | None] = mapped_column(JSON, nullable=True)
    favorite_brands: Mapped[list | None] = mapped_column(JSON, nullable=True)
    budget: Mapped[float | None] = mapped_column(Float, nullable=True)
    style_preferences: Mapped[list | None] = mapped_column(JSON, nullable=True)  # ["Casual", "Old Money", ...]
    occasions: Mapped[list | None] = mapped_column(JSON, nullable=True)          # ["Office", "Wedding", ...]

    # Measurements — optional
    chest_cm: Mapped[float | None] = mapped_column(Float, nullable=True)
    waist_cm: Mapped[float | None] = mapped_column(Float, nullable=True)
    hip_cm: Mapped[float | None] = mapped_column(Float, nullable=True)
    shoulder_cm: Mapped[float | None] = mapped_column(Float, nullable=True)

    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    user = relationship("User", back_populates="profile")
