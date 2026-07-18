import uuid

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.user import User
from app.models.interaction import Feedback
from app.schemas.misc import FeedbackCreate

router = APIRouter(prefix="/api/v1/feedback", tags=["feedback"])


@router.post(
    "",
    status_code=201,
    summary="Submit product feedback (rating, fit, comment)",
    description="This is the data source for a future real recommendation model — every "
    "rating/fit-tag/comment is stored per product/user for later analysis, not just displayed "
    "back to the user.",
    responses={
        201: {"content": {"application/json": {"example": {"status": "recorded"}}}},
        401: {"description": "Missing or invalid access token"},
        422: {"description": "Validation error — e.g. rating out of 1-5 range"},
    },
)
async def submit_feedback(
    payload: FeedbackCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    feedback = Feedback(id=str(uuid.uuid4()), user_id=current_user.id, **payload.model_dump())
    db.add(feedback)
    await db.commit()
    return {"status": "recorded"}
