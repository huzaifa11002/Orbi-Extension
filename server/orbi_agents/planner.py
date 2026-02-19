from agents import Agent, Runner, RunConfig, ModelSettings
from server.services.openrouter_client import client as or_client, SDK_MODEL_ALIAS
from server.context import OrbiContext
from server.tools.todo_tools import create_todo
from pydantic import BaseModel, Field
from typing import List

class TaskPlan(BaseModel):
    steps: List[str] = Field(description="A list of atomic, clear, and strictly ordered steps to execute.")

planner_agent = Agent(
    name="TaskPlanner",
    instructions="""
    You are the Orbi Task Planner.
    Your job is to break the user's browser-related request into small, executable steps.
    
    Rules:
    - Each step must be atomic and clear.
    - Steps must be strictly ordered.
    - Focus on high-level UI actions (open, login, click, type, select).
    """,
    model=SDK_MODEL_ALIAS,
    model_settings=ModelSettings(max_tokens=or_client.max_tokens),
    output_type=TaskPlan
)


async def create_plan(session_id: str, message: str) -> tuple[List[str], List[str]]:
    """Decomposes a user request into a structured TODO list and saves them to the DB"""
    ctx = OrbiContext(session_id=session_id, user_message=message)
    
    result = await Runner.run(
        planner_agent,
        input=message,
        context=ctx,
        run_config=RunConfig(workflow_name="Task Planning")
    )
    
    plan: TaskPlan = result.final_output
    steps = plan.steps
    
    # Save todos to database
    todo_ids = []
    for step in steps:
        res = await create_todo(session_id, step)
        todo_ids.append(res["id"])
    
    return steps, todo_ids
