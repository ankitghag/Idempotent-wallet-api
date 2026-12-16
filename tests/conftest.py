import os
from uuid import uuid4

import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy import delete
from sqlalchemy.ext.asyncio import async_sessionmaker

# Load the same URL the app reads from .env. TEST_DATABASE_URL can optionally
# override it for a separately configured test database.
from app.core.config import Settings  # noqa: E402

os.environ["DATABASE_URL"] = os.environ.get("TEST_DATABASE_URL") or Settings().database_url

from app.db.session import engine, get_session  # noqa: E402
from app.main import create_app  # noqa: E402
from app.modules.transfers.models import Transfer  # noqa: E402
from app.modules.wallets.models import Wallet  # noqa: E402


@pytest_asyncio.fixture
async def test_marker():
    return f"pytest-{uuid4()}"


@pytest_asyncio.fixture(autouse=True)
async def clean_test_records(test_marker):
    """Clean this test's rows only; never create, drop, or truncate tables."""
    yield
    async with async_sessionmaker(engine, expire_on_commit=False)() as session:
        await session.execute(
            delete(Transfer).where(Transfer.idempotency_key.like(f"{test_marker}-%"))
        )
        await session.execute(delete(Wallet).where(Wallet.owner_id.like(f"{test_marker}-%")))
        await session.commit()
    # Async pytest tests may get a new event loop per test; don't retain pooled
    # asyncpg connections bound to the previous loop.
    await engine.dispose()


@pytest_asyncio.fixture
async def api_client():
    app = create_app()
    test_sessions = async_sessionmaker(engine, expire_on_commit=False)

    async def override_get_session():
        async with test_sessions() as session:
            yield session

    app.dependency_overrides[get_session] = override_get_session
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        yield client
    app.dependency_overrides.clear()
