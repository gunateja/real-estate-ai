import os
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker
from sqlalchemy.orm import DeclarativeBase

def _build_url() -> str:
    raw = os.environ.get("DATABASE_URL", "")
    if not raw:
        return "sqlite+aiosqlite:///./reai.db"
    # Railway gives postgres:// or postgresql:// — convert to asyncpg
    if raw.startswith("postgres://"):
        raw = "postgresql+asyncpg://" + raw[len("postgres://"):]
    elif raw.startswith("postgresql://") and "+asyncpg" not in raw:
        raw = "postgresql+asyncpg://" + raw[len("postgresql://"):]
    return raw

_url = _build_url()
_is_sqlite = "sqlite" in _url

engine = create_async_engine(
    _url,
    pool_size=3 if not _is_sqlite else 1,
    max_overflow=3 if not _is_sqlite else 0,
    pool_pre_ping=True,
    echo=False,
    connect_args={"check_same_thread": False} if _is_sqlite else {},
)

AsyncSessionLocal = async_sessionmaker(
    engine, class_=AsyncSession,
    expire_on_commit=False, autocommit=False, autoflush=False,
)

class Base(DeclarativeBase):
    pass

async def get_db():
    async with AsyncSessionLocal() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()
