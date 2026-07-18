"""
Async SQLAlchemy engine + session factory.

Why async + pooling matters at scale: every request borrows a connection
from a small pool instead of opening a new TCP connection to Postgres.
pool_size/max_overflow are tuned conservatively because Neon's free tier
caps total concurrent connections — raise these only when you upgrade
your Neon plan.
"""
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession
from sqlalchemy.orm import declarative_base

from app.core.config import settings

# Postgres connection-pool tuning only applies to Postgres — SQLite (used by
# the pytest suite, so CI doesn't need a real Postgres instance) doesn't
# support pool_size/max_overflow at all and errors if you pass them.
_is_sqlite = settings.DATABASE_URL.startswith("sqlite")
_engine_kwargs = {} if _is_sqlite else dict(
    pool_size=5,
    max_overflow=5,
    pool_pre_ping=True,   # drops dead connections instead of erroring
    pool_recycle=300,     # Neon free tier drops idle connections; recycle before it does
)

engine = create_async_engine(settings.DATABASE_URL, **_engine_kwargs)

AsyncSessionLocal = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
)

Base = declarative_base()


async def get_db():
    """FastAPI dependency — yields one session per request, always closed after."""
    async with AsyncSessionLocal() as session:
        yield session
