from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.user import User
from app.schemas.misc import RecommendationItem
from app.services.recommendation.engine import generate_recommendations, RecommendationEngineError

router = APIRouter(prefix="/api/v1/recommendations", tags=["recommendations"])


@router.get(
    "",
    response_model=list[RecommendationItem],
    summary="Get personalized, ranked product recommendations",
    description=(
        "Runs the full Recommendation Engine pipeline: Feature Extractor -> Rule Engine -> "
        "Search Query Builder -> Product Provider -> Ranking Engine "
        "(see app/services/recommendation/). Each item includes a transparent `score` and "
        "`score_breakdown` (body_shape, skin_tone, occasion, budget, style_preference — each 0-1 "
        "before weighting), plus a human-readable `why`. "
        "Every call is logged (search_logs + recommendation_logs) for future ranking-model training. "
        "Requires the user to have completed photo upload (body_shape and skin_tone must be set)."
    ),
    responses={
        401: {"description": "Missing or invalid access token"},
        400: {
            "description": "Profile incomplete — body shape / skin tone not yet detected",
            "content": {
                "application/json": {
                    "example": {"detail": "Complete photo upload first so we know your body shape and skin tone"}
                }
            },
        },
    },
)
async def get_recommendations(
    category: str = Query(..., description="Product category", examples=["tops"]),
    occasion: str | None = Query(
        default=None, description="e.g. interview, office, wedding, party, gym, date, college, vacation",
        examples=["interview"],
    ),
    budget: float | None = Query(
        default=None, description="Overrides the profile's stored budget for this request only", examples=[2000]
    ),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    try:
        ranked = await generate_recommendations(db, current_user.id, category, occasion, budget)
    except RecommendationEngineError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    return [
        RecommendationItem(
            product_external_id=r.external_id,
            title=r.title,
            image_url=r.image_url,
            price=r.price,
            rating=r.rating,
            product_url=r.product_url,
            score=r.score,
            score_breakdown=r.score_breakdown,
            why=r.why,
        )
        for r in ranked
    ]
