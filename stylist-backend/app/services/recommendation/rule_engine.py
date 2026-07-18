"""
Layer 2: Rule Engine.

Takes a FeatureVector (from the Feature Extractor) plus the request's
category/occasion/budget, and decides WHAT to look for: which colors suit
this skin tone, which style keywords suit this body shape and occasion.
This is deliberately rule-based (config-driven, see ranking_weights.yaml)
rather than learned — same reasoning as the body-shape classifier: these
associations are defined by fashion convention, not something to infer
from a dataset that doesn't exist yet.

Output (RecommendationCriteria) is consumed by BOTH the Query Builder
(turns it into a search string) and the Ranking Engine (scores candidates
against the same keyword lists) — one rule evaluation, two consumers, so
they can never disagree about what "suits this user" means.
"""
from dataclasses import dataclass, field

from app.services.recommendation.feature_extractor import FeatureVector
from app.services.recommendation.config import load_config


@dataclass
class RecommendationCriteria:
    category: str
    occasion: str | None
    effective_budget: float | None
    recommended_colors: list[str] = field(default_factory=list)
    body_shape_style_keywords: list[str] = field(default_factory=list)
    occasion_style_keywords: list[str] = field(default_factory=list)
    user_style_preferences: list[str] = field(default_factory=list)


def build_criteria(features: FeatureVector, category: str, occasion: str | None, budget: float | None) -> RecommendationCriteria:
    config = load_config()
    effective_budget = budget or features.budget

    return RecommendationCriteria(
        category=category,
        occasion=occasion,
        effective_budget=effective_budget,
        recommended_colors=config["skin_tone_colors"].get(features.skin_tone, []),
        body_shape_style_keywords=config["body_shape_style_keywords"].get(features.body_shape, []),
        occasion_style_keywords=config["occasion_style_keywords"].get(occasion, []) if occasion else [],
        user_style_preferences=[s.lower() for s in features.style_preferences],
    )
