"""
Shared pytest fixtures.

Uses a file-based SQLite DB (not Postgres) so the test suite runs
anywhere without a real database server — see app/core/database.py's
_is_sqlite guard, which exists specifically so this works. Each test
session gets ONE fresh database file; individual tests avoid collisions
by registering unique (uuid-suffixed) emails rather than resetting state
between tests.

IMPORTANT: environment variables must be set BEFORE `app.main` is
imported anywhere (settings are read once at import time), which is why
this happens at module level here rather than inside a fixture.
"""
import os
import uuid

os.environ.setdefault("DATABASE_URL", "sqlite+aiosqlite:////tmp/stylist_test.db")
os.environ.setdefault("JWT_SECRET_KEY", "test-secret-key-not-for-production")

import pytest
from starlette.testclient import TestClient


@pytest.fixture(scope="session", autouse=True)
def _fresh_test_db():
    db_path = "/tmp/stylist_test.db"
    if os.path.exists(db_path):
        os.remove(db_path)
    yield
    if os.path.exists(db_path):
        os.remove(db_path)


@pytest.fixture(scope="session")
def client(_fresh_test_db):
    from app.main import app
    # TestClient's `with` block triggers FastAPI's startup/shutdown lifespan
    # events (table creation) — a plain TestClient() without `with` does not.
    with TestClient(app) as c:
        yield c


@pytest.fixture
def unique_email():
    return f"test-{uuid.uuid4().hex[:12]}@example.com"


@pytest.fixture
def registered_user(client, unique_email):
    """Registers a fresh user and returns (client, auth_headers, email)."""
    resp = client.post("/api/v1/auth/register", json={"email": unique_email, "password": "testpassword123"})
    assert resp.status_code == 201, resp.text
    tokens = resp.json()
    headers = {"Authorization": f"Bearer {tokens['access_token']}"}
    return client, headers, unique_email


@pytest.fixture
def onboarded_user(registered_user, monkeypatch):
    """
    A registered user who has also "completed" photo upload — vision
    pipeline is monkeypatched here since real MediaPipe model files aren't
    available in most CI environments without the download step; the
    vision pipeline's own logic is covered separately in test_vision.py
    with no mocking at all.
    """
    client, headers, email = registered_user

    from app.services import vision
    from app.services.vision.measurements import BodyMeasurements
    from app.services.vision.classifier import ClassificationResult
    from app.services.vision.skin_tone import SkinToneResult

    fake_measurements = BodyMeasurements(
        shoulder_width_px=100.0, waist_width_px=75.0, hip_width_px=100.0,
        shoulder_to_hip=1.0, waist_to_hip=0.75, waist_to_shoulder=0.75,
    )
    fake_result = ClassificationResult(body_shape="hourglass", confidence=0.95, all_scores={"hourglass": 0.95})
    fake_skin_tone_result = SkinToneResult(skin_tone="warm", confidence=0.9, lab=(60.0, -2.0, 8.0))

    async def fake_predict_body_shape(image_bytes):
        return fake_measurements, fake_result

    async def fake_predict_skin_tone(image_bytes):
        return fake_skin_tone_result

    monkeypatch.setattr(vision, "predict_body_shape", fake_predict_body_shape)
    monkeypatch.setattr(vision, "predict_skin_tone", fake_predict_skin_tone)

    tiny_jpeg = bytes.fromhex(
        "ffd8ffe000104a46494600010100000100010000ffdb004300030202020202"
        "03020202030303030406040404040408060605060909080a0a090809090a0c"
        "0f0c0a0b0e0b09090d110d0e0f101011100a0c12131210130f101010ffc900"
        "0b080001000101011100ffcc000600101005ffda0008010100003f00d2cf20ffd9"
    )
    resp = client.post(
        "/api/v1/profile/photo", headers=headers, files={"file": ("test.jpg", tiny_jpeg, "image/jpeg")}
    )
    assert resp.status_code == 200, resp.text

    resp = client.put(
        "/api/v1/profile", headers=headers,
        json={"budget": 2000, "occasions": ["Office"], "style_preferences": ["Casual"]},
    )
    assert resp.status_code == 200, resp.text

    return client, headers, email
