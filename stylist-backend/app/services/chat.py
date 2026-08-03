"""
The LLM layer of the chat assistant — and ONLY that. This module calls
Gemini for two things: a conversational reply, and a structured "intent"
(does the user want product recommendations, and for what category/
occasion). It does NOT call the product provider and does NOT return
product data — that boundary is deliberate and enforced by the return
type here (LlmChatResult has no product fields). The chat router is the
one that, upon seeing wants_recommendations=True, calls
app.services.recommendation_engine.generate_recommendations() separately.

Why this separation matters: an LLM asked to "recommend products" will
happily hallucinate plausible-sounding items that don't exist or aren't
purchasable. Splitting "understand what the user wants" (Gemini) from
"decide what to actually show" (the deterministic recommendation engine)
is what makes recommendations reproducible and evaluable, per the project
brief — Gemini explains recommendations the engine already made; it never
invents its own.

Conversation history now lives in Postgres (app/models/chat.py), passed in
by the router — this module is stateless per call.
"""
import json
from dataclasses import dataclass, field

import httpx

from app.core.config import settings
from app.models.profile import Profile

GEMINI_URL = "https://generativelanguage.googleapis.com/v1beta/models/gemini-2.0-flash:generateContent"


@dataclass
class ChatIntent:
    wants_recommendations: bool = False
    category: str | None = None
    occasion: str | None = None


@dataclass
class LlmChatResult:
    reply: str
    intent: ChatIntent = field(default_factory=ChatIntent)


def _build_system_prompt(profile: Profile) -> str:
    return (
        "You are a friendly, concise personal fashion stylist. You are FASHION-ONLY: "
        "politely decline anything unrelated to clothing, style, or fashion.\n\n"
        f"User context — body shape: {profile.body_shape or 'unknown'}, "
        f"skin tone: {profile.skin_tone or 'unknown'}, "
        f"budget: around Rs.{profile.budget or 'unspecified'}, "
        f"favorite colors: {profile.favorite_colors or 'unspecified'}, "
        f"favorite brands: {profile.favorite_brands or 'unspecified'}, "
        f"style preferences: {profile.style_preferences or 'unspecified'}.\n\n"
        "Your job is ONLY to: explain styling choices, answer color-matching and fit "
        "questions, ask clarifying follow-up questions, and interpret what the user wants. "
        "You must NEVER invent specific products, prices, or shopping links yourself — "
        "product search is handled by a separate system. "
        "Reply with a JSON object with exactly two keys:\n"
        '  "reply": your conversational response (2-4 sentences)\n'
        '  "intent": {"wants_recommendations": bool, "category": string or null, '
        '"occasion": string or null}\n'
        'Set wants_recommendations=true only once you know enough (at minimum a category, '
        "e.g. tops/dresses/shoes) to actually search for something — ask a clarifying "
        "question and set it to false if you don't have enough yet."
    )


def _heuristic_intent(message: str) -> ChatIntent:
    """Used only when GEMINI_API_KEY isn't set, so the endpoint stays testable without one."""
    lowered = message.lower()
    categories = ["tops", "dress", "jeans", "shoes", "jacket", "shirt"]
    found_category = next((c for c in categories if c in lowered), None)
    occasions = ["interview", "wedding", "party", "office", "gym", "date", "college", "vacation"]
    found_occasion = next((o for o in occasions if o in lowered), None)
    return ChatIntent(
        wants_recommendations=found_category is not None,
        category=found_category,
        occasion=found_occasion,
    )


async def get_llm_response(history: list[dict], profile: Profile, latest_message: str) -> LlmChatResult:
    """
    `history` is a list of {"role": "user"|"model", "content": str}, oldest first,
    NOT including latest_message (the router appends that to history separately
    after persisting it).
    """
    if not settings.GEMINI_API_KEY:
        intent = _heuristic_intent(latest_message)
        reply = (
            f"(Stub reply — set GEMINI_API_KEY for real responses.) "
            f"Got it — you're interested in {intent.category or 'something'}"
            f"{' for ' + intent.occasion if intent.occasion else ''}. "
            "What's your budget for this?"
        )
        return LlmChatResult(reply=reply, intent=intent)

    contents = [{"role": "user", "parts": [{"text": _build_system_prompt(profile)}]}]
    for turn in history:
        role = "user" if turn["role"] == "user" else "model"
        contents.append({"role": role, "parts": [{"text": turn["content"]}]})
    contents.append({"role": "user", "parts": [{"text": latest_message}]})

    async with httpx.AsyncClient(timeout=30) as client:
        try:
            resp = await client.post(
                f"{GEMINI_URL}?key={settings.GEMINI_API_KEY}",
                json={
                    "contents": contents,
                    "generationConfig": {
                        "response_mime_type": "application/json"
                    },
                },
            )
            resp.raise_for_status()

            data = resp.json()
            raw_text = data["candidates"][0]["content"]["parts"][0]["text"]

        except httpx.HTTPError:
            intent = _heuristic_intent(latest_message)

            return LlmChatResult(
                reply="I'm having trouble reaching Gemini right now. Here's my best suggestion based on your request. Could you tell me your budget and preferred style?",
                intent=intent,
            )

    try:
        parsed = json.loads(raw_text)
        intent_data = parsed.get("intent", {}) or {}
        return LlmChatResult(
            reply=parsed["reply"],
            intent=ChatIntent(
                wants_recommendations=bool(intent_data.get("wants_recommendations", False)),
                category=intent_data.get("category"),
                occasion=intent_data.get("occasion"),
            ),
        )
    except (json.JSONDecodeError, KeyError):
        # Gemini didn't follow the JSON contract — fail soft with the raw
        # text as the reply and no recommendation intent, rather than 500ing.
        return LlmChatResult(reply=raw_text, intent=ChatIntent())
