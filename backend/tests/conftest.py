"""
Shared pytest fixtures for the backend test suite.

Run with:
    cd backend
    pip install httpx pytest pytest-asyncio
    pytest tests/ -v

Requires asyncio_mode=auto (see pytest.ini) for session-scoped async autouse.
"""
import pytest
import pytest_asyncio
from httpx import AsyncClient, ASGITransport

from main import app
from database import init_db


@pytest_asyncio.fixture(scope="session", autouse=True)
async def setup_db():
    """Create all tables before tests run."""
    await init_db()


@pytest_asyncio.fixture
async def client():
    """Async HTTP client wired directly to the FastAPI app (no network required)."""
    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test",
    ) as ac:
        yield ac


@pytest_asyncio.fixture
async def auth_headers(client: AsyncClient):
    """Register a unique test user and return Bearer auth headers."""
    import uuid
    email = f"test_{uuid.uuid4().hex[:8]}@example.com"
    password = "TestPass123"
    await client.post("/api/auth/register", json={"email": email, "password": password})
    resp = await client.post("/api/auth/login", json={"email": email, "password": password})
    token = resp.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}
