import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from google.auth.transport import requests as google_requests
from google.oauth2 import id_token as google_id_token
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.database import get_db
from app.core.security import (
    hash_password, verify_password,
    create_access_token, create_refresh_token, decode_token,
    get_current_user,
)
from app.models.user import User
from app.schemas.auth import (
    RegisterRequest, LoginRequest, GoogleLoginRequest, RefreshRequest,
    TokenResponse, UserOut,
)

router = APIRouter(prefix="/api/v1/auth", tags=["auth"])


@router.post(
    "/register",
    response_model=TokenResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Register a new account",
    description="Creates a user with email + password (bcrypt-hashed, never stored in plain text) "
    "and returns an access/refresh token pair, so the user is logged in immediately after registering.",
    responses={
        400: {
            "description": "Email already registered",
            "content": {"application/json": {"example": {"detail": "Email already registered"}}},
        },
        422: {"description": "Validation error — e.g. invalid email format"},
    },
)
async def register(payload: RegisterRequest, db: AsyncSession = Depends(get_db)):
    existing = await db.execute(select(User).where(User.email == payload.email))
    if existing.scalar_one_or_none():
        raise HTTPException(status_code=400, detail="Email already registered")

    user = User(
        id=str(uuid.uuid4()),
        email=payload.email,
        hashed_password=hash_password(payload.password),
    )
    db.add(user)
    await db.commit()
    await db.refresh(user)

    return TokenResponse(
        access_token=create_access_token(user.id),
        refresh_token=create_refresh_token(user.id),
    )


@router.post(
    "/login",
    response_model=TokenResponse,
    summary="Log in with email + password",
    responses={
        401: {
            "description": "Incorrect email or password",
            "content": {"application/json": {"example": {"detail": "Incorrect email or password"}}},
        },
    },
)
async def login(payload: LoginRequest, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(User).where(User.email == payload.email))
    user = result.scalar_one_or_none()

    if not user or not user.hashed_password or not verify_password(payload.password, user.hashed_password):
        raise HTTPException(status_code=401, detail="Incorrect email or password")

    return TokenResponse(
        access_token=create_access_token(user.id),
        refresh_token=create_refresh_token(user.id),
    )


@router.post(
    "/google",
    response_model=TokenResponse,
    summary="Log in or register with Google",
    description=(
        "Frontend flow: use Google Identity Services to get an id_token from the user's "
        "Google Sign-In button, then POST it here. The backend verifies the token against "
        "Google's public keys (never trusts it as-is) and either logs in the matching user "
        "or creates a new one, keyed by Google's stable `sub` claim, not email alone."
    ),
    responses={
        401: {
            "description": "id_token failed verification (expired, wrong audience, tampered, etc.)",
            "content": {"application/json": {"example": {"detail": "Invalid Google token"}}},
        },
    },
)
async def google_login(payload: GoogleLoginRequest, db: AsyncSession = Depends(get_db)):
    if not settings.GOOGLE_CLIENT_ID:
        raise HTTPException(status_code=501, detail="Google OAuth is not configured on this server")

    try:
        claims = google_id_token.verify_oauth2_token(
            payload.id_token, google_requests.Request(), settings.GOOGLE_CLIENT_ID
        )
    except ValueError as exc:
        # Covers: expired token, wrong audience, invalid signature, malformed token — all
        # the ways a client-supplied token can fail to actually prove who the user is.
        raise HTTPException(status_code=401, detail="Invalid Google token") from exc

    google_sub = claims["sub"]
    email = claims.get("email")

    result = await db.execute(select(User).where(User.google_sub == google_sub))
    user = result.scalar_one_or_none()

    if user is None and email:
        # Someone who registered with email/password before ever using
        # Google Sign-In — link the accounts instead of creating a duplicate.
        result = await db.execute(select(User).where(User.email == email))
        user = result.scalar_one_or_none()
        if user is not None:
            user.google_sub = google_sub

    if user is None:
        user = User(id=str(uuid.uuid4()), email=email, google_sub=google_sub)
        db.add(user)

    await db.commit()
    await db.refresh(user)

    return TokenResponse(
        access_token=create_access_token(user.id),
        refresh_token=create_refresh_token(user.id),
    )


@router.post(
    "/refresh",
    response_model=TokenResponse,
    summary="Exchange a refresh token for a new access/refresh token pair",
    description="Call this when a request returns 401 with an expired access token. "
    "If this also fails, the refresh token itself has expired — log the user out.",
    responses={
        401: {
            "description": "Refresh token invalid, expired, or user no longer exists",
            "content": {"application/json": {"example": {"detail": "Invalid or expired token"}}},
        },
    },
)
async def refresh(payload: RefreshRequest, db: AsyncSession = Depends(get_db)):
    user_id = decode_token(payload.refresh_token, expected_type="refresh")
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=401, detail="User not found")

    return TokenResponse(
        access_token=create_access_token(user.id),
        refresh_token=create_refresh_token(user.id),
    )


@router.get(
    "/me",
    response_model=UserOut,
    summary="Get the currently authenticated user",
    responses={401: {"description": "Missing or invalid access token"}},
)
async def me(current_user: User = Depends(get_current_user)):
    return current_user
