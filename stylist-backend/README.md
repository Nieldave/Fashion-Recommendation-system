# AI Personal Stylist — Backend

FastAPI + PostgreSQL backend, versioned under `/api/v1`. Ships stubbed
Gemini/Amazon-provider services so every endpoint is fully testable
today; each stub has a `TODO` pointing at exactly what real
implementation to drop in. Body-shape detection is a real, working
rule-based computer-vision pipeline (MediaPipe) — not a stub.

## Local setup

```bash
python -m venv venv && source venv/bin/activate   # Windows: venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env      # fill in DATABASE_URL and JWT_SECRET_KEY at minimum
bash scripts/download_models.sh   # one-time: fetches MediaPipe model files (see models/README.md)
uvicorn app.main:app --reload
```

Visit `http://localhost:8000/docs` — FastAPI's interactive Swagger UI.
This alone is useful: it lets you test every endpoint by hand before the
frontend is even connected. Every endpoint has a full description,
request/response examples, and documented error responses.

Check `http://localhost:8000/api/v1/health` any time — it reports the
real status of every external dependency (database, Gemini, product
provider, storage, MediaPipe models) individually, so you can tell "the
server is up" apart from "the server can actually do its job."

## Running tests

```bash
pip install -r requirements-dev.txt
pytest
```

57 tests across auth, profile management, the vision pipeline (pure
logic — no MediaPipe model files required), the full recommendation
engine (all 5 layers + interaction logging), chat, favorites, feedback,
and admin. Runs against a throwaway SQLite file, not Postgres — no
database server needed to run the suite. Photo-upload tests mock the
vision pipeline's prediction step (via the `onboarded_user` fixture in
`tests/conftest.py`) rather than requiring the real MediaPipe model
files; the vision pipeline's own logic (classifier, mask smoothing) is
tested directly with no mocking in `tests/test_vision.py`.

## Architecture: the Recommendation Engine

`app/services/recommendation/` — five layers, each independently
replaceable:

```
Feature Extractor -> Rule Engine -> Search Query Builder -> Product Provider -> Ranking Engine
```

- **Feature Extractor** (`feature_extractor.py`) reads `UserFeatureSnapshot`
  — a normalized, denormalized-on-write cache table — instead of querying
  Profile/Feedback/Favorites directly. `snapshot_builder.py` is the only
  thing that writes it, called from `app/routers/profile.py` whenever
  profile data changes.
- **Rule Engine** (`rule_engine.py`) decides what colors/styles suit this
  user's body shape, skin tone, and occasion — config-driven
  (`ranking_weights.yaml`), not hardcoded.
- **Search Query Builder** (`query_builder.py`) turns that into an actual
  search string.
- **Product Provider** (`providers/base.py` + `providers/rapidapi_amazon_provider.py`)
  is an abstract interface — adding Myntra/Ajio/Flipkart later means
  writing one new provider file, nothing upstream changes.
- **Ranking Engine** (`ranking_engine.py`) scores every candidate with a
  transparent, weighted breakdown (`body_shape`, `skin_tone`, `occasion`,
  `budget`, `style_preference` — each 0-1, before weighting) — the API
  response includes the full breakdown, not just a final score.

`engine.py` orchestrates all five and logs every call to `search_logs` /
`recommendation_logs` (with rank position + score breakdown per shown
product) for future ranking-model training. Both the
`/api/v1/recommendations` endpoint and the chat assistant call this same
orchestrator — neither talks to a provider directly, and Gemini
(`app/services/chat.py`) never generates product data itself, only a
conversational reply plus a structured intent (category/occasion) that
triggers a separate, real call to this engine.

## Free deployment stack

| Piece | Service | Free tier notes |
|---|---|---|
| Database | [Neon](https://neon.tech) | Serverless Postgres, generous free tier, sleeps when idle (cold start ~1s) |
| Backend hosting | [Render](https://render.com) or [Railway](https://railway.app) | Free web service; Render free tier sleeps after 15 min idle (first request after that is slow) |
| Photo storage | [Cloudflare R2](https://developers.cloudflare.com/r2/) | 10GB free, no egress fees |
| Redis (optional, add later) | [Upstash](https://upstash.com) | Free tier, pay-per-request |
| Frontend | Lovable / Vercel | — |

Deploy steps (Render):
1. Push this folder to a GitHub repo.
2. New Web Service on Render → connect the repo.
3. Build command: `pip install -r requirements.txt && bash scripts/download_models.sh`
4. Start command: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
5. Add all `.env` variables in Render's Environment tab (never commit `.env`).
6. Set `CORS_ORIGINS` to your actual Lovable app URL once you have it.

## What's real vs. stubbed right now

| Feature | Status |
|---|---|
| Register / login / JWT / refresh | Real, working |
| Profile CRUD, measurements | Real, working |
| Photo upload → body shape detection | **Real** — MediaPipe segmentation + pose + rule-based classifier, config-driven thresholds, confidence score, raw measurements logged to `body_measurement_logs` |
| Skin tone detection | Stub — returns a random plausible value (next piece to build; face detection → LAB color space → rule classifier, same pattern as body shape) |
| Recommendation engine (5-layer pipeline, ranking, logging) | **Real**, working — see architecture section above |
| Amazon product data | Real API integration via RapidAPI's "Real-Time Amazon Data" (`providers/rapidapi_amazon_provider.py`) — falls back to mock product cards automatically if `RAPIDAPI_KEY` isn't set (e.g. free-tier quota exhausted) |
| Chat assistant (Postgres-persisted history, intent → engine handoff) | **Real**, working — canned reply until `GEMINI_API_KEY` is set, then calls Gemini for real; recommendations always come from the engine, never from Gemini |
| Favorites / feedback | Real, working |
| Admin stats | Real, working |
| Google OAuth | Not implemented — route returns 501, see TODO in `app/routers/auth.py` |

## Scaling notes (why it's written this way)

- All DB calls are `async` and go through a small connection pool
  (`app/core/database.py`) — this is what lets one server process handle
  many concurrent requests without blocking. Pool tuning only applies to
  Postgres; SQLite (used by the test suite) doesn't support it.
- Auth is stateless JWT, not server-side sessions — so you can run N
  backend instances behind a load balancer with zero session-affinity
  logic, whenever you need to scale horizontally.
- Chat history is persisted in Postgres (`chat_sessions` / `chat_messages`)
  — not in-memory — so it survives restarts and works across multiple
  backend instances without extra work. Redis remains a valid future
  optimization for high-volume session caching, not a requirement.
- MediaPipe inference (body-shape detection) is CPU-bound and runs via
  `asyncio.to_thread`, so one user's photo upload doesn't block the event
  loop for everyone else.
- Rate limiting isn't implemented yet — add it (e.g. `slowapi` or a Redis
  token bucket) before opening this up publicly, so one user can't exhaust
  your free-tier Gemini/DB quota for everyone else.

## Known dependency gotcha (already fixed here, worth knowing)

`passlib[bcrypt]==1.7.4` breaks under `bcrypt>=4.1` (passlib's version
probe reads an attribute bcrypt removed) — passlib hasn't shipped a fix
since 2020. This codebase calls `bcrypt` directly (`app/core/security.py`)
instead of through passlib. If you ever see
`AttributeError: module 'bcrypt' has no attribute '__about__'` in a
different project, this is why.
