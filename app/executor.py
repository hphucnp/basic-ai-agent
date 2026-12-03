import asyncio
import logging

from pydantic import ValidationError

from app.config import TOOL_TIMEOUT
from app.tools import tool_registry

logger = logging.getLogger(__name__)

async def execute_tool(name: str, arguments: str) -> dict[str, object]:

    tool = tool_registry.get(name)
    if tool is None:
        logger.error(f"Tool {name} not found")
        return {"error": "Unknown tool"}

    try:
        return await asyncio.wait_for(
            asyncio.to_thread(tool.execute, arguments),
            timeout=TOOL_TIMEOUT,
        )
    except ValidationError:
        return {"error": "Invalid tool arguments"}
    except TimeoutError:
        return {"error": "Tool execution timed out"}

    except Exception:
        logger.exception(
            "Tool execution failed: %s", name
        )

        return {"error": "Tool temporarily unavailable"}
    
    
async def request_refund(
    order_id: str,
    idempotency_key: str,
):
    ...
    
from enum import StrEnum


class AgentStatus(StrEnum):
    RUNNING = "running"
    WAITING_APPROVAL = "waiting_approval"
    COMPLETED = "completed"
    FAILED = "failed"