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

BROWSER_TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "open_url",
            "description": "Opens a URL in the browser tab.",
            "parameters": {
                "type": "object",
                "properties": {"url": {"type": "string", "description": "Full URL to open"}},
                "required": ["url"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "click_element",
            "description": "Clicks an element on the page by CSS selector or XPath.",
            "parameters": {
                "type": "object",
                "properties": {
                    "selector": {"type": "string", "description": "CSS selector"},
                    "xpath":    {"type": "string", "description": "XPath expression"}
                }
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "type_text",
            "description": "Types text into an input field.",
            "parameters": {
                "type": "object",
                "properties": {
                    "text":     {"type": "string"},
                    "selector": {"type": "string"},
                    "xpath":    {"type": "string"}
                },
                "required": ["text"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "scroll_to_element",
            "description": "Scrolls an element into view.",
            "parameters": {
                "type": "object",
                "properties": {
                    "selector": {"type": "string"},
                    "xpath":    {"type": "string"}
                }
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "extract_dom",
            "description": "Extracts the current page DOM to find elements and their selectors or XPaths.",
            "parameters": {"type": "object", "properties": {}}
        }
    },
    {
        "type": "function",
        "function": {
            "name": "screenshot_page",
            "description": "Takes a screenshot of the current browser page.",
            "parameters": {"type": "object", "properties": {}}
        }
    },
]

TOOL_COMMAND_MAP = {
    "open_url":       ("open_url",   lambda p: p),
    "click_element":  ("click",      lambda p: p),
    "type_text":      ("type",       lambda p: p),
    "scroll_to_element": ("scroll",  lambda p: p),
    "extract_dom":    ("extract_dom", lambda p: {}),
    "screenshot_page": ("screenshot_page", lambda p: {}),
}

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
        selected_agent = await select_best_agent(message)
        system_prompt = selected_agent["system_prompt"] if selected_agent else None
        agent_name = selected_agent["name"] if selected_agent else "General Orbi"
        print(f"[Orchestrator] Using Agent: {agent_name}")

        # 3. Decompose Goal into Atomic Steps
        steps, todo_ids = await create_plan(session_id, message)
        
        # 4. Execute each step in a dedicated loop
        results = []
        for i, step in enumerate(steps):
            print(f"[Orchestrator] Executing Step {i+1}/{len(steps)}: {step}")
            await update_todo_status(todo_ids[i], "in_progress")
            
            output = await run_optimized_loop(
                session_id, 
                goal=step, 
                system_prompt=system_prompt
            )
            
            results.append(output)
            await update_todo_status(todo_ids[i], "completed")

        summary = f"Task completed using {agent_name}. Final result: {results[-1]}"

        return {
            "todos": steps,
            "actions": results,
            "result": summary
        }


# Global Orchestrator instance
orchestrator = Orchestrator()
