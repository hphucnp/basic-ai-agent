import os
from contextlib import asynccontextmanager
from uuid import uuid4

from fastapi import FastAPI, HTTPException, Request
from redis.asyncio import Redis

from app.agent import run_agent
from app.memory import ConversationMemory
from app.schemas import ChatRequest, ChatResponse


@asynccontextmanager
async def lifespan(app: FastAPI):
    redis = Redis.from_url(
        os.environ["REDIS_URL"],
        decode_responses=True,
    )
    await redis.ping()
    app.state.memory = ConversationMemory(redis)
    yield
    await redis.aclose()


app = FastAPI(title="E-commerce AI Agent", lifespan=lifespan)


@app.post("/chat", response_model=ChatResponse)
async def chat(body: ChatRequest, request: Request) -> ChatResponse:
    session_id = body.session_id or uuid4()
    session_key = str(session_id)
    memory: ConversationMemory = request.app.state.memory
    history = await memory.load(session_key)
    print(f"Session {session_key} history: {history}")
    previous_count = len(history)
    answer = await run_agent(body.message, history=history)
    if answer is None:
        raise HTTPException(
            status_code=502,
            detail="The model did not produce a final answer.",
        )
    await memory.append(session_key, history[previous_count:])
    return ChatResponse(answer=answer, session_id=session_id)


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=8000)
