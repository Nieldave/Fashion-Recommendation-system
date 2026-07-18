import uuid

from fastapi import APIRouter, Depends, HTTPException, Path
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.user import User
from app.models.interaction import Favorite
from app.schemas.misc import FavoriteCreate, FavoriteOut

router = APIRouter(prefix="/api/v1/favorites", tags=["favorites"])


@router.get(
    "",
    response_model=list[FavoriteOut],
    summary="List the current user's saved favorites",
    responses={401: {"description": "Missing or invalid access token"}},
)
async def list_favorites(current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Favorite).where(Favorite.user_id == current_user.id))
    return result.scalars().all()


@router.post(
    "",
    response_model=FavoriteOut,
    status_code=201,
    summary="Save a product to favorites",
    description="We don't store Amazon's (or any provider's) catalog ourselves — just enough "
    "product info to redisplay the saved card later (title, url, image, price).",
    responses={401: {"description": "Missing or invalid access token"}, 422: {"description": "Validation error"}},
)
async def add_favorite(
    payload: FavoriteCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    favorite = Favorite(id=str(uuid.uuid4()), user_id=current_user.id, **payload.model_dump())
    db.add(favorite)
    await db.commit()
    await db.refresh(favorite)
    return favorite


@router.delete(
    "/{favorite_id}",
    status_code=204,
    summary="Remove a saved favorite",
    responses={
        401: {"description": "Missing or invalid access token"},
        404: {
            "description": "Favorite doesn't exist or belongs to another user",
            "content": {"application/json": {"example": {"detail": "Favorite not found"}}},
        },
    },
)
async def remove_favorite(
    favorite_id: str = Path(description="The favorite's id, from FavoriteOut.id"),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Favorite).where(Favorite.id == favorite_id, Favorite.user_id == current_user.id)
    )
    favorite = result.scalar_one_or_none()
    if not favorite:
        raise HTTPException(status_code=404, detail="Favorite not found")
    await db.delete(favorite)
    await db.commit()
