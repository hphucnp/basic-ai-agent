import asyncio
import json
import operator
from typing import Annotated, TypedDict

from agent import SYSTEM_PROMPT, client, execute_tool
from langgraph.graph import END, START, StateGraph


class AgentState(TypedDict):
    history: Annotated[list[dict], operator.add]
    pending_calls: list[dict]
    answer: str
    

async def llm_node(state: AgentState) -> dict:
    response = await client.responses.create(
        model="deepseek-flash",
        instructions=SYSTEM_PROMPT,
        input=state["history"],
        tools=[],
        reasoning={"effort": "none"},
    )
    
    output = [
        item.model_dump(mode="json", exclude_none=True) for item in response.output
    ]
    
    pending_calls = [
        item for item in output if item.get("type") == "function_call"
    ]
    
    return {
        "history": output,
        "pending_calls": pending_calls,
        "answer": response.output_text,
    }

async def tool_node(state: AgentState) -> dict:

    outputs = []

    for call in state["pending_calls"]:

        result = await execute_tool(
            call["name"],
            call["arguments"],
        )

        outputs.append({
            "type": "function_call_output",
            "call_id": call["call_id"],
            "output": json.dumps(
                result,
                ensure_ascii=False,
            ),
        })

    return {
        "history": outputs,
        "pending_calls": [],
    }
    
def route_after_llm(state: AgentState):

    if state["pending_calls"]:
        return "tools"

    return END

def build_graph(checkpointer=None):

    builder = StateGraph(AgentState)

    builder.add_node("llm", llm_node)
    builder.add_node("tools", tool_node)

    builder.add_edge(START, "llm")

    builder.add_conditional_edges(
        "llm",
        route_after_llm,
        {
            "tools": "tools",
            END: END,
        },
    )

    builder.add_edge("tools", "llm")

    return builder.compile(
        checkpointer=checkpointer
    )
    
async def main():

    graph = build_graph()

    result = await graph.ainvoke(
        {
            "history": [
                {
                    "role": "user",
                    "content": "Đơn hàng #12345 đang ở đâu?",
                }
            ]
        },
        config={
            "recursion_limit": 25,
        },
    )

    print(result["answer"])


if __name__ == "__main__":
    asyncio.run(main())