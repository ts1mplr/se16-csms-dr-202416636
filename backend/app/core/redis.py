import json
import logging
from typing import Any
import redis.asyncio as aioredis

from app.core.config import settings

logger = logging.getLogger(__name__)

redis_client: aioredis.Redis | None = None


async def init_redis() -> aioredis.Redis | None:
    global redis_client
    try:
        redis_client = aioredis.from_url(
            settings.REDIS_URL,
            encoding="utf-8",
            decode_responses=True,
        )
        await redis_client.ping()
        logger.info("Connected to Redis at %s", settings.REDIS_URL)
        return redis_client
    except Exception as exc:
        logger.warning("Redis unavailable (%s). Proceeding with graceful fallback.", exc)
        redis_client = None
        return None


async def close_redis() -> None:
    global redis_client
    if redis_client is not None:
        try:
            await redis_client.aclose()
        except Exception as exc:
            logger.warning("Error closing Redis connection: %s", exc)
        finally:
            redis_client = None


def get_redis() -> aioredis.Redis | None:
    return redis_client


async def cache_get_json(key: str) -> Any | None:
    if redis_client is None:
        return None
    try:
        raw = await redis_client.get(key)
        if raw is not None:
            return json.loads(raw)
    except Exception as exc:
        logger.debug("Redis GET failed for key %s: %s", key, exc)
    return None


async def cache_set_json(key: str, value: Any, ttl: int | None = None) -> None:
    if redis_client is None:
        return
    try:
        payload = json.dumps(value, default=str)
        if ttl:
            await redis_client.setex(key, ttl, payload)
        else:
            await redis_client.set(key, payload)
    except Exception as exc:
        logger.debug("Redis SET failed for key %s: %s", key, exc)


async def cache_delete(*keys: str) -> None:
    if redis_client is None or not keys:
        return
    try:
        await redis_client.delete(*keys)
    except Exception as exc:
        logger.debug("Redis DEL failed for keys %s: %s", keys, exc)


async def invalidate_stations_cache(station_id: int | None = None) -> None:
    keys = ["stations:list"]
    if station_id is not None:
        keys.append(f"stations:detail:{station_id}")
    await cache_delete(*keys)


async def acquire_connector_lock(connector_id: int, ttl_seconds: int = 10) -> bool:
    """Acquire a short distributed lock in Redis to prevent concurrent start on the same connector."""
    if redis_client is None:
        return True
    try:
        locked = await redis_client.set(
            f"lock:connector:{connector_id}",
            "locked",
            nx=True,
            ex=ttl_seconds,
        )
        return bool(locked)
    except Exception as exc:
        logger.debug("Redis lock error for connector %s: %s", connector_id, exc)
        return True


async def release_connector_lock(connector_id: int) -> None:
    if redis_client is None:
        return
    await cache_delete(f"lock:connector:{connector_id}")
