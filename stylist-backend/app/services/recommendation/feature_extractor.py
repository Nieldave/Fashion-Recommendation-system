"""
Layer 1: Feature Extractor.

Reads UserFeatureSnapshot (app/models/feature_snapshot.py) and returns a
plain FeatureVector the rest of the pipeline consumes. This is the ONLY
place that touches the snapshot table — Rule Engine, Ranking Engine, Query
Builder, and the providers all just receive a FeatureVector and never
query the database themselves.
"""
from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.feature_snapshot import UserFeatureSnapshot


class FeaturesUnavailableError(Exception):
    """Raised when there's no usable snapshot yet (e.g. user hasn't completed onboarding)."""


@dataclass
class FeatureVector:
    body_shape: str
    body_shape_confidence: float | None
    skin_tone: str
    budget: float | None
    favorite_colors: list[str]
    favorite_brands: list[str]
    style_preferences: list[str]
    occasions: list[str]


async def extract_features(db: AsyncSession, user_id: str) -> FeatureVector:
    result = await db.execute(select(UserFeatureSnapshot).where(UserFeatureSnapshot.user_id == user_id))
    snapshot = result.scalar_one_or_none()

    if snapshot is None or not snapshot.body_shape or not snapshot.skin_tone:
        raise FeaturesUnavailableError(
            "Complete photo upload first so we know your body shape and skin tone"
        )

    return FeatureVector(
        body_shape=snapshot.body_shape,
        body_shape_confidence=snapshot.body_shape_confidence,
        skin_tone=snapshot.skin_tone,
        budget=snapshot.budget,
        favorite_colors=snapshot.favorite_colors or [],
        favorite_brands=snapshot.favorite_brands or [],
        style_preferences=snapshot.style_preferences or [],
        occasions=snapshot.occasions or [],
    )
