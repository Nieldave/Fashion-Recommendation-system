"""
Amazon implementation of ProductProvider backed by the "Real-Time Amazon
Data" API (RapidAPI / OpenWeb Ninja) — an alternative to PA-API that
doesn't require Amazon Associates approval, just a RapidAPI subscription
(it has a free tier: 100 requests/month, hard-limited).

Docs: https://rapidapi.com/letscrape-6bRBa3QguO5/api/real-time-amazon-data
      https://www.openwebninja.com/api/real-time-amazon-data/docs

Response shape (search endpoint), per their published sample — each
product in data.products looks like:
    {
      "asin": "...", "product_title": "...", "product_price": "$154.50",
      "product_star_rating": "4.2", "product_num_ratings": 175,
      "product_url": "...", "product_photo": "...", "is_prime": true, ...
    }
Prices come back as strings with a currency symbol ("$154.50"), not
numbers — _parse_price() below strips that.
"""
import re

import httpx

from app.core.config import settings
from app.services.recommendation.providers.base import ProductProvider, RawProduct, ProviderHealth

SEARCH_URL = "https://real-time-amazon-data.p.rapidapi.com/search"


def _parse_price(raw: str | None) -> float | None:
    if not raw:
        return None
    match = re.search(r"[\d,]+\.?\d*", raw)
    if not match:
        return None
    return float(match.group(0).replace(",", ""))


class RapidApiAmazonProvider(ProductProvider):
    async def search(self, query: str, budget: float | None, limit: int = 10) -> list[RawProduct]:
        if not settings.RAPIDAPI_KEY:
            # No key configured — degrade to mock data (same pattern as the
            # Gemini stub) rather than silently returning nothing, so the
            # rest of the app (and the test suite) stays fully usable
            # without requiring a paid subscription just to run.
            return self._mock_search(query, budget, limit)

        headers = {
            "x-rapidapi-key": settings.RAPIDAPI_KEY,
            "x-rapidapi-host": settings.RAPIDAPI_AMAZON_HOST,
        }
        params = {"query": query, "country": settings.AMAZON_REGION, "page": "1"}

        async with httpx.AsyncClient(timeout=10) as client:
            resp = await client.get(SEARCH_URL, headers=headers, params=params)
            resp.raise_for_status()
            payload = resp.json()

        # The API wraps results as {"data": {"products": [...]}} — fall back
        # to a bare "products" key defensively in case that ever changes.
        products = (payload.get("data") or {}).get("products") or payload.get("products") or []

        results = []
        for item in products[:limit]:
            price = _parse_price(item.get("product_price"))
            results.append(RawProduct(
                external_id=item.get("asin", ""),
                title=item.get("product_title", ""),
                image_url=item.get("product_photo"),
                price=price,
                rating=float(item["product_star_rating"]) if item.get("product_star_rating") else None,
                product_url=item.get("product_url", ""),
            ))

        if budget:
            results = [r for r in results if r.price is None or r.price <= budget] or results[:3]
        return results

    def _mock_search(self, query: str, budget: float | None, limit: int) -> list[RawProduct]:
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
        if not settings.RAPIDAPI_KEY:
            return ProviderHealth(
                name="rapidapi_amazon", status="mock",
                detail="RAPIDAPI_KEY not set — search() returns mock product data",
            )
        try:
            async with httpx.AsyncClient(timeout=5) as client:
                resp = await client.get(
                    SEARCH_URL,
                    headers={"x-rapidapi-key": settings.RAPIDAPI_KEY, "x-rapidapi-host": settings.RAPIDAPI_AMAZON_HOST},
                    params={"query": "test", "country": "US", "page": "1"},
                )
            if resp.status_code == 200:
                return ProviderHealth(name="rapidapi_amazon", status="ok")
            if resp.status_code == 429:
                return ProviderHealth(name="rapidapi_amazon", status="ok", detail="Rate limited but reachable")
            return ProviderHealth(name="rapidapi_amazon", status="unreachable", detail=f"HTTP {resp.status_code}")
        except httpx.HTTPError as exc:
            return ProviderHealth(name="rapidapi_amazon", status="unreachable", detail=str(exc))
