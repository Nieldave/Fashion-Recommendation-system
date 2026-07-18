"""
Builds/refreshes UserFeatureSnapshot from Profile. Call refresh_snapshot()
any time profile data the recommendation engine cares about changes
(profile update, measurements update, photo upload) — see
app/routers/profile.py.

This is the one place that reads Profile for recommendation purposes;
everything downstream reads the snapshot this writes, never Profile
directly. If you later want to enrich features with interaction history
(e.g. "colors this user tends to favorite"), that logic is added here —
querying Favorite/Feedback in addition to Profile — without the Feature
Extractor or anything downstream needing to change at all.
"""
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.profile import Profile
from app.models.feature_snapshot import UserFeatureSnapshot


async def refresh_snapshot(db: AsyncSession, user_id: str, profile: Profile) -> UserFeatureSnapshot:
    result = await db.execute(select(UserFeatureSnapshot).where(UserFeatureSnapshot.user_id == user_id))
    snapshot = result.scalar_one_or_none()
    if snapshot is None:
        snapshot = UserFeatureSnapshot(user_id=user_id)
        db.add(snapshot)

    snapshot.body_shape = profile.body_shape
    snapshot.body_shape_confidence = profile.body_shape_confidence
    snapshot.skin_tone = profile.skin_tone
    snapshot.budget = profile.budget
    snapshot.favorite_colors = profile.favorite_colors
    snapshot.favorite_brands = profile.favorite_brands
    snapshot.style_preferences = profile.style_preferences
    snapshot.occasions = profile.occasions

    await db.flush()  # caller commits — keeps this in the same transaction as the profile write
    return snapshot
