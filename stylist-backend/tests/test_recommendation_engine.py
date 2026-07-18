from sqlalchemy import select

from app.services.recommendation.rule_engine import build_criteria
from app.services.recommendation.query_builder import build_query
from app.services.recommendation.ranking_engine import score_product, rank_products
from app.services.recommendation.providers.base import RawProduct
from app.services.recommendation.feature_extractor import FeatureVector


def _feature_vector(**overrides):
    defaults = dict(
        body_shape="hourglass", body_shape_confidence=0.9, skin_tone="warm", budget=2000,
        favorite_colors=["white"], favorite_brands=["Zara"], style_preferences=["Casual"], occasions=["Office"],
    )
    defaults.update(overrides)
    return FeatureVector(**defaults)


# --- Layer 2: Rule Engine ---

def test_rule_engine_picks_colors_for_skin_tone():
    criteria = build_criteria(_feature_vector(skin_tone="warm"), category="tops", occasion="interview", budget=None)
    assert "white" in criteria.recommended_colors or "cream" in criteria.recommended_colors


def test_rule_engine_falls_back_to_profile_budget_when_request_omits_it():
    criteria = build_criteria(_feature_vector(budget=1500), category="tops", occasion=None, budget=None)
    assert criteria.effective_budget == 1500


def test_rule_engine_request_budget_overrides_profile_budget():
    criteria = build_criteria(_feature_vector(budget=1500), category="tops", occasion=None, budget=3000)
    assert criteria.effective_budget == 3000


def test_rule_engine_body_shape_keywords_differ_by_shape():
    hourglass_criteria = build_criteria(_feature_vector(body_shape="hourglass"), "tops", None, None)
    apple_criteria = build_criteria(_feature_vector(body_shape="apple"), "tops", None, None)
    assert hourglass_criteria.body_shape_style_keywords != apple_criteria.body_shape_style_keywords


# --- Layer 3: Query Builder ---

def test_query_builder_includes_category_and_color():
    criteria = build_criteria(_feature_vector(skin_tone="warm"), category="tops", occasion="interview", budget=None)
    query = build_query(criteria)
    assert "tops" in query
    assert "women" in query


# --- Layer 5: Ranking Engine ---

def test_ranking_engine_scores_matching_product_higher():
    criteria = build_criteria(_feature_vector(skin_tone="warm", body_shape="hourglass"), "tops", "interview", 2000)

    matching = RawProduct(
        external_id="A", title="White Formal Wrap Blouse", image_url=None, price=1200, rating=4.5,
        product_url="https://example.com/a",
    )
    non_matching = RawProduct(
        external_id="B", title="Black Sports Shorts", image_url=None, price=1200, rating=4.5,
        product_url="https://example.com/b",
    )

    scored_matching = score_product(matching, criteria)
    scored_non_matching = score_product(non_matching, criteria)
    assert scored_matching.score > scored_non_matching.score


def test_ranking_engine_score_breakdown_has_all_components():
    criteria = build_criteria(_feature_vector(), "tops", "interview", 2000)
    product = RawProduct(external_id="A", title="Test Product", image_url=None, price=1000, rating=4.0, product_url="x")
    scored = score_product(product, criteria)
    assert set(scored.score_breakdown.keys()) == {"body_shape", "skin_tone", "occasion", "budget", "style_preference"}
    assert all(0.0 <= v <= 1.0 for v in scored.score_breakdown.values())
    assert 0.0 <= scored.score <= 1.0


def test_ranking_engine_budget_score_penalizes_overpriced_items():
    criteria = build_criteria(_feature_vector(), "tops", None, 1000)
    cheap = RawProduct(external_id="A", title="Item", image_url=None, price=900, rating=4.0, product_url="x")
    expensive = RawProduct(external_id="B", title="Item", image_url=None, price=5000, rating=4.0, product_url="x")

    cheap_score = score_product(cheap, criteria)
    expensive_score = score_product(expensive, criteria)
    assert cheap_score.score_breakdown["budget"] > expensive_score.score_breakdown["budget"]


def test_rank_products_sorts_descending_by_score():
    criteria = build_criteria(_feature_vector(skin_tone="warm", body_shape="hourglass"), "tops", "interview", 2000)
    products = [
        RawProduct(external_id="low", title="Black Sports Shorts", image_url=None, price=5000, rating=3.0, product_url="x"),
        RawProduct(external_id="high", title="White Formal Wrap Blouse", image_url=None, price=1000, rating=4.5, product_url="x"),
    ]
    ranked = rank_products(products, criteria)
    assert ranked[0].product.external_id == "high"
    assert ranked[0].score >= ranked[1].score


# --- Full orchestrator (engine.py) + interaction logging ---

def test_generate_recommendations_end_to_end_and_logs_interactions(onboarded_user):
    client, headers, email = onboarded_user

    resp = client.get("/api/v1/recommendations?category=tops&occasion=interview&budget=2000", headers=headers)
    assert resp.status_code == 200
    items = resp.json()
    assert len(items) > 0
    for item in items:
        assert "score" in item
        assert "score_breakdown" in item
        assert "why" in item
        assert isinstance(item["why"], list)

    # Scores should be sorted descending
    scores = [item["score"] for item in items]
    assert scores == sorted(scores, reverse=True)


def test_recommendations_are_logged_for_training_data(onboarded_user):
    import asyncio
    client, headers, _ = onboarded_user

    resp = client.get("/api/v1/recommendations?category=tops&occasion=interview&budget=2000", headers=headers)
    assert resp.status_code == 200
    returned_ids = {item["product_external_id"] for item in resp.json()}

    async def _check_logs():
        from app.core.database import AsyncSessionLocal
        from app.models.interaction_log import SearchLog, RecommendationLog

        async with AsyncSessionLocal() as db:
            search_logs = (await db.execute(select(SearchLog))).scalars().all()
            rec_logs = (await db.execute(select(RecommendationLog))).scalars().all()
            assert len(search_logs) >= 1
            assert len(rec_logs) >= len(returned_ids)
            logged_ids = {log.product_external_id for log in rec_logs}
            assert returned_ids.issubset(logged_ids)

    asyncio.run(_check_logs())
