"""
Layer 5: Ranking Engine.

Scores each candidate RawProduct against the user's FeatureVector and the
Rule Engine's RecommendationCriteria, producing a transparent, weighted
score with every component broken out — not a single opaque number.

Honest limitation, stated plainly: the mock/generic product data from
AmazonProvider has no structured attributes (no real "fit", "color", or
"style" tags) — so body_shape/skin_tone/occasion/style_preference scores
here are computed by keyword-matching the criteria's keyword lists
against the product TITLE, as a stand-in for real attribute matching. A
provider backed by a real catalog with structured metadata (color field,
fit field, occasion tags) would make these components exact lookups
instead of keyword heuristics — swapping that in only changes
_keyword_match_score's inputs, not this module's structure or the weights
config.

Weights are config-driven (ranking_weights.yaml), never hardcoded here.
"""
from dataclasses import dataclass

from app.services.recommendation.providers.base import RawProduct
from app.services.recommendation.rule_engine import RecommendationCriteria
from app.services.recommendation.config import load_config


@dataclass
class ScoredProduct:
    product: RawProduct
    score: float                      # 0-1, weighted combination of the components below
    score_breakdown: dict[str, float]  # component name -> 0-1, before weighting
    why: list[str]                    # human-readable explanation, derived from the same components


def _keyword_match_score(title: str, keywords: list[str]) -> float:
    if not keywords:
        return 0.5  # neutral — no keywords to check against, so no signal either way
    title_lower = title.lower()
    matches = sum(1 for kw in keywords if kw.lower() in title_lower)
    return min(1.0, matches / len(keywords) + (0.5 if matches else 0.0))
    # +0.5 on any match: a single strong keyword hit (e.g. "wrap" for hourglass)
    # is more meaningful than the raw match-fraction alone would suggest,
    # since real listings rarely include every keyword in a short title.


def _budget_score(price: float | None, budget: float | None) -> float:
    if price is None or budget is None or budget <= 0:
        return 0.5  # neutral — nothing to compare against
    if price <= budget:
        return 1.0
    overage_fraction = (price - budget) / budget
    return max(0.0, 1.0 - overage_fraction)


def score_product(product: RawProduct, criteria: RecommendationCriteria) -> ScoredProduct:
    weights = load_config()["weights"]

    body_shape_score = _keyword_match_score(product.title, criteria.body_shape_style_keywords)
    skin_tone_score = _keyword_match_score(product.title, criteria.recommended_colors)
    occasion_score = _keyword_match_score(product.title, criteria.occasion_style_keywords) if criteria.occasion else 0.5
    budget_score = _budget_score(product.price, criteria.effective_budget)
    style_preference_score = _keyword_match_score(product.title, criteria.user_style_preferences)

    breakdown = {
        "body_shape": round(body_shape_score, 4),
        "skin_tone": round(skin_tone_score, 4),
        "occasion": round(occasion_score, 4),
        "budget": round(budget_score, 4),
        "style_preference": round(style_preference_score, 4),
    }

    total = (
        weights["body_shape"] * body_shape_score
        + weights["skin_tone"] * skin_tone_score
        + weights["occasion"] * occasion_score
        + weights["budget"] * budget_score
        + weights["style_preference"] * style_preference_score
    )

    why = []
    if body_shape_score >= 0.75:
        why.append(f"Matches {criteria.body_shape_style_keywords and 'your body shape style'}".strip())
    if skin_tone_score >= 0.75:
        why.append("Flattering color for your skin tone")
    if criteria.occasion and occasion_score >= 0.75:
        why.append(f"Suitable for {criteria.occasion.title()}")
    if criteria.effective_budget and budget_score >= 0.9:
        why.append(f"Fits your ₹{criteria.effective_budget:.0f} budget")
    if not why:
        why.append("Matches your search criteria")

    return ScoredProduct(product=product, score=round(total, 4), score_breakdown=breakdown, why=why)


def rank_products(products: list[RawProduct], criteria: RecommendationCriteria) -> list[ScoredProduct]:
    scored = [score_product(p, criteria) for p in products]
    return sorted(scored, key=lambda s: s.score, reverse=True)
