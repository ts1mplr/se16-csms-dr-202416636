import os
import tempfile
from pathlib import Path

_db_file = Path(tempfile.gettempdir()) / "csms_test.db"
_db_file.unlink(missing_ok=True)
os.environ["DATABASE_URL"] = f"sqlite+aiosqlite:///{_db_file.as_posix()}"
os.environ["SECRET_KEY"] = "test-secret-key-test-secret-key-0123456789"
os.environ["ADMIN_USERNAME"] = "admin"
os.environ["ADMIN_PASSWORD"] = "admin12345"
os.environ["SEED_DEMO_DATA"] = "false"
os.environ["SIMULATION_SPEED"] = "3600"

import fakeredis.aioredis  # noqa: E402
import pytest_asyncio  # noqa: E402
from httpx import ASGITransport, AsyncClient  # noqa: E402

from app.core.redis import get_redis  # noqa: E402
from app.db.session import engine, init_db  # noqa: E402
from app.main import app  # noqa: E402
from app.seed import seed  # noqa: E402


@pytest_asyncio.fixture(scope="session", autouse=True)
async def _setup():
    await init_db()
    await seed()
    fake = fakeredis.aioredis.FakeRedis(decode_responses=True)
    app.dependency_overrides[get_redis] = lambda: fake
    yield
    await engine.dispose()
    _db_file.unlink(missing_ok=True)


@pytest_asyncio.fixture(scope="session")
async def client(_setup):
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test/api") as c:
        yield c


async def login(client, username, password) -> dict:
    r = await client.post("/auth/login", data={"username": username, "password": password})
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


@pytest_asyncio.fixture(scope="session")
async def admin_h(client):
    return await login(client, "admin", "admin12345")
