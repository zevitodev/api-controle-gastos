import os

# Settings for the test run (set before the app is imported).
os.environ.setdefault("MONGO_URL", "mongodb://localhost:27017")
os.environ["MONGO_DB"] = "expense_tracker_test"
os.environ["JWT_SECRET"] = "test-secret-that-is-long-enough-for-hs256-0123456789"

import httpx  # noqa: E402
import pytest  # noqa: E402
from pymongo import AsyncMongoClient  # noqa: E402

from app.config import get_settings  # noqa: E402
from app.main import app  # noqa: E402


@pytest.fixture
async def client():
    """Test client against a real MongoDB, with an empty database for every test."""
    get_settings.cache_clear()
    settings = get_settings()
    cleaner = AsyncMongoClient(settings.mongo_url)
    await cleaner.drop_database(settings.mongo_db)
    await cleaner.close()
    async with app.router.lifespan_context(app):
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as c:
            yield c


async def create_user(
    client: httpx.AsyncClient, email: str = "ana@example.com", password: str = "secret-password"
) -> dict:
    """Registers a user, logs in and returns the Authorization header."""
    r = await client.post("/auth/register", json={"name": "Ana", "email": email, "password": password})
    assert r.status_code == 201, r.text
    r = await client.post("/auth/login", data={"username": email, "password": password})
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


@pytest.fixture
async def auth(client) -> dict:
    return await create_user(client)
