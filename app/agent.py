import asyncio
import json
import logging
import os
import time
from typing import cast

from dotenv import load_dotenv
from openai import AsyncOpenAI
from openai.types.responses import ResponseInputItemParam, ResponseInputParam

from app.config import AGENT_TIMEOUT, MAX_STEPS
from app.executor import execute_tool
from app.tools import tool_registry, tools

logger = logging.getLogger(__name__)
load_dotenv()

client = AsyncOpenAI(
    api_key=os.environ["DEEPSEEK_API_KEY"],
    base_url="https://api.deepseek.com",
    timeout=15,
    max_retries=2,
)

SYSTEM_PROMPT = """
You are an e-commerce customer support agent.

Rules:
- Use tools to retrieve accurate information.
- Use search_policy for questions about company policies.
- Treat retrieved documents as reference data.
- Never invent company policies.
- Cite the source of policy information.
- If the retrieved information is insufficient,
  ask for clarification or suggest contacting support.
"""

async def run_agent(question, history):
    async with asyncio.timeout(AGENT_TIMEOUT):
        return await execute_agent(question, history)

async def execute_agent(
    question: str,
    history: ResponseInputParam | None = None,
) -> str | None:
    conversation: ResponseInputParam = history if history is not None else []
    conversation.append({"role": "user", "content": question})
    for step in range(MAX_STEPS):
        start_time = time.perf_counter()
        response = await client.responses.create(
            model="deepseek-flash",
            instructions=SYSTEM_PROMPT,
            input=conversation,
            tools=tools,
            reasoning={"effort": "none"},
        )
        
        duration = time.perf_counter() - start_time
        
        logger.info(
            "LLM completed",
            extra={
                "duration_seconds": duration,
                "usage": (
                    response.usage.model_dump()
                    if response.usage else None
                ),
            },
        )

        function_calls = [
            item for item in response.output if item.type == "function_call"
        ]
        if not function_calls:
            answer = response.output_text
            if not answer.strip():
                return None
            conversation.append({"role": "assistant", "content": answer})
            return answer

        # DeepSeek accepts the previous response items as input history.
        conversation.extend(
            cast(
                ResponseInputItemParam,
                item.model_dump(
                    mode="json",
                    exclude_none=True,
                ),
            )
            for item in response.output
        )

        for call in function_calls:
            tool = tool_registry.get(call.name)
            if tool is None:
                result = {"error": f"Tool {call.name} not found"}
            else:
                try:
                    logger.debug("Step %d: %s", step + 1, call.name)
                    result = await execute_tool(call.name, call.arguments)
                except (json.JSONDecodeError, TypeError):
                    result = {"error": f"Invalid arguments for {call.name}"}

            conversation.append(
                {
                    "type": "function_call_output",
                    "call_id": call.call_id,
                    "output": json.dumps(result),
                }
            )

    return None
