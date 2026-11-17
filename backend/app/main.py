import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from redis.exceptions import RedisError
from sqlalchemy import text

from app.core.config import settings
from app.core.redis import redis_client
from app.db.session import SessionLocal, engine, init_db
from app.routers import admin, auth, connectors, stations, transactions, users
from app.seed import seed

logging.basicConfig(level=logging.INFO)


@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    await seed()
    yield
    await redis_client.aclose()
    await engine.dispose()


app = FastAPI(title=settings.PROJECT_NAME, version="1.0.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

for r in (auth.router, users.router, stations.router, connectors.router, transactions.router, admin.router):
    app.include_router(r, prefix=settings.API_PREFIX)


@app.get(f"{settings.API_PREFIX}/health", tags=["Health"])
async def health():
    status = {"database": "ok", "redis": "ok"}
    try:
        async with SessionLocal() as db:
            await db.execute(text("SELECT 1"))
    except Exception:
        status["database"] = "error"
    try:
        await redis_client.ping()
    except RedisError:
        status["redis"] = "error"
    return {"status": "ok" if all(v == "ok" for v in status.values()) else "degraded", **status}
