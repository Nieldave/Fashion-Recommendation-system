from pydantic import BaseModel, Field


class RecommendationItem(BaseModel):
    product_external_id: str
    title: str
    image_url: str | None
    price: float | None
    rating: float | None
    product_url: str
    score: float = Field(description="0-1 weighted ranking score — see score_breakdown for components")
    score_breakdown: dict[str, float] = Field(
        description="Component scores (0-1 each, before weighting): body_shape, skin_tone, occasion, budget, style_preference"
    )
    why: list[str] = Field(description="Human-readable explainability reasons, derived from score_breakdown")

    model_config = {
        "json_schema_extra": {
            "example": {
                "product_external_id": "MOCK1",
                "title": "White Formal Blouse Women — Option 1",
                "image_url": "https://placehold.co/300x400",
                "price": 1199.0,
                "rating": 4.2,
                "product_url": "https://www.amazon.in/s?k=white+formal+blouse+women",
                "score": 0.87,
                "score_breakdown": {
                    "body_shape": 1.0,
                    "skin_tone": 1.0,
                    "occasion": 1.0,
                    "budget": 1.0,
                    "style_preference": 0.5,
                },
                "why": [
                    "Matches your body shape style",
                    "Flattering color for your skin tone",
                    "Suitable for Interview",
                    "Fits your ₹2000 budget",
                ],
            }
        }
    }


class FeedbackCreate(BaseModel):
    product_external_id: str = Field(examples=["MOCK1"])
    rating: int | None = Field(default=None, ge=1, le=5, description="1-5 stars", examples=[5])
    fit_tag: str | None = Field(default=None, description="too_tight | perfect_fit | too_loose", examples=["perfect_fit"])
    would_buy_again: bool | None = Field(default=None, examples=[True])
    comment: str | None = Field(default=None, examples=["Loved it"])

    model_config = {
        "json_schema_extra": {
            "example": {
                "product_external_id": "MOCK1",
                "rating": 5,
                "fit_tag": "perfect_fit",
                "would_buy_again": True,
                "comment": "Loved it",
            }
        }
    }


class FavoriteCreate(BaseModel):
    product_external_id: str = Field(examples=["MOCK1"])
    product_title: str = Field(examples=["White Formal Blouse"])
    product_url: str = Field(examples=["https://amazon.in/dp/example"])
    product_image_url: str | None = Field(default=None, examples=["https://placehold.co/300x400"])
    product_price: float | None = Field(default=None, examples=[1199.0])


class FavoriteOut(FavoriteCreate):
    id: str

    model_config = {"from_attributes": True}


class ChatMessageRequest(BaseModel):
    session_id: str | None = Field(
        default=None, description="Omit or send null to start a new conversation", examples=[None]
    )
    message: str = Field(examples=["I have an interview tomorrow"])

    model_config = {
        "json_schema_extra": {"example": {"session_id": None, "message": "I have an interview tomorrow"}}
    }


class ChatMessageResponse(BaseModel):
    session_id: str
    reply: str
    recommendations: list[RecommendationItem] | None = Field(
        default=None,
        description="Only present when the assistant detected a recommendation-worthy request — "
        "always produced by the Recommendation Engine, never invented by the LLM.",
    )

    model_config = {
        "json_schema_extra": {
            "example": {
                "session_id": "3fae7b1e-8c2d-4e9a-9b1a-1234567890ab",
                "reply": "What company, and is it business casual or formal?",
                "recommendations": None,
            }
        }
    }
