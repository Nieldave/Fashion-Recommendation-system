import uuid
from datetime import datetime

from sqlalchemy import String, Float, Integer, ForeignKey, DateTime, func, JSON
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class SearchLog(Base):
    """
    One row per recommendation-engine invocation (not per product) — what
    was searched for, and how many results came back. This is the
    "queries that mattered" trail: combined with RecommendationLog below,
    it's the raw material for training a real ranker later (what did we
    search for, what did we show, what did the user do with it — the last
    part comes from Favorite/Feedback, joined by user_id + time window).
    """
    __tablename__ = "search_logs"

    id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id: Mapped[str] = mapped_column(UUID(as_uuid=False), ForeignKey("users.id"), index=True)

    query_text: Mapped[str] = mapped_column(String)
    category: Mapped[str] = mapped_column(String)
    occasion: Mapped[str | None] = mapped_column(String, nullable=True)
    budget: Mapped[float | None] = mapped_column(Float, nullable=True)
    results_count: Mapped[int] = mapped_column(Integer)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class RecommendationLog(Base):
    """
    One row per product SHOWN to a user as a recommendation (an
    "impression"), including its rank position and full score breakdown.
    This is what lets you later ask "of the products we ranked #1, how
    often did the user actually favorite/buy them" — the core signal a
    real learned ranker needs, and something you can't reconstruct after
    the fact if you only log the final list without positions/scores.
    """
    __tablename__ = "recommendation_logs"

    id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id: Mapped[str] = mapped_column(UUID(as_uuid=False), ForeignKey("users.id"), index=True)
    search_log_id: Mapped[str | None] = mapped_column(UUID(as_uuid=False), ForeignKey("search_logs.id"), nullable=True)

    product_external_id: Mapped[str] = mapped_column(String)
    rank_position: Mapped[int] = mapped_column(Integer)  # 1 = top of the list shown to the user
    score: Mapped[float] = mapped_column(Float)
    score_breakdown: Mapped[dict] = mapped_column(JSON)  # {"body_shape": 0.8, "skin_tone": 0.6, ...}

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
