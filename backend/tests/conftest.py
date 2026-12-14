import os
from collections.abc import AsyncGenerator
from pathlib import Path

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.pool import NullPool

# Set safe test defaults before importing app modules
os.environ.setdefault("APP_ENV", "test")
os.environ.setdefault("JWT_SECRET_KEY", "test-secret-key-at-least-32-characters-long-12345")

from app.database import Base, get_db  # noqa: E402
from app.main import create_app  # noqa: E402
from app.security.rate_limit import rate_limiter  # noqa: E402


@pytest.fixture
async def test_app(tmp_path: Path):
    db_file = tmp_path / "test_fraudlens.db"
    test_url = f"sqlite+aiosqlite:///{db_file.as_posix()}"
    engine = create_async_engine(test_url, poolclass=NullPool)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    session_factory = async_sessionmaker(bind=engine, class_=AsyncSession, expire_on_commit=False)

    async def override_get_db() -> AsyncGenerator[AsyncSession, None]:
        async with session_factory() as session:
            yield session

    rate_limiter.reset()
    app = create_app()
    app.dependency_overrides[get_db] = override_get_db

    yield app, session_factory

    app.dependency_overrides.clear()
    await engine.dispose()


@pytest.fixture
async def client(test_app):
    app, _ = test_app
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://testserver") as ac:
        yield ac
