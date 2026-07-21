import uuid

from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.user import User
from app.models.profile import Profile
from app.models.vision_log import BodyMeasurementLog, BodyShapeFeedback
from app.schemas.profile import (
    ProfileOut, ProfileUpdate, MeasurementsUpdate,
    BodyShapeFeedbackCreate, BodyShapeFeedbackOut,
)
from app.services import vision, storage
from app.services.recommendation.snapshot_builder import refresh_snapshot

router = APIRouter(prefix="/api/v1/profile", tags=["profile"])

ERROR_RESPONSES_AUTHED = {
    401: {"description": "Missing or invalid access token"},
}


async def _get_or_create_profile(db: AsyncSession, user_id: str) -> Profile:
    result = await db.execute(select(Profile).where(Profile.user_id == user_id))
    profile = result.scalar_one_or_none()
    if profile is None:
        profile = Profile(id=str(uuid.uuid4()), user_id=user_id)
        db.add(profile)
        await db.commit()
        await db.refresh(profile)
    return profile


@router.get(
    "",
    response_model=ProfileOut,
    summary="Get the current user's profile",
    description="Returns the full profile, including body_shape/skin_tone which are null until "
    "the user completes POST /api/v1/profile/photo.",
    responses={**ERROR_RESPONSES_AUTHED},
)
async def get_profile(current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    return await _get_or_create_profile(db, current_user.id)


@router.put(
    "",
    response_model=ProfileOut,
    summary="Update profile fields (partial update)",
    description="Send only the fields you're changing — omitted fields are left as-is. "
    "This is Steps 2-4 of onboarding (basic details, fashion preferences, occasions).",
    responses={**ERROR_RESPONSES_AUTHED, 422: {"description": "Validation error — see response body for which field"}},
)
async def update_profile(
    payload: ProfileUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    profile = await _get_or_create_profile(db, current_user.id)
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(profile, field, value)
    await refresh_snapshot(db, current_user.id, profile)
    await db.commit()
    await db.refresh(profile)
    return profile


@router.put(
    "/measurements",
    response_model=ProfileOut,
    summary="Update optional body measurements (Step 5 of onboarding)",
    description="All fields optional. Improves sizing recommendations but isn't required to use the app.",
    responses={**ERROR_RESPONSES_AUTHED},
)
async def update_measurements(
    payload: MeasurementsUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    profile = await _get_or_create_profile(db, current_user.id)
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(profile, field, value)
    await db.commit()
    await db.refresh(profile)
    return profile


@router.post(
    "/photo",
    response_model=ProfileOut,
    summary="Upload a profile photo — triggers body shape + skin tone detection",
    description=(
        "Multipart form-data, field name `file`. JPEG/PNG/WEBP, max 8MB.\n\n"
        "Runs the real vision pipeline (MediaPipe pose + segmentation -> rule-based "
        "classifier) — no random or placeholder values. Skin tone detection is still "
        "a stub pending the next build pass.\n\n"
        "On success, every raw measurement (shoulder/waist/hip width, ratios, confidence) "
        "is also persisted to body_measurement_logs for future ML training, and "
        "`latest_measurement_log_id` in the response can be passed to "
        "POST /api/v1/profile/body-shape-feedback if the user disagrees with the prediction."
    ),
    responses={
        **ERROR_RESPONSES_AUTHED,
        400: {
            "description": "Bad request — wrong content type or file too large",
            "content": {"application/json": {"example": {"detail": "Upload a JPEG, PNG, or WEBP image"}}},
        },
        422: {
            "description": "Photo couldn't be processed (no person detected, background too messy, etc.) — "
            "show this as a retake-photo prompt, not a generic error",
            "content": {
                "application/json": {
                    "example": {"detail": "No person detected — ask the user for a clearer, front-facing, full-body photo"}
                }
            },
        },
    },
)
async def upload_photo(
    file: UploadFile = File(..., description="Front-facing, full-body photo. JPEG, PNG, or WEBP, max 8MB."),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    if file.content_type not in ("image/jpeg", "image/png", "image/webp"):
        raise HTTPException(status_code=400, detail="Upload a JPEG, PNG, or WEBP image")

    contents = await file.read()
    max_bytes = 8 * 1024 * 1024
    if len(contents) > max_bytes:
        raise HTTPException(status_code=400, detail="Image too large (max 8MB)")

    photo_url = await storage.save_profile_photo(current_user.id, contents, file.content_type)

    try:
        measurements, result = await vision.predict_body_shape(contents)
        skin_tone_result = await vision.predict_skin_tone(contents)
    except vision.VisionPipelineError as exc:
        # Either check failing means this isn't a usable photo of a person —
        # ask for a retake rather than saving a half-complete profile.
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    # Append-only log — this is the training-data trail, never overwritten.
    log = BodyMeasurementLog(
        id=str(uuid.uuid4()),
        user_id=current_user.id,
        shoulder_width_px=measurements.shoulder_width_px,
        waist_width_px=measurements.waist_width_px,
        hip_width_px=measurements.hip_width_px,
        shoulder_to_hip=measurements.shoulder_to_hip,
        waist_to_hip=measurements.waist_to_hip,
        waist_to_shoulder=measurements.waist_to_shoulder,
        predicted_body_shape=result.body_shape,
        confidence=result.confidence,
    )
    db.add(log)

    profile = await _get_or_create_profile(db, current_user.id)
    profile.photo_url = photo_url
    profile.body_shape = result.body_shape
    profile.body_shape_confidence = result.confidence
    profile.latest_measurement_log_id = log.id
    profile.skin_tone = skin_tone_result.skin_tone
    profile.skin_tone_confidence = skin_tone_result.confidence

    await refresh_snapshot(db, current_user.id, profile)
    await db.commit()
    await db.refresh(profile)
    return profile


@router.post(
    "/body-shape-feedback",
    response_model=BodyShapeFeedbackOut,
    status_code=201,
    summary="Submit a correction to the predicted body shape",
    description=(
        "Call this when the user says the predicted body shape is wrong and picks the "
        "correct one themselves. This is the labeled training data the rule-based "
        "classifier doesn't have — once body_shape_feedback has a few hundred rows, "
        "it becomes the input to ml/training/train_classifier.py.\n\n"
        "Also updates the user's current profile.body_shape to the corrected value."
    ),
    responses={
        **ERROR_RESPONSES_AUTHED,
        400: {
            "description": "No prediction exists yet to correct",
            "content": {"application/json": {"example": {"detail": "Upload a profile photo first"}}},
        },
    },
)
async def submit_body_shape_feedback(
    payload: BodyShapeFeedbackCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    profile = await _get_or_create_profile(db, current_user.id)
    if not profile.body_shape:
        raise HTTPException(status_code=400, detail="Upload a profile photo first")

    feedback = BodyShapeFeedback(
        id=str(uuid.uuid4()),
        user_id=current_user.id,
        measurement_log_id=payload.measurement_log_id or profile.latest_measurement_log_id,
        predicted_shape=profile.body_shape,
        predicted_confidence=profile.body_shape_confidence or 0.0,
        user_selected_shape=payload.user_selected_shape,
    )
    db.add(feedback)

    # Reflect the correction immediately — the user shouldn't see the wrong
    # shape again just because the classifier hasn't been retrained yet.
    profile.body_shape = payload.user_selected_shape

    await refresh_snapshot(db, current_user.id, profile)
    await db.commit()
    await db.refresh(feedback)
    return feedback
