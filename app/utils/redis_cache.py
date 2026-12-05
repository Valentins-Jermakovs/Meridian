import json
from typing import Any

from redis.asyncio import Redis


class RedisCache:
    """Provide asynchronous Redis caching operations."""

    def __init__(
        self,
        client: Redis,
        ttl: int,
    ):
        """Initialize the Redis cache."""

        self.client = client
        self.ttl = ttl

    async def get(
        self,
        key: str,
    ) -> Any | None:
        """Retrieve and deserialize a cached value."""

        value = await self.client.get(key)

        if value is None:
            return None

        return json.loads(value)

    async def set(
        self,
        key: str,
        value: Any,
        ttl: int | None = None,
    ) -> None:
        """Serialize and store a value with an expiration time."""

        await self.client.set(
            key,
            json.dumps(value, default=str),
            ex=ttl or self.ttl,
        )

    async def delete(
        self,
        key: str,
    ) -> None:
        """Delete a cached value."""

        await self.client.delete(key)

    async def exists(
        self,
        key: str,
    ) -> bool:
        """Check whether a cache key exists."""

        return bool(await self.client.exists(key))

    async def delete_pattern(
        self,
        pattern: str,
    ) -> None:
        """Delete all keys matching a pattern."""

        keys = [
            key
            async for key in self.client.scan_iter(match=pattern)
        ]

        if keys:
            await self.client.delete(*keys)