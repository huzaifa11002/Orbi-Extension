from agents import Agent, Runner, RunConfig, ModelSettings
from server.services.openrouter_client import client as or_client, SDK_MODEL_ALIAS
from server.model_router import model_router
from server.context import OrbiContext
from server.tools.todo_tools import create_todo
from pydantic import BaseModel, Field
from typing import List
import json

class TaskPlan(BaseModel):
    steps: List[str] = Field(description="A list of atomic, clear, and strictly ordered steps to execute.")

planner_agent = Agent(
    name="TaskPlanner",
    instructions="""You are the Orbi Task Planner. Your job is to decompose a complex browser task into a sequence of atomic executable steps.
    
    CRITICAL: Your response MUST be valid JSON in this exact format:
    {"steps": ["step 1", "step 2", "step 3"]}
    
    Rules for steps:
    1. Each step MUST be atomic (one single interaction like 'Open Gmail', 'Click search bar', 'Type text').
    2. Steps must be strictly ordered for sequential execution.
    3. Use technical action names like: open_url, click, type, scroll.
    
    Do NOT include any text outside the JSON object.""",
    model=SDK_MODEL_ALIAS,
    model_settings=ModelSettings(max_tokens=or_client.max_tokens),
    output_type=TaskPlan
)


async def create_plan(session_id: str, message: str) -> tuple[List[str], List[str]]:
    """Decomposes a user request into a structured TODO list and saves them to the DB"""
    from server.database import fetch_one, execute_query

    # 1. Check Cache (CRITICAL REQ 5: Run only once per goal)
    cached = await fetch_one("SELECT steps_json FROM planner_cache WHERE goal = ?", (message,))
    if cached:
        print(f"[Planner] Cache HIT for: {message}")
        steps = json.loads(cached["steps_json"])
    else:
        prompt_messages = [
            {
                "role": "system",
                "content": (
                    "You are a task planner for a browser automation agent. "
                    "Respond ONLY with a JSON object: {\"steps\": [\"step 1\", ...]}."
                )
            },
            {"role": "user", "content": f"Plan this task: {message}"}
        ]

        # 2. Call LLM to decompose (CRITICAL REQ 7: Budget Check)
        from server.token_limiter import token_limiter
        if not token_limiter.check_budget(prompt_messages, estimated_output=500):
            print("[Planner] REJECTED: Token budget exceeded.")
            return [message], []

        planner_model = model_router.get_model("planner")
        steps = [message]
        try:
            response = await or_client.get_completion(prompt_messages, model=planner_model)
            raw = response.choices[0].message.content.strip()
            
            if "```json" in raw:
                raw = raw.split("```json")[1].split("```")[0].strip()
            
            parsed = json.loads(raw[raw.find("{"):raw.rfind("}")+1])
            steps = parsed.get("steps", [])
            
            if steps:
                await execute_query("INSERT OR REPLACE INTO planner_cache (goal, steps_json) VALUES (?, ?)", (message, json.dumps(steps)))
        except Exception as e:
            print(f"[Planner Error] {e}")

    steps = steps or [message]

    # Save todos to database
    todo_ids = []
    for step in steps:
        res = await create_todo(session_id, step)
        todo_ids.append(res["id"])

    return steps, todo_ids
