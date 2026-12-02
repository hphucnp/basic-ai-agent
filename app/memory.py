import json
from typing import Any

from redis.asyncio import Redis


class ConversationMemory:

    def __init__(self, redis: Redis):
        self.redis = redis
        self.ttl = 86400

    def _key(self, session_id: str) -> str:
        return f"conversation:{session_id}"

    async def load(
        self,
        session_id: str,
    ) -> list[dict[str, Any]]:

        data = await self.redis.get(
            self._key(session_id)
        )

        if data is None:
            return []

        return json.loads(data)

    async def save(
        self,
        session_id: str,
        history: list[dict[str, Any]],
    ) -> None:

        await self.redis.set(
            self._key(session_id),
            json.dumps(history, ensure_ascii=False),
            ex=self.ttl,
        )

    async def clear(self, session_id: str) -> None:
        await self.redis.delete(
            self._key(session_id)
        )