from contextlib import asynccontextmanager
import logging
from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.database import AsyncSessionLocal, Base, engine, get_db
from app.core.redis import close_redis, get_redis, init_redis
import app.models  # noqa: F401 - ensure all models are registered on Base.metadata
from app.routers import auth, charging, connectors, stations, users
from app.services.seed import seed_initial_data

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Starting up %s v%s...", settings.PROJECT_NAME, settings.VERSION)
    await init_redis()

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    if settings.SEED_DATA:
        async with AsyncSessionLocal() as session:
            await seed_initial_data(session)

    yield

    logger.info("Shutting down %s...", settings.PROJECT_NAME)
    await close_redis()
    await engine.dispose()


app = FastAPI(
    title=settings.PROJECT_NAME,
    version=settings.VERSION,
    description=(
        "Hệ thống quản lý trạm sạc xe điện (Charging Station Management System - CSMS) "
        "xây dựng bằng FastAPI, SQLAlchemy Async (PostgreSQL/asyncpg), Redis, Argon2 & PyJWT."
    ),
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router, prefix=settings.API_PREFIX)
app.include_router(users.router, prefix=settings.API_PREFIX)
app.include_router(stations.router, prefix=settings.API_PREFIX)
app.include_router(connectors.router, prefix=settings.API_PREFIX)
app.include_router(charging.router, prefix=settings.API_PREFIX)


@app.get("/", tags=["System"], summary="Thông tin hệ thống")
async def root() -> dict[str, str]:
    return {
        "service": settings.PROJECT_NAME,
        "version": settings.VERSION,
        "docs": "/docs",
        "api_prefix": settings.API_PREFIX,
    }


@app.get("/health", tags=["System"], summary="Kiểm tra trạng thái kết nối Database & Redis")
@app.get(f"{settings.API_PREFIX}/health", tags=["System"], include_in_schema=False)
async def health_check(db: AsyncSession = Depends(get_db)) -> dict[str, str]:
    db_status = "disconnected"
    try:
        await db.execute(text("SELECT 1"))
        db_status = "connected"
    except Exception as exc:
        db_status = f"error: {exc}"

    redis_status = "disconnected"
    r = get_redis()
    if r is not None:
        try:
            await r.ping()
            redis_status = "connected"
        except Exception as exc:
            redis_status = f"error: {exc}"

    return {
        "status": "ok" if db_status == "connected" else "degraded",
        "database": db_status,
        "redis": redis_status,
    }
