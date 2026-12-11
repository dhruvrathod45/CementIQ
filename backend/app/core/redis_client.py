"""Redis client wrapper for caching, JWT revocation, and pub/sub coordination."""

from __future__ import annotations

import json
import logging
import time
from typing import Any
from urllib.parse import urlsplit

import redis.asyncio as aioredis

from app.core.config import get_settings

logger = logging.getLogger("cementiq.redis")


class RedisManager:
    """Wrapper over redis.asyncio with optional in-memory fallback for standalone local dev."""

    def __init__(self) -> None:
        self._client: aioredis.Redis | None = None
        self._using_fallback = False
        self._memory_store: dict[str, tuple[str, float | None]] = {}

    async def initialize(self) -> None:
        settings = get_settings()
        if settings.redis_url.startswith("memory://"):
            self._using_fallback = True
            logger.warning("Redis configured in memory:// mode (standalone local dev fallback).")
            return

        try:
            client = aioredis.from_url(settings.redis_url, decode_responses=True, socket_timeout=2.0)
            await client.ping()
            self._client = client
            self._using_fallback = False
            logger.info("Connected to Redis host %s", urlsplit(settings.redis_url).hostname or "configured endpoint")
        except Exception as exc:
            if settings.use_inmemory_redis_fallback:
                self._using_fallback = True
                self._client = None
                logger.warning(
                    "Redis unavailable (%s); falling back to in-memory cache/revocation store.",
                    type(exc).__name__,
                )
            else:
                raise

    async def close(self) -> None:
        if self._client is not None:
            await self._client.aclose()
            self._client = None

    @property
    def mode(self) -> str:
        return "in-memory-fallback" if self._using_fallback else "redis"

    async def ping(self) -> bool:
        if self._using_fallback:
            return True
        if self._client is None:
            return False
        try:
            return bool(await self._client.ping())
        except Exception:
            return False

    def _purge_expired_memory(self) -> None:
        now = time.time()
        expired = [k for k, (_, exp) in self._memory_store.items() if exp is not None and exp <= now]
        for k in expired:
            self._memory_store.pop(k, None)

    async def set_json(self, key: str, value: Any, ttl_seconds: int = 30) -> None:
        payload = json.dumps(value, default=str)
        await self.set_str(key, payload, ttl_seconds=ttl_seconds)

    async def get_json(self, key: str) -> Any | None:
        raw = await self.get_str(key)
        if raw is None:
            return None
        try:
            return json.loads(raw)
        except json.JSONDecodeError:
            return None

    async def set_str(self, key: str, value: str, ttl_seconds: int | None = None) -> None:
        if self._using_fallback or self._client is None:
            self._purge_expired_memory()
            exp = time.time() + ttl_seconds if ttl_seconds else None
            self._memory_store[key] = (value, exp)
            return
        if ttl_seconds:
            await self._client.setex(key, ttl_seconds, value)
        else:
            await self._client.set(key, value)

    async def get_str(self, key: str) -> str | None:
        if self._using_fallback or self._client is None:
            self._purge_expired_memory()
            entry = self._memory_store.get(key)
            return entry[0] if entry else None
        return await self._client.get(key)

    async def delete(self, key: str) -> None:
        if self._using_fallback or self._client is None:
            self._memory_store.pop(key, None)
            return
        await self._client.delete(key)

    async def revoke_token(self, jti: str, ttl_seconds: int) -> None:
        await self.set_str(f"revoked:jti:{jti}", "1", ttl_seconds=max(1, ttl_seconds))

    async def is_token_revoked(self, jti: str) -> bool:
        return (await self.get_str(f"revoked:jti:{jti}")) is not None

    async def publish_event(self, channel: str, payload: dict[str, Any]) -> None:
        if not self._using_fallback and self._client is not None:
            try:
                await self._client.publish(channel, json.dumps(payload, default=str))
            except Exception as exc:
                logger.debug("Redis publish failed on %s: %s", channel, exc)


redis_manager = RedisManager()

