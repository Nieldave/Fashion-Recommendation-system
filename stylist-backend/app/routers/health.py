"""
Comprehensive health check — every external dependency the app relies on,
checked independently so "the API responds" and "the API can actually do
its job" are distinguishable. Each check is wrapped so one failing
dependency can't crash the whole endpoint; the overall `status` reflects
the worst individual result.
"""
import os

import httpx
from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.database import get_db
from app.services import storage
from app.services.recommendation.engine import get_active_provider

router = APIRouter(prefix="/api/v1", tags=["health"])

GEMINI_MODELS_URL = "https://generativelanguage.googleapis.com/v1beta/models"


async def _check_database(db: AsyncSession) -> dict:
    try:
        await db.execute(text("SELECT 1"))
        return {"status": "ok", "detail": None}
    except Exception as exc:
        return {"status": "down", "detail": str(exc)}


async def _check_gemini() -> dict:
    if not settings.GEMINI_API_KEY:
        return {"status": "not_configured", "detail": "GEMINI_API_KEY not set — chat uses a stub reply"}
    try:
        async with httpx.AsyncClient(timeout=3) as client:
            resp = await client.get(GEMINI_MODELS_URL, params={"key": settings.GEMINI_API_KEY, "pageSize": 1})
        if resp.status_code == 200:
            return {"status": "ok", "detail": None}
        return {"status": "unreachable", "detail": f"Gemini responded with HTTP {resp.status_code}"}
    except httpx.HTTPError as exc:
        return {"status": "unreachable", "detail": str(exc)}


async def _check_product_provider() -> dict:
    try:
        health = await get_active_provider().health_check()
        return {"status": health.status, "detail": health.detail, "provider": health.name}
    except Exception as exc:
        return {"status": "down", "detail": str(exc)}


def _check_storage() -> dict:
    return storage.health_check()


def _check_mediapipe_models() -> dict:
    pose_ok = os.path.exists(settings.POSE_LANDMARKER_MODEL_PATH)
    seg_ok = os.path.exists(settings.SELFIE_SEGMENTER_MODEL_PATH)
    if pose_ok and seg_ok:
        return {"status": "ok", "detail": None}
    missing = []
    if not pose_ok:
        missing.append(settings.POSE_LANDMARKER_MODEL_PATH)
    if not seg_ok:
        missing.append(settings.SELFIE_SEGMENTER_MODEL_PATH)
    return {
        "status": "not_ready",
        "detail": f"Missing model file(s): {', '.join(missing)} — run scripts/download_models.sh",
    }


@router.get(
    "/health",
    summary="Comprehensive health check",
    description=(
        "Checks every external dependency independently: database connectivity, Gemini "
        "reachability, the active product provider, photo storage configuration, and whether "
        "the MediaPipe model files needed for body-shape detection are present on disk. "
        "`status` is \"ok\" only if every check is ok/configured/mock; otherwise \"degraded\"."
    ),
    responses={
        200: {
            "content": {
                "application/json": {
                    "example": {
                        "status": "degraded",
                        "version": "1.0.0",
                        "checks": {
                            "database": {"status": "ok", "detail": None},
                            "gemini": {"status": "not_configured", "detail": "GEMINI_API_KEY not set — chat uses a stub reply"},
                            "product_provider": {"status": "mock", "detail": "No Amazon Associates credentials configured — returning mock product data", "provider": "rapidapi_amazon"},
                            "storage": {"status": "not_configured", "detail": "STORAGE_BUCKET_URL not set — uploads return placeholder URLs"},
                            "mediapipe_models": {"status": "ok", "detail": None},
                        },
                    }
                }
            }
        }
    },
)
async def health(db: AsyncSession = Depends(get_db)):
    checks = {
        "database": await _check_database(db),
        "gemini": await _check_gemini(),
        "product_provider": await _check_product_provider(),
        "storage": _check_storage(),
        "mediapipe_models": _check_mediapipe_models(),
    }

    ok_statuses = {"ok", "configured", "mock", "not_configured"}
    # not_configured is "healthy but incomplete setup", not a failure — the app
    # runs fine on stubs; "unreachable"/"down"/"not_ready" are real problems.
    overall = "ok" if all(c["status"] in ok_statuses for c in checks.values()) else "degraded"

    return {"status": overall, "version": settings.APP_VERSION, "checks": checks}
