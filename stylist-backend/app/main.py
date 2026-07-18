from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import settings
from app.core.database import engine, Base
from app.routers import auth, profile, recommendations, favorites, feedback, chat, admin, health

# Import models so they register with Base.metadata before create_all runs
from app.models import (  # noqa: F401
    user, profile as profile_model, interaction, vision_log, chat as chat_model,
    feature_snapshot, interaction_log,
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Dev convenience: auto-create tables from models.
    # TODO: once you have real users, switch to Alembic migrations instead of
    # create_all — this line doesn't handle schema changes safely.
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield


app = FastAPI(title="AI Personal Stylist API", version=settings.APP_VERSION, lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


app.include_router(health.router)
app.include_router(auth.router)
app.include_router(profile.router)
app.include_router(recommendations.router)
app.include_router(favorites.router)
app.include_router(feedback.router)
app.include_router(chat.router)
app.include_router(admin.router)
