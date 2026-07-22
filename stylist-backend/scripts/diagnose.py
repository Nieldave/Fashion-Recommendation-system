"""
Standalone LIVE diagnostic script — NOT part of the pytest suite (which
runs against mocked/SQLite state and always passes regardless of your real
setup). This hits your actual running server, actual Postgres, actual
RapidAPI key, actual Gemini key — so it tells you what's really connected
right now.

Prerequisite: uvicorn must already be running in another terminal
(`uvicorn app.main:app --reload`).

Usage:
    python scripts/diagnose.py
    python scripts/diagnose.py --image path\\to\\a\\real\\photo.jpg

Without --image, everything is tested EXCEPT the full photo-upload ->
real-recommendations flow (that needs a real front-facing photo). RapidAPI
connectivity is still checked on its own via the health endpoint either way.

Requires: httpx (already in requirements.txt — pip install -r requirements.txt)
"""
import argparse
import sys

import httpx
import uuid

PASS, FAIL, SKIP = "[PASS]", "[FAIL]", "[SKIP]"
results = []


def record(name: str, ok: bool | None, detail: str = ""):
    results.append((name, ok))
    symbol = PASS if ok is True else FAIL if ok is False else SKIP
    line = f"  {symbol} {name}"
    if detail:
        line += f" -- {detail}"
    print(line)


def section(title: str):
    print(f"\n=== {title} ===")


def classify_component_status(status: str) -> bool | None:
    """Maps a /api/v1/health component status to pass/fail/informational."""
    if status in ("ok", "mock", "configured"):
        return True
    if status == "not_configured":
        return None  # not wired up yet, but not broken either
    return False  # unreachable, down, not_ready, or anything unexpected


def print_summary_and_exit():
    print("\n=== Summary ===")
    passed = sum(1 for _, ok in results if ok is True)
    failed = sum(1 for _, ok in results if ok is False)
    skipped = sum(1 for _, ok in results if ok is None)
    print(f"{passed} passed, {failed} failed, {skipped} skipped/informational")
    if failed:
        print("\nLook at the [FAIL] lines above first -- that's where to focus.")
    sys.exit(1 if failed else 0)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-url", default="http://localhost:8000")
    parser.add_argument("--image", help="Path to a real front-facing photo, to test photo upload + live recommendations")
    args = parser.parse_args()

    api = f"{args.base_url}/api/v1"
    client = httpx.Client(timeout=15)

    # 1. Is the server even up?
    section("Server reachability")
    try:
        resp = client.get(f"{api}/health")
        record("Backend is listening", resp.status_code == 200, f"HTTP {resp.status_code}")
    except httpx.ConnectError:
        record("Backend is listening", False, "Connection refused -- is `uvicorn app.main:app --reload` running?")
        print_summary_and_exit()
        return

    # 2. Health endpoint breakdown -- database, Gemini, RapidAPI, storage, MediaPipe models
    section("Component health (/api/v1/health)")
    health = resp.json()
    checks = health.get("checks", {})
    for name in ["database", "gemini", "product_provider", "storage", "mediapipe_models"]:
        c = checks.get(name, {})
        status = c.get("status", "unknown")
        detail = c.get("detail") or status
        record(name, classify_component_status(status), detail)
    print(f"  Overall status reported: {health.get('status')} (app version {health.get('version')})")

    # 3. Live auth + database write path -- a real INSERT+COMMIT, not just SELECT 1
    section("Authentication + database write path")
    email = f"diagnose-{uuid.uuid4().hex[:8]}@example.com"
    password = "diagnostic-test-pw-123"

    resp = client.post(f"{api}/auth/register", json={"email": email, "password": password})
    record("Register (DB write)", resp.status_code == 201, f"HTTP {resp.status_code}: {resp.text[:200]}")
    if resp.status_code != 201:
        print_summary_and_exit()
        return
    tokens = resp.json()
    headers = {"Authorization": f"Bearer {tokens['access_token']}"}

    resp = client.post(f"{api}/auth/login", json={"email": email, "password": password})
    record("Login", resp.status_code == 200, f"HTTP {resp.status_code}")

    resp = client.get(f"{api}/auth/me", headers=headers)
    record("Authenticated request (/auth/me)", resp.status_code == 200 and resp.json().get("email") == email,
           f"HTTP {resp.status_code}")

    resp = client.post(f"{api}/auth/refresh", json={"refresh_token": tokens["refresh_token"]})
    record("Token refresh", resp.status_code == 200, f"HTTP {resp.status_code}")

    # 4. Profile read/write (further DB check)
    section("Profile (database read/write)")
    resp = client.get(f"{api}/profile", headers=headers)
    record("Get profile (auto-created)", resp.status_code == 200, f"HTTP {resp.status_code}")

    resp = client.put(
        f"{api}/profile", headers=headers,
        json={"budget": 2000, "occasions": ["Office"], "style_preferences": ["Casual"]},
    )
    record("Update profile", resp.status_code == 200, f"HTTP {resp.status_code}")

    # 5. Photo upload + real recommendations -- only with a real image, since
    # the vision pipeline genuinely needs a person's photo to test for real.
    section("Vision pipeline + Amazon/RapidAPI (full flow)")
    if args.image:
        try:
            with open(args.image, "rb") as f:
                resp = client.post(f"{api}/profile/photo", headers=headers,
                                    files={"file": (args.image, f, "image/jpeg")})
            record("Photo upload (MediaPipe pipeline)", resp.status_code == 200,
                   f"HTTP {resp.status_code}: {resp.text[:200]}")
        except FileNotFoundError:
            record("Photo upload", False, f"File not found: {args.image}")
            resp = None

        if resp is not None and resp.status_code == 200:
            profile = resp.json()
            print(f"      body_shape={profile.get('body_shape')} (confidence {profile.get('body_shape_confidence')})")
            print(f"      skin_tone={profile.get('skin_tone')} (confidence {profile.get('skin_tone_confidence')})")

            resp = client.get(f"{api}/recommendations", headers=headers,
                               params={"category": "tops", "occasion": "interview", "budget": 2000})
            items = resp.json() if resp.status_code == 200 else []
            ok = resp.status_code == 200 and len(items) > 0
            detail = f"HTTP {resp.status_code}, {len(items)} items" if resp.status_code == 200 else resp.text[:200]
            record("Live recommendations", ok, detail)
            if ok:
                is_mock = items[0]["product_external_id"].startswith("MOCK")
                record("  using REAL RapidAPI data (not mock fallback)", not is_mock,
                       "still mock -- check RAPIDAPI_KEY, and that you clicked Subscribe on the RapidAPI page" if is_mock else "")
    else:
        record("Photo upload + live recommendations", None, "skipped -- pass --image path\\to\\photo.jpg to test this")
        print("      (RapidAPI connectivity on its own is still covered by the health check above)")

    # 6. Chat + Gemini -- doesn't need photo upload, just a profile row (already created above)
    section("Chat assistant (Gemini)")
    resp = client.post(f"{api}/chat/message", headers=headers,
                        json={"session_id": None, "message": "Hi, can you help me find an outfit?"})
    record("Chat message round-trip", resp.status_code == 200, f"HTTP {resp.status_code}: {resp.text[:200]}")
    if resp.status_code == 200:
        reply = resp.json().get("reply", "")
        is_stub = "stub reply" in reply.lower() or "gemini_api_key" in reply.lower()
        record("  using REAL Gemini (not stub reply)", not is_stub,
               "still using the stub -- check GEMINI_API_KEY and fully restart uvicorn" if is_stub else "")

    print_summary_and_exit()


if __name__ == "__main__":
    main()