import json
from typing import Any, Optional
import structlog
from app.core.config import settings

log = structlog.get_logger()
_redis_client = None

async def _get_redis():
    global _redis_client
    if _redis_client is None and settings.REDIS_URL:
        try:
            import redis.asyncio as aioredis
            _redis_client = aioredis.from_url(settings.REDIS_URL, encoding="utf-8", decode_responses=True)
        except Exception as e:
            log.warning("redis_unavailable", error=str(e))
    return _redis_client

# In-memory fallback cache when Redis not available
_mem_cache: dict = {}

async def cache_get(key: str) -> Optional[Any]:
    try:
        r = await _get_redis()
        if r:
            val = await r.get(key)
            return json.loads(val) if val else None
        return _mem_cache.get(key)
    except Exception:
        return _mem_cache.get(key)

async def cache_set(key: str, value: Any, ttl: int = 300) -> None:
    try:
        r = await _get_redis()
        if r:
            await r.setex(key, ttl, json.dumps(value, default=str))
            return
        _mem_cache[key] = value
    except Exception:
        _mem_cache[key] = value

async def cache_delete(key: str) -> None:
    _mem_cache.pop(key, None)
    try:
        r = await _get_redis()
        if r:
            await r.delete(key)
    except Exception:
        pass

async def cache_delete_pattern(pattern: str) -> None:
    prefix = pattern.replace("*", "")
    for k in list(_mem_cache.keys()):
        if k.startswith(prefix):
            del _mem_cache[k]
    try:
        r = await _get_redis()
        if r:
            keys = await r.keys(pattern)
            if keys:
                await r.delete(*keys)
    except Exception:
        pass
