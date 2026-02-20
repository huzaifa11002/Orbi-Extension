from server.optimized_loop import run_optimized_loop
from server.services.openrouter_client import client as or_client
from server.tools.todo_tools import create_todo, update_todo_status
from server.orbi_agents.agent_registry import select_best_agent
from server.orbi_agents.planner import create_plan
from server.model_router import model_router
from server.context import OrbiContext
from typing import Optional
import asyncio

# ── Conversational intent classifier ─────────────────────────
from server.tools.browser_tools import bridge

# Tools are managed by optimized_loop and browser_tools


# ── Conversational intent classifier ─────────────────────────────────────────
CONVERSATIONAL_KEYWORDS = {
    "hi", "hello", "hey", "thanks", "thank you", "ok", "okay",
    "yes", "no", "bye", "goodbye", "what can you do", "who are you",
    "help", "?", "how are you", "sup", "what's up"
}

def is_conversational(message: str) -> bool:
    """Returns True if the message looks like a simple chat, not a browser task."""
    msg = message.lower().strip().rstrip("?!.")
    if msg in CONVERSATIONAL_KEYWORDS:
        return True
    if len(msg.split()) <= 4 and not any(kw in msg for kw in
            ["open", "go to", "click", "search", "type", "find", "email",
             "navigate", "read", "write", "fill", "scroll", "download", "login"]):
        return True
    return False

async def simple_reply(session_id: str, message: str) -> str:
    """Generates a plain conversational response without creating a task plan."""
    messages = [
        {"role": "system", "content": (
            "You are Orbi, a helpful browser automation assistant. "
            "Respond naturally and concisely to the user's message. "
            "If they ask what you can do, explain you can automate browser tasks."
        )},
        {"role": "user", "content": message}
    ]
    response = await or_client.get_completion(messages)
    return response.choices[0].message.content.strip()

class Orchestrator:
    async def handle_request(
        self,
        message: str,
        session_id: str,
        active_subagent_id: Optional[str] = None
    ) -> dict:

        # 1. Conversational intent check — skip planning/loop for simple chat
        if is_conversational(message):
            reply = await simple_reply(session_id, message)
            return {
                "todos": [],
                "actions": [reply],
                "result": reply
            }

        # 2. Select Specialized Sub-Agent
        system_prompt = None
        agent_name = "General Orbi"
        
        # Priority: Manual Selection > LLM Classification
        if active_subagent_id:
            from .subagent_loader import load_subagent_by_id
            manual_agent = await load_subagent_by_id(active_subagent_id)
            if manual_agent:
                system_prompt = manual_agent.get("system_prompt")
                agent_name = manual_agent.get("name")
                print(f"[Orchestrator] Using Manually Selected Agent: {agent_name}")
        
        if not system_prompt:
            selected_agent = await select_best_agent(message)
            if selected_agent:
                system_prompt = selected_agent["system_prompt"]
                agent_name = selected_agent["name"]
                print(f"[Orchestrator] Using AI-Selected Agent: {agent_name}")

        # 3. Decompose Goal into Atomic Steps
        steps, todo_ids = await create_plan(session_id, message)
        
        # 4. Execute each step in a dedicated loop
        results = []
        for i, step in enumerate(steps):
            print(f"[Orchestrator] Executing Step {i+1}/{len(steps)}: {step}")
            await update_todo_status(todo_ids[i], "in_progress")
            
            try:
                output = await run_optimized_loop(
                    session_id, 
                    goal=step, 
                    system_prompt=system_prompt
                )
                results.append(output)
                await update_todo_status(todo_ids[i], "completed")
            except Exception as e:
                print(f"[Orchestrator] Step Failed: {e}")
                results.append(f"Error executing step: {str(e)}")
                await update_todo_status(todo_ids[i], "failed")

        summary = f"Task completed using {agent_name}."
        if results:
            summary += f" Final state: {results[-1]}"

        return {
            "todos": steps,
            "actions": results,
            "result": summary
        }



# Global Orchestrator instance
orchestrator = Orchestrator()
