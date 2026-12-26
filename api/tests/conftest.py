from __future__ import annotations

from collections.abc import AsyncGenerator

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.core.database import get_db
from app.main import create_app
from app.models import Base
from app.services.seed import run_initial_seed


@pytest_asyncio.fixture(scope="session")
async def test_engine():
    engine = create_async_engine("sqlite+aiosqlite:///:memory:", echo=False)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield engine
    await engine.dispose()


@pytest_asyncio.fixture(scope="session")
async def seeded_session_maker(test_engine):
    maker = async_sessionmaker(bind=test_engine, class_=AsyncSession, expire_on_commit=False)
    async with maker() as session:
        await run_initial_seed(session)
    return maker


@pytest_asyncio.fixture
async def db_session(seeded_session_maker) -> AsyncGenerator[AsyncSession, None]:
    async with seeded_session_maker() as session:
        yield session


@pytest_asyncio.fixture
async def client(seeded_session_maker) -> AsyncGenerator[AsyncClient, None]:
    app = create_app()

    async def _override_get_db() -> AsyncGenerator[AsyncSession, None]:
        async with seeded_session_maker() as session:
            yield session

    app.dependency_overrides[get_db] = _override_get_db
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac
    app.dependency_overrides.clear()


@pytest.fixture
def core_tickers() -> list[str]:
    return ["AAPL", "MSFT", "NVDA", "AMZN", "GOOGL", "META", "TSLA"]
