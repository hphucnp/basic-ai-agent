import pytest

from app.executor import execute_tool


@pytest.mark.asyncio
async def test_inventory():
    result = await execute_tool(
        "check_inventory",
        '{"product_id": "iphone-16-pro"}',
    )
    assert result["quantity"] == 15
    
@pytest.mark.asyncio
async def test_invalid_arguments():
    result = await execute_tool(
        "get_order",
        "{}",
    )
    assert result["error"] == "Invalid tool arguments"

@pytest.mark.asyncio
async def test_unknown_tool():
    result = await execute_tool(
        "unknown_tool",
        "{}",
    )
    assert result["error"] == "Unknown tool"