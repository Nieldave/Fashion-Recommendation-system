"""
Layer 4 (interface): Product Provider.

Any product source (Amazon, Myntra, Ajio, Flipkart, ...) implements this
interface. The Ranking Engine and everything upstream only ever depend on
this interface, never on a specific provider's API — adding Myntra later
means writing myntra_provider.py and registering it (see
app/services/recommendation/engine.py), nothing else in the pipeline
changes.
"""
from abc import ABC, abstractmethod
from dataclasses import dataclass


@dataclass
class RawProduct:
    """What a provider returns — deliberately minimal and provider-agnostic."""
    external_id: str
    title: str
    image_url: str | None
    price: float | None
    rating: float | None
    product_url: str


@dataclass
class ProviderHealth:
    name: str
    status: str  # "ok" | "mock" | "unreachable" | "not_configured"
    detail: str | None = None


class ProductProvider(ABC):
    @abstractmethod
    async def search(self, query: str, budget: float | None, limit: int = 10) -> list[RawProduct]:
        ...

    @abstractmethod
    async def health_check(self) -> ProviderHealth:
        ...
