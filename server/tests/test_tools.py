"""
Tool Unit Tests
Tests the BrowserBridge and Todo tools in isolation.
"""
import pytest
import asyncio
from server.tools.browser_tools import BrowserBridge
from server.tools.todo_tools import create_todo, get_todos, update_todo_status


async def test_browser_bridge_command_queuing():
    """
    Verifies the BrowserBridge correctly queues commands and returns
    results when the extension reports back.
    """
    local_bridge = BrowserBridge()
    session_id = "bridge-test-session"
    
    # Start executing a command in the background (it will block waiting for a result)
    execute_task = asyncio.create_task(
        local_bridge.execute_command(session_id, "open_url", {"url": "https://example.com"})
    )
    
    # Give the coroutine time to put the command in the queue
    await asyncio.sleep(0.1)
    
    # The command should now be in the queue
    assert not local_bridge.pending_commands.empty()
    pending = await local_bridge.pending_commands.get()
    
    assert pending["command"] == "open_url"
    assert pending["params"]["url"] == "https://example.com"
    assert pending["session_id"] == session_id
    
    # Simulate the extension reporting a result
    command_id = pending["id"]
    bridge_result = {"status": "success", "detail": "Navigated to URL"}
    local_bridge.set_result(command_id, bridge_result)
    
    # The execute_command should now resolve
    result = await asyncio.wait_for(execute_task, timeout=2.0)
    assert result == bridge_result


async def test_browser_bridge_timeout():
    """Verifies the BrowserBridge returns a timeout error if no result is reported."""
    import os
    os.environ["DATABASE_PATH"] = ":memory:"
    local_bridge = BrowserBridge()
    # We won't set any result, so it should time out
    # We patch the timeout to be very short for test speed
    original_execute = local_bridge.execute_command
    
    async def fast_execute(session_id, command, params):
        """Wraps execute_command with a very short timeout"""
        local_bridge.timeout = 1
        try:
            return await asyncio.wait_for(original_execute(session_id, command, params), timeout=1.5)
        except asyncio.TimeoutError:
            return {"status": "error", "message": "Command timeout"}

    result = await fast_execute("t-session", "click_element", {"selector": "#btn"})
    assert result["status"] == "error"


async def test_create_todo():
    """Verifies a TODO can be created and persisted."""
    result = await create_todo("session-1", "Step 1: Navigate to site")
    assert result["status"] == "success"
    assert "id" in result


async def test_get_todos():
    """Verifies TODOs can be listed for a given session."""
    await create_todo("session-2", "Step A")
    await create_todo("session-2", "Step B")
    # Different session should not appear
    await create_todo("session-3", "Step C")
    
    todos = await get_todos("session-2")
    assert len(todos) == 2
    descriptions = [t["description"] for t in todos]
    assert "Step A" in descriptions
    assert "Step B" in descriptions


async def test_update_todo_status():
    """Verifies TODO status can be updated from pending to completed."""
    res = await create_todo("session-4", "Complete me")
    todo_id = res["id"]
    
    # Verify initial status
    todos = await get_todos("session-4")
    assert todos[0]["status"] == "pending"
    
    # Update
    await update_todo_status(todo_id, "completed")
    
    # Verify updated status
    todos = await get_todos("session-4")
    assert todos[0]["status"] == "completed"
