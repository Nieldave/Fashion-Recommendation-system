"""
Amazon implementation of ProductProvider.

IMPORTANT — read before wiring the real integration:
Amazon's official Product Advertising API (PA-API 5.0) is free to *call*,
but credentials require joining Amazon Associates, which requires 3
qualifying sales within your first 180 days to keep API access active —
it's not a no-strings-attached free API. Scraping Amazon search results
directly violates their Terms of Service, so that's not a safe substitute.

This provider returns mock data shaped exactly like what PA-API returns,
so the rest of the recommendation pipeline (ranking, logging, the API
response shape) is fully buildable and testable today. Swap search()'s
body for a real PA-API SearchItems call once Associates access is
approved — nothing else in the pipeline needs to change, since callers
only depend on the ProductProvider interface.
"""
from app.core.config import settings
from app.services.recommendation.providers.base import ProductProvider, RawProduct, ProviderHealth


class AmazonProvider(ProductProvider):
    async def search(self, query: str, budget: float | None, limit: int = 10) -> list[RawProduct]:
        mock = [
            RawProduct(
                external_id=f"MOCK{i}",
                title=f"{query.title()} — Option {i}",
                image_url="https://placehold.co/300x400",
                price=999.0 + i * 200,
                rating=4.2,
                product_url=f"https://www.amazon.in/s?k={query.replace(' ', '+')}",
            )
            for i in range(1, limit + 1)
        ]
        if budget:
            mock = [m for m in mock if m.price <= budget] or mock[:3]
        return mock

    async def health_check(self) -> ProviderHealth:
        if settings.AMAZON_ACCESS_KEY and settings.AMAZON_SECRET_KEY:
            # Credentials are configured but this provider still only calls
            # the mock path above — flag that honestly rather than claiming "ok".
            return ProviderHealth(
                name="amazon",
                status="mock",
                detail="PA-API credentials are set but search() still returns mock data — real call not yet wired in",
            )
        return ProviderHealth(
            name="amazon",
            status="mock",
            detail="No Amazon Associates credentials configured — returning mock product data",
        )
