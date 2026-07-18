import uuid

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.user import User
from app.models.profile import Profile
from app.models.chat import ChatSession, ChatMessage
from app.schemas.misc import ChatMessageRequest, ChatMessageResponse, RecommendationItem
from app.services.chat import get_llm_response
from app.services.recommendation.engine import generate_recommendations, RecommendationEngineError

router = APIRouter(prefix="/api/v1/chat", tags=["chat"])


@router.post(
    "/message",
    response_model=ChatMessageResponse,
    summary="Send a message to the fashion chat assistant",
    description=(
        "Fashion-only conversational assistant. Gemini handles conversation and explains "
        "styling choices, but NEVER generates product data itself — when the assistant "
        "detects the user wants recommendations (e.g. \"I have an interview tomorrow\"), "
        "the separate Recommendation Engine is called to actually produce products, and "
        "they're attached in the `recommendations` field alongside Gemini's conversational reply.\n\n"
        "Full history is persisted in Postgres (chat_sessions / chat_messages) — pass the "
        "returned `session_id` back on the next message in the same conversation; omit it "
        "(or send null) to start a new one."
    ),
    responses={
        401: {"description": "Missing or invalid access token"},
        400: {
            "description": "Onboarding incomplete",
            "content": {"application/json": {"example": {"detail": "Complete onboarding first"}}},
        },
        404: {
            "description": "session_id doesn't belong to this user or doesn't exist",
            "content": {"application/json": {"example": {"detail": "Chat session not found"}}},
        },
    },
)
async def chat_message(
    payload: ChatMessageRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(Profile).where(Profile.user_id == current_user.id))
    profile = result.scalar_one_or_none()
    if profile is None:
        raise HTTPException(status_code=400, detail="Complete onboarding first")

    # Get or create the session
    if payload.session_id:
        result = await db.execute(
            select(ChatSession).where(ChatSession.id == payload.session_id, ChatSession.user_id == current_user.id)
        )
        session = result.scalar_one_or_none()
        if session is None:
            raise HTTPException(status_code=404, detail="Chat session not found")
    else:
        session = ChatSession(id=str(uuid.uuid4()), user_id=current_user.id)
        db.add(session)
        await db.flush()  # assigns session.id without a full commit yet

    # Load prior history (empty list for a brand new session)
    result = await db.execute(
        select(ChatMessage).where(ChatMessage.session_id == session.id).order_by(ChatMessage.created_at)
    )
    history = [{"role": m.role, "content": m.content} for m in result.scalars().all()]

    # Persist the user's message immediately — even if the LLM call below
    # fails, the user's side of the conversation isn't lost.
    db.add(ChatMessage(id=str(uuid.uuid4()), session_id=session.id, role="user", content=payload.message))
    await db.commit()

    llm_result = await get_llm_response(history, profile, payload.message)

    recommendations = None
    if llm_result.intent.wants_recommendations and llm_result.intent.category:
        try:
            ranked = await generate_recommendations(
                db, current_user.id, llm_result.intent.category, llm_result.intent.occasion
            )
            recommendations = [
                RecommendationItem(
                    product_external_id=r.external_id,
                    title=r.title,
                    image_url=r.image_url,
                    price=r.price,
                    rating=r.rating,
                    product_url=r.product_url,
                    score=r.score,
                    score_breakdown=r.score_breakdown,
                    why=r.why,
                )
                for r in ranked
            ]
        except RecommendationEngineError:
            # Profile incomplete for recommendations — Gemini's conversational
            # reply still stands on its own, so degrade gracefully rather
            # than failing the whole chat turn.
            recommendations = None

    db.add(ChatMessage(id=str(uuid.uuid4()), session_id=session.id, role="model", content=llm_result.reply))
    await db.commit()

    return ChatMessageResponse(session_id=session.id, reply=llm_result.reply, recommendations=recommendations)
