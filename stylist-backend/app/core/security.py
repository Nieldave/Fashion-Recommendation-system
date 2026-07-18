"""
Password hashing, JWT issuing/verification, and reusable auth dependencies.

Pattern to notice: routes never check tokens themselves. They just declare
`current_user: User = Depends(get_current_user)` and FastAPI runs the check
before the route body executes. This is the same pattern as the
require_mobile_client() example you pasted — dependencies are how FastAPI
does route-level guards.
"""
from datetime import datetime, timedelta, timezone
from typing import Optional

import bcrypt
from fastapi import Depends, Header, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from jose import JWTError, jwt
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.core.config import settings
from app.core.database import get_db
from app.models.user import User

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/login")

# Direct bcrypt, not passlib: passlib 1.7.4's bcrypt backend detection reads
# bcrypt.__about__.__version__, which was removed in bcrypt>=4.1 — passlib
# hasn't had a release since 2020 to catch up. bcrypt's own hashpw/checkpw
# API is simple enough not to need a wrapper library.
_BCRYPT_MAX_BYTES = 72  # bcrypt silently ignores anything past this — enforce it explicitly instead


def hash_password(password: str) -> str:
    password_bytes = password.encode("utf-8")[:_BCRYPT_MAX_BYTES]
    return bcrypt.hashpw(password_bytes, bcrypt.gensalt()).decode("utf-8")


def verify_password(plain: str, hashed: str) -> bool:
    plain_bytes = plain.encode("utf-8")[:_BCRYPT_MAX_BYTES]
    return bcrypt.checkpw(plain_bytes, hashed.encode("utf-8"))


def _create_token(data: dict, expires_delta: timedelta, token_type: str) -> str:
    to_encode = data.copy()
    expire = datetime.now(timezone.utc) + expires_delta
    to_encode.update({"exp": expire, "type": token_type})
    return jwt.encode(to_encode, settings.JWT_SECRET_KEY, algorithm=settings.JWT_ALGORITHM)


def create_access_token(user_id: str) -> str:
    return _create_token(
        {"sub": user_id},
        timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES),
        "access",
    )


def create_refresh_token(user_id: str) -> str:
    return _create_token(
        {"sub": user_id},
        timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS),
        "refresh",
    )


def decode_token(token: str, expected_type: str) -> str:
    """Returns the user_id (sub claim) if valid, else raises 401."""
    try:
        payload = jwt.decode(token, settings.JWT_SECRET_KEY, algorithms=[settings.JWT_ALGORITHM])
    except JWTError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or expired token")

    if payload.get("type") != expected_type:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Wrong token type")

    user_id = payload.get("sub")
    if user_id is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token payload")
    return user_id


async def get_current_user(
    token: str = Depends(oauth2_scheme),
    db: AsyncSession = Depends(get_db),
) -> User:
    """
    Inject this into any route that requires a logged-in user:
        @router.get("/me")
        def me(current_user: User = Depends(get_current_user)): ...
    The frontend sends: Authorization: Bearer <access_token>
    """
    user_id = decode_token(token, expected_type="access")
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if user is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User not found")
    return user


async def get_current_admin(current_user: User = Depends(get_current_user)) -> User:
    """Use on admin-only routes: Depends(get_current_admin)."""
    if not current_user.is_admin:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Admin access required")
    return current_user


def require_mobile_client(x_client_platform: str = Header(default="Web")) -> str:
    """
    Same pattern as your snippet — restricts a route to the mobile app only,
    e.g. the camera-upload endpoint if you ever want native-camera-only capture.
    Frontend must send header: X-Client-Platform: iOS | Android
    """
    allowed_platforms = ["iOS", "Android"]
    if x_client_platform not in allowed_platforms:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Forbidden: this action is restricted to the mobile app.",
        )
    return x_client_platform
