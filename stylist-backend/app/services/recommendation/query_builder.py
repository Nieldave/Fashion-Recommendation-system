"""
Layer 3: Search Query Builder.

Turns RecommendationCriteria into the actual search string a Product
Provider will search with — e.g. "white formal blouse women" instead of
just "tops". Kept as its own layer (not folded into the Rule Engine) so
you can swap query-building strategy per provider later (Myntra's search
may respond better to different phrasing than Amazon's) without touching
what "suits this user" means.
"""
from app.services.recommendation.rule_engine import RecommendationCriteria


def build_query(criteria: RecommendationCriteria) -> str:
    color = criteria.recommended_colors[0] if criteria.recommended_colors else ""
    style = criteria.occasion_style_keywords[0] if criteria.occasion_style_keywords else "casual"
    return f"{color} {style} {criteria.category} women".strip()
