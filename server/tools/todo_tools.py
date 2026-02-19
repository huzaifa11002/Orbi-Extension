from server.database import execute_query, fetch_all
from server.models import Todo
from datetime import datetime
import uuid
from agents import RunContextWrapper, function_tool
from server.context import OrbiContext

# Internal functions for services
async def create_todo(session_id: str, description: str):
    """Creates a new TODO in the session"""
    todo_id = str(uuid.uuid4())
    await execute_query(
        "INSERT INTO todos (id, session_id, description, status) VALUES (?, ?, ?, ?)",
        (todo_id, session_id, description, "pending")
    )
    return {"id": todo_id, "status": "success"}

async def update_todo_status(todo_id: str, status: str):
    """Updates the status of a TODO"""
    await execute_query(
        "UPDATE todos SET status = ? WHERE id = ?",
        (status, todo_id)
    )
    return {"status": "success"}

async def get_todos(session_id: str):
    """Retrieves all TODOs for a session"""
    rows = await fetch_all("SELECT * FROM todos WHERE session_id = ? ORDER BY created_at ASC", (session_id,))
    return [dict(row) for row in rows]

# SDK Tools for agents
@function_tool
async def create_todo_tool(ctx: RunContextWrapper[OrbiContext], description: str):
    """Creates a new TODO in the current session. Use this when planning or updating the task list."""
    return await create_todo(ctx.context.session_id, description)

@function_tool
async def update_todo_status_tool(ctx: RunContextWrapper[OrbiContext], todo_id: str, status: str):
    """Updates the status of a TODO (e.g., 'pending', 'in_progress', 'completed')."""
    return await update_todo_status(todo_id, status)

@function_tool
async def get_todos_tool(ctx: RunContextWrapper[OrbiContext]):
    """Retrieves all TODOs for the current session."""
    return await get_todos(ctx.context.session_id)
