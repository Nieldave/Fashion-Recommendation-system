from fastapi import APIRouter, Depends
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.security import get_current_admin
from app.models.user import User
from app.models.profile import Profile
from app.models.interaction import Feedback

router = APIRouter(prefix="/api/v1/admin", tags=["admin"], dependencies=[Depends(get_current_admin)])


@router.get(
    "/stats",
    summary="Admin dashboard statistics",
    description="Requires an admin account (User.is_admin=True). "
    "NOTE: this currently covers user/feedback counts and body-shape/skin-tone distribution only — "
    "most-searched-keywords, most-recommended-products, and most-favorited-products are planned "
    "additions once search_logs / recommendation_logs tables exist.",
    responses={
        401: {"description": "Missing or invalid access token"},
        403: {
            "description": "Authenticated but not an admin",
            "content": {"application/json": {"example": {"detail": "Admin access required"}}},
        },
        200: {
            "content": {
                "application/json": {
                    "example": {
                        "user_count": 128,
                        "feedback_count": 340,
                        "popular_body_shapes": {"hourglass": 40, "pear": 30},
                        "popular_skin_tones": {"warm": 60, "cool": 50},
                    }
                }
            }
        },
    },
)
async def stats(db: AsyncSession = Depends(get_db)):
    user_count = (await db.execute(select(func.count()).select_from(User))).scalar_one()
    feedback_count = (await db.execute(select(func.count()).select_from(Feedback))).scalar_one()

    body_shapes = (
        await db.execute(select(Profile.body_shape, func.count()).group_by(Profile.body_shape))
    ).all()
    skin_tones = (
        await db.execute(select(Profile.skin_tone, func.count()).group_by(Profile.skin_tone))
    ).all()

    return {
        "user_count": user_count,
        "feedback_count": feedback_count,
        "popular_body_shapes": dict(body_shapes),
        "popular_skin_tones": dict(skin_tones),
    }
