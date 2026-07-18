import uuid
from datetime import datetime

from sqlalchemy import String, Float, ForeignKey, DateTime, func, JSON
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class UserFeatureSnapshot(Base):
    """
    Denormalized, recommendation-engine-ready view of a user — one row per
    user, rebuilt whenever their profile changes (see
    app/services/recommendation/snapshot_builder.py).

    Why this table exists: without it, the Feature Extractor layer would
    need to query Profile (and, later, aggregated Feedback/Favorites
    history) directly on every single recommendation request. This table
    is that read, done once at write-time instead of at every read-time —
    the recommendation engine only ever reads FROM here, never from
    Profile/Feedback/Favorites directly. When you later enrich features
    with interaction history (e.g. "colors this user has rated highly"),
    that logic lives entirely in snapshot_builder.py — the engine's read
    path doesn't change.
    """
    __tablename__ = "user_feature_snapshots"

    user_id: Mapped[str] = mapped_column(UUID(as_uuid=False), ForeignKey("users.id"), primary_key=True)

    body_shape: Mapped[str | None] = mapped_column(String, nullable=True)
    body_shape_confidence: Mapped[float | None] = mapped_column(Float, nullable=True)
    skin_tone: Mapped[str | None] = mapped_column(String, nullable=True)
    budget: Mapped[float | None] = mapped_column(Float, nullable=True)
    favorite_colors: Mapped[list | None] = mapped_column(JSON, nullable=True)
    favorite_brands: Mapped[list | None] = mapped_column(JSON, nullable=True)
    style_preferences: Mapped[list | None] = mapped_column(JSON, nullable=True)
    occasions: Mapped[list | None] = mapped_column(JSON, nullable=True)

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )
