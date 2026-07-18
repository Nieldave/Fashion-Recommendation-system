import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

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
    summary="Log in with Google (NOT YET IMPLEMENTED)",
    description=(
        "Frontend flow: use Google Identity Services to get an id_token from the user's "
        "Google Sign-In, then POST it here.\n\n"
        "**Currently returns 501.** TODO (server-side): verify payload.id_token against "
        "Google's public keys (google-auth's `id_token.verify_oauth2_token`) to extract "
        "`sub`/`email` before trusting it — never trust an unverified token from the client."
    ),
    responses={501: {"description": "Not implemented yet"}},
)
async def google_login(payload: GoogleLoginRequest, db: AsyncSession = Depends(get_db)):
    raise HTTPException(status_code=501, detail="Google OAuth verification not yet implemented")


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
