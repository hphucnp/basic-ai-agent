from collections.abc import Callable
from dataclasses import dataclass

from openai.types.responses import FunctionToolParam
from pydantic import BaseModel, ConfigDict, Field

from app.knowledge_base import search_policy


@dataclass(frozen=True)
class Tool:
    name: str
    description: str
    parameters: dict[str, object]
    handler: Callable[..., dict[str, object]]
    schema: type[BaseModel]
    read_only: bool = True
    requires_approval: bool = False

    def definition(self) -> FunctionToolParam:
        return {
            "type": "function",
            "name": self.name,
            "description": self.description,
            "parameters": self.parameters,
            "strict": False,
        }

    def execute(self, arguments: str) -> dict[str, object]:
        parsed_arguments = self.schema.model_validate_json(arguments)
        return self.handler(**parsed_arguments.model_dump())


class PolicyArguments(BaseModel):
    model_config = ConfigDict(extra="forbid")
    query: str = Field(min_length=1)


class InventoryArguments(BaseModel):
    model_config = ConfigDict(extra="forbid")
    product_id: str = Field(min_length=1)


class OrderArguments(BaseModel):
    model_config = ConfigDict(extra="forbid")
    order_id: str = Field(min_length=1)


class ShipmentArguments(BaseModel):
    model_config = ConfigDict(extra="forbid")
    tracking_id: str = Field(min_length=1)


inventory = {
    "iphone-16-pro": 15,
    "macbook-pro": 5,
    "airpods-pro": 0,
}

orders: dict[str, dict[str, object]] = {
    "12345": {
        "status": "shipped",
        "tracking_id": "TRACK001"
    }
}

shipments: dict[str, dict[str, object]] = {
    "TRACK001": {
        "status": "in_transit",
        "estimated_delivery": "2026-11-29",
    }
}

def check_inventory(product_id: str) -> dict[str, object]:
    return {
        "product_id": product_id,
        "quantity": inventory.get(product_id, 0),
    }


def get_order(order_id: str) -> dict[str, object]:
    return orders.get(
        order_id,
        {"error": "Order not found"},
    )


def track_shipment(tracking_id: str) -> dict[str, object]:
    return shipments.get(
        tracking_id,
        {"error": "Shipment not found"},
    )


tool_registry = {
    tool.name: tool
    for tool in (
        Tool(
            name="check_inventory",
            description="Check available stock for a product.",
            parameters={
                "type": "object",
                "properties": {
                    "product_id": {
                        "type": "string",
                        "description": "Product ID in lowercase kebab-case",
                    }
                },
                "required": ["product_id"],
                "additionalProperties": False,
            },
            handler=check_inventory,
            schema=InventoryArguments,
        ),
        Tool(
            name="get_order",
            description="Retrieve order information by order ID.",
            parameters={
                "type": "object",
                "properties": {
                    "order_id": {"type": "string"},
                },
                "required": ["order_id"],
                "additionalProperties": False,
            },
            handler=get_order,
            schema=OrderArguments,
        ),
        Tool(
            name="track_shipment",
            description="Track shipment using its tracking ID.",
            parameters={
                "type": "object",
                "properties": {
                    "tracking_id": {"type": "string"},
                },
                "required": ["tracking_id"],
                "additionalProperties": False,
            },
            handler=track_shipment,
            schema=ShipmentArguments,
        ),
        Tool(
            name="search_policy",
            description=(
                "Search official customer support policies "
                "about returns, refunds, shipping and warranty."
            ),
            parameters=PolicyArguments.model_json_schema(),
            handler=search_policy,
            schema=PolicyArguments,
        ),
    )
}

tools = [tool.definition() for tool in tool_registry.values()]
