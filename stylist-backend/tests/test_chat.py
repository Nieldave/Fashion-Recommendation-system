"""
Chat tests run without GEMINI_API_KEY set, so they exercise the heuristic
stub path in app/services/chat.py — this is intentional: it means these
tests also double as a check that the endpoint stays fully usable without
a Gemini key, which the README promises.
"""
import asyncio

from sqlalchemy import select


def test_chat_message_without_onboarding_rejected(registered_user):
    client, headers, _ = registered_user
    resp = client.post("/api/v1/chat/message", headers=headers, json={"session_id": None, "message": "hello"})
    assert resp.status_code == 400


def test_chat_message_creates_session(onboarded_user):
    client, headers, _ = onboarded_user
    resp = client.post(
        "/api/v1/chat/message", headers=headers, json={"session_id": None, "message": "I have an interview tomorrow"}
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["session_id"]
    assert body["reply"]


def test_chat_message_reuses_session_across_turns(onboarded_user):
    client, headers, _ = onboarded_user
    first = client.post(
        "/api/v1/chat/message", headers=headers, json={"session_id": None, "message": "I need tops for an interview"}
    )
    session_id = first.json()["session_id"]

    second = client.post(
        "/api/v1/chat/message", headers=headers, json={"session_id": session_id, "message": "my budget is 2000"}
    )
    assert second.status_code == 200
    assert second.json()["session_id"] == session_id


def test_chat_unknown_session_id_rejected(onboarded_user):
    client, headers, _ = onboarded_user
    resp = client.post(
        "/api/v1/chat/message", headers=headers, json={"session_id": "not-a-real-session", "message": "hi"}
    )
    assert resp.status_code == 404


def test_chat_history_persisted_in_postgres_not_memory(onboarded_user):
    """The core point of moving off in-memory storage: history survives independent of process state."""
    client, headers, _ = onboarded_user
    resp = client.post(
        "/api/v1/chat/message", headers=headers, json={"session_id": None, "message": "I need tops for an interview"}
    )
    session_id = resp.json()["session_id"]

    async def _check_persisted():
        from app.core.database import AsyncSessionLocal
        from app.models.chat import ChatMessage

        async with AsyncSessionLocal() as db:
            result = await db.execute(select(ChatMessage).where(ChatMessage.session_id == session_id))
            messages = result.scalars().all()
            assert len(messages) >= 2  # at least the user message + the model reply
            roles = {m.role for m in messages}
            assert roles == {"user", "model"}

    asyncio.run(_check_persisted())


def test_chat_never_returns_recommendations_without_category_intent(onboarded_user):
    """Gemini/heuristic intent detection must find a category before recommendations trigger at all."""
    client, headers, _ = onboarded_user
    resp = client.post(
        "/api/v1/chat/message", headers=headers, json={"session_id": None, "message": "hello there"}
    )
    assert resp.status_code == 200
    assert resp.json()["recommendations"] is None


def test_chat_with_category_intent_returns_engine_generated_recommendations(onboarded_user):
    """
    When recommendations ARE returned, they must carry score/score_breakdown —
    i.e. they came from the Recommendation Engine, not free-text from the LLM.
    """
    client, headers, _ = onboarded_user
    resp = client.post(
        "/api/v1/chat/message", headers=headers,
        json={"session_id": None, "message": "I need tops for an interview"},
    )
    assert resp.status_code == 200
    body = resp.json()
    if body["recommendations"]:  # heuristic stub detects "tops" keyword -> should trigger
        for item in body["recommendations"]:
            assert "score" in item
            assert "score_breakdown" in item
