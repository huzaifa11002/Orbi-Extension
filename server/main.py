from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
from server.services.openrouter_client import configure_sdk

# Configure SDK before importing any agent modules
configure_sdk()

from server.models import ChatRequest, ChatResponse, SubagentCreate, BrowserResult, Todo
from server.database import init_db, execute_query
from server.orbi_agents.orchestrator import orchestrator
from server.tools.browser_tools import bridge
from server.orbi_agents.subagent_loader import list_subagents, get_subagent_prompt
from server.tools.todo_tools import get_todos
from agents import MaxTurnsExceeded, InputGuardrailTripwireTriggered
import uuid
import asyncio


@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    yield

app = FastAPI(title="Orbi Browser Agent API", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
async def root():
    return {"status": "ok", "message": "Orbi API is running"}

@app.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    """Main entry point for user interaction"""
    try:
        await execute_query("INSERT OR IGNORE INTO sessions (id) VALUES (?)", (request.session_id,))

        result = await orchestrator.handle_request(
            message=request.message,
            session_id=request.session_id,
            active_subagent_id=request.active_subagent
        )

        # Get up-to-date todos from DB for the response
        current_todos = await get_todos(request.session_id)

        return ChatResponse(
            todos=[Todo(**t) for t in current_todos],
            actions=result.get("actions", []),
            result=result.get("result", "")
        )
    except Exception as e:
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Internal Server Error: {str(e)}")

@app.post("/subagents/create")
async def create_subagent(request: SubagentCreate):
    """Creates a new specialized subagent"""
    agent_id = str(uuid.uuid4())
    await execute_query(
        "INSERT INTO subagents (id, name, description, system_prompt) VALUES (?, ?, ?, ?)",
        (agent_id, request.name, request.description, request.system_prompt)
    )
    return {"id": agent_id, "status": "created"}

@app.get("/subagents/list")
async def get_subagents():
    """Returns all user-defined subagents"""
    return await list_subagents()

@app.get("/browser/command")
async def get_browser_command(timeout: float = 5.0):
    """Endpoint for the extension to poll for new commands.
    Uses a configurable timeout (default 5s, can be set to 0 for non-blocking)."""
    try:
        command = await asyncio.wait_for(bridge.pending_commands.get(), timeout=timeout)
        return command
    except asyncio.TimeoutError:
        return {"status": "idle"}

@app.post("/browser/result")
async def post_browser_result(result: BrowserResult):
    """Endpoint for the extension to report execution results"""
    status = result.status or result.result.get("status", "unknown")
    detail = result.result.get("detail") or result.result.get("message", "No detail")
    print(f"[Server] Received Result: {status} - {detail}")
    command_id = result.result.get("id") or result.result.get("command_id")
    if command_id:
        bridge.set_result(command_id, result.result)
    return {"status": "ok"}



if __name__ == "__main__":
    import uvicorn
    import logging
    
    # Silence access logs specifically for health/polling if they are too noisy
    # For now, we just disable standard access logging to keep the console clean for Orbi traces
    log_config = uvicorn.config.LOGGING_CONFIG
    log_config["loggers"]["uvicorn.access"]["level"] = "WARNING"
    
    print("[Server] Starting Orbi Backend on http://0.0.0.0:8000")
    uvicorn.run(app, host="0.0.0.0", port=8000, log_config=log_config)

