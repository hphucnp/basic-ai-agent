import json
import os
from typing import cast

from dotenv import load_dotenv
from openai import AsyncOpenAI
from openai.types.responses import ResponseInputItemParam

from app.tools import tool_registry, tools

load_dotenv()

client = AsyncOpenAI(
    api_key=os.environ["DEEPSEEK_API_KEY"],
    base_url="https://api.deepseek.com",
)

MAX_STEPS = 10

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


async def run_agent(
    question: str,
    history: list[ResponseInputItemParam] | None = None,
) -> str:
    conversation: list[ResponseInputItemParam] = (
        history if history is not None else []
    )
    conversation.append(
        cast(
            ResponseInputItemParam,
            {
                "role": "user",
                "content": question,
            },
        )
    )
    for step in range(MAX_STEPS):
        response = await client.responses.create(
            model="deepseek-flash",
            instructions=SYSTEM_PROMPT,
            input=conversation,
            tools=tools,
            reasoning={"effort": "none"},
        )

        function_calls = [item for item in response.output if item.type == "function_call"]
        if not function_calls:
            if response.output_text:
                return response.output_text
            break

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
                    print(f"Step {step + 1}: {call.name}")
                    result = tool.execute(call.arguments)
                except (json.JSONDecodeError, TypeError):
                    result = {"error": f"Invalid arguments for {call.name}"}

            conversation.append(
                cast(
                    ResponseInputItemParam,
                    {
                        "type": "function_call_output",
                        "call_id": call.call_id,
                        "output": json.dumps(result),
                    },
                )
            )

    return "Please contact a customer support specialist."
