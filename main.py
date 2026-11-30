from fastapi import FastAPI

from app.agent import run_agent
from app.schemas import ChatRequest, ChatResponse

app = FastAPI(title="E-commerce AI Agent")


@app.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    answer = await run_agent(request.message)

    return ChatResponse(answer=answer)

if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=8000)