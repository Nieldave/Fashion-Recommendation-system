"""
The Recommendation Engine orchestrator — wires the five layers together:

    Feature Extractor -> Rule Engine -> Search Query Builder -> Product Provider -> Ranking Engine

and persists interaction logs (SearchLog, RecommendationLog) for future
model training as a side effect of every call.

Both the /api/v1/recommendations endpoint and the chat assistant call
this same function — see app/routers/recommendations.py and
app/routers/chat.py. Neither duplicates this logic, and neither talks to
a ProductProvider directly.

Swapping the active provider (e.g. adding Myntra) means changing
_get_provider() below — nothing upstream (Rule Engine, Ranking Engine,
routers) needs to know a provider changed.
"""
import uuid
from dataclasses import dataclass

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.interaction_log import SearchLog, RecommendationLog
from app.services.recommendation.feature_extractor import extract_features, FeaturesUnavailableError
from app.services.recommendation.rule_engine import build_criteria
from app.services.recommendation.query_builder import build_query
from app.services.recommendation.ranking_engine import rank_products, ScoredProduct
from app.services.recommendation.providers.base import ProductProvider
from app.services.recommendation.providers.rapidapi_amazon_provider import RapidApiAmazonProvider

_provider: ProductProvider = RapidApiAmazonProvider()  # swap/extend to a registry when a second provider is added


class RecommendationEngineError(Exception):
    """Raised when recommendations can't be generated — e.g. profile incomplete."""


@dataclass
class RankedRecommendation:
    external_id: str
    title: str
    image_url: str | None
    price: float | None
    rating: float | None
    product_url: str
    score: float
    score_breakdown: dict[str, float]
    why: list[str]


def get_active_provider() -> ProductProvider:
    return _provider


async def generate_recommendations(
    db: AsyncSession, user_id: str, category: str, occasion: str | None = None, budget: float | None = None
) -> list[RankedRecommendation]:
    try:
        features = await extract_features(db, user_id)
    except FeaturesUnavailableError as exc:
        raise RecommendationEngineError(str(exc)) from exc

    criteria = build_criteria(features, category, occasion, budget)
    query = build_query(criteria)

    provider = get_active_provider()
    raw_products = await provider.search(query, criteria.effective_budget)
    ranked: list[ScoredProduct] = rank_products(raw_products, criteria)

    # --- Interaction logging (training-data trail) ---
    search_log = SearchLog(
        id=str(uuid.uuid4()),
        user_id=user_id,
        query_text=query,
        category=category,
        occasion=occasion,
        budget=criteria.effective_budget,
        results_count=len(ranked),
    )
    db.add(search_log)
    await db.flush()  # assigns search_log.id for the FK below

    for position, scored in enumerate(ranked, start=1):
        db.add(RecommendationLog(
            id=str(uuid.uuid4()),
            user_id=user_id,
            search_log_id=search_log.id,
            product_external_id=scored.product.external_id,
            rank_position=position,
            score=scored.score,
            score_breakdown=scored.score_breakdown,
        ))
    await db.commit()

    return [
        RankedRecommendation(
            external_id=s.product.external_id,
            title=s.product.title,
            image_url=s.product.image_url,
            price=s.product.price,
            rating=s.product.rating,
            product_url=s.product.product_url,
            score=s.score,
            score_breakdown=s.score_breakdown,
            why=s.why,
        )
        for s in ranked
    ]
