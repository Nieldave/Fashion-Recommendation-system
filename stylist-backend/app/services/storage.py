"""
Where uploaded profile photos actually live.

Don't store images in Postgres or on the API server's local disk — on
Render/Railway free tiers the filesystem is ephemeral and wiped on every
redeploy. Use a free object-storage tier instead:
  - Cloudflare R2 (10GB free, no egress fee) <- recommended
  - Supabase Storage (1GB free, easiest SDK)

This stub just fakes a URL so everything upstream works today. Swap the
body of save_profile_photo() for a real upload call when you wire one in.
"""
import uuid

from app.core.config import settings


async def save_profile_photo(user_id: str, contents: bytes, content_type: str) -> str:
    # TODO: upload `contents` to R2/Supabase and return the public/CDN URL
    ext = "jpg" if content_type == "image/jpeg" else content_type.split("/")[-1]
    fake_key = f"profile-photos/{user_id}/{uuid.uuid4()}.{ext}"
    return f"https://placeholder-bucket.example.com/{fake_key}"


def health_check() -> dict:
    """Used by /api/v1/health — no network call, just config presence, since
    an actual R2/Supabase call isn't wired in yet (see save_profile_photo TODO)."""
    if settings.STORAGE_BUCKET_URL:
        return {"status": "configured", "detail": None}
    return {"status": "not_configured", "detail": "STORAGE_BUCKET_URL not set — uploads return placeholder URLs"}
