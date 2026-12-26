from __future__ import annotations

import json
from typing import Any

import redis.asyncio as redis

from app.core.config import get_settings


class CacheClient:
    """Async Redis wrapper with graceful in-memory fallback when Redis is unavailable."""

    def __init__(self) -> None:
        self._client: redis.Redis | None = None
        self._memory: dict[str, str] = {}
        self.connected: bool = False

    async def connect(self) -> None:
        settings = get_settings()
        try:
            client = redis.from_url(
                settings.redis_url,
                encoding="utf-8",
                decode_responses=True,
                socket_connect_timeout=1.5,
            )
            await client.ping()
            self._client = client
            self.connected = True
        except Exception:
            self._client = None
            self.connected = False

    async def close(self) -> None:
        if self._client is not None:
            await self._client.aclose()
            self._client = None
            self.connected = False

    async def get_json(self, key: str) -> Any | None:
        raw: str | None = None
        if self._client is not None:
            try:
                raw = await self._client.get(key)
            except Exception:
                raw = self._memory.get(key)
        else:
            raw = self._memory.get(key)
        if raw is None:
            return None
        return json.loads(raw)

    async def set_json(self, key: str, value: Any, ttl_seconds: int = 60) -> None:
        raw = json.dumps(value, default=str)
        if self._client is not None:
            try:
                await self._client.set(key, raw, ex=ttl_seconds)
                return
            except Exception:
                pass
        self._memory[key] = raw


cache = CacheClient()
