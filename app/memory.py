import json

from openai.types.responses import ResponseInputParam
from redis.asyncio import Redis
from redis.asyncio.client import Pipeline


class ConversationMemory:

    def __init__(self, redis: Redis):
        self.redis = redis
        self.ttl = 86400

    def _key(self, session_id: str) -> str:
        return f"conversation:{session_id}"

    async def load(
        self,
        session_id: str,
    ) -> ResponseInputParam:

        data = await self.redis.get(
            self._key(session_id)
        )

        if data is None:
            return []

        return json.loads(data)

    async def save(
        self,
        session_id: str,
        history: ResponseInputParam,
    ) -> None:

        await self.redis.set(
            self._key(session_id),
            json.dumps(history, ensure_ascii=False),
            ex=self.ttl,
        )

    async def append(self, session_id: str, turn: ResponseInputParam) -> None:
        key = self._key(session_id)

        async def append_turn(pipe: Pipeline) -> None:
            data = await pipe.get(key)
            history: ResponseInputParam = json.loads(data) if data is not None else []
            history.extend(turn)
            pipe.multi()
            pipe.set(key, json.dumps(history, ensure_ascii=False), ex=self.ttl)

        await self.redis.transaction(append_turn, key)

    async def clear(self, session_id: str) -> None:
        await self.redis.delete(
            self._key(session_id)
        )
