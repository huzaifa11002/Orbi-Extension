import json
import asyncio
from typing import List, Dict, Any, Optional
from server.services.openrouter_client import client as or_client
from server.tools.browser_tools import bridge, BROWSER_TOOLS, TOOL_COMMAND_MAP
from server.database import execute_query, save_snapshot, log_execution
from server.model_router import model_router

async def run_optimized_loop(session_id: str, goal: str, max_steps: int = 15, system_prompt: Optional[str] = None):
    """
    Optimized Stateless Execution Loop:
    1. EXTRACT ONLY COMPRESSED DOM.
    2. SEND ONLY CURRENT STATE (Stateless).
    3. STRICT JSON OUTPUT.
    4. NO HISTORY (History stored in SQLite only).
    """
    print(f"[OptimizedLoop] Starting for goal: {goal}")
    
    current_model = model_router.get_model("executor")
    
    last_action_result = None
    
    for step in range(max_steps):
        # 1. Extract Compressed DOM
        from server.agent_loop import extract_dom_state # Reuse helper
        dom_data = await extract_dom_state(session_id)
        
        # 2. Save Snapshot (SQLite)
        snapshot_id = await save_snapshot(session_id, dom_data)
        
        # 3. Construct Stateless Message (Goal + URL + Compressed DOM)
        # CRITICAL REQ 2: DO NOT send previous DOMs or message history.
        stateless_prompt = (
            "You are a browser automation executor. You must output ONLY JSON.\n"
            "NO explanations. NO reasoning. NO chat.\n"
            "Format:\n"
            "{\n"
            "  \"action\": \"click|type|navigate|scroll|complete\",\n"
            "  \"selector\": \"css_selector\",\n"
            "  \"text\": \"text_to_type\",\n"
            "  \"url\": \"url_to_navigate\",\n"
            "  \"direction\": \"up|down\",\n"
            "  \"amount\": 300,\n"
            "  \"complete\": true|false\n"
            "}\n\n"
            f"Goal: {goal}\n"
            f"Current URL: {dom_data.get('url')}\n"
            f"DOM Elements: {json.dumps(dom_data.get('elements', []))}\n"
        )
        
        if last_action_result:
            stateless_prompt += f"\nLast Action Result: {json.dumps(last_action_result)}"

        if system_prompt:
            stateless_prompt = f"{system_prompt}\n\n{stateless_prompt}"

        messages = [{"role": "user", "content": stateless_prompt}]

        # 4. Get completion with Fallback & Budget Logic (CRITICAL REQ 7)
        from server.token_limiter import token_limiter
        if not token_limiter.check_budget(messages, estimated_output=500):
            return "Error: Token budget exceeded. Try reducing task complexity."

        try:
            response = await or_client.get_completion(
                messages, 
                model=current_model,
                max_tokens=500
            )
            raw_content = response.choices[0].message.content.strip()
            
            # 5. Parse Action JSON (Structured Output Enforcement)
            try:
                # Remove markdown code blocks if model added them
                if "```json" in raw_content:
                    raw_content = raw_content.split("```json")[1].split("```")[0].strip()
                elif "```" in raw_content:
                    raw_content = raw_content.split("```")[1].strip()
                
                action_data = json.loads(raw_content)
                action = action_data.get("action")
                
                if action_data.get("complete") is True or action == "complete":
                    print(f"[OptimizedLoop] Task marked complete: {goal}")
                    return "Success"

                # 6. Map and Execute Action
                last_action_result = await execute_atomic_action(session_id, action_data, goal, snapshot_id)
                
            except json.JSONDecodeError:
                print(f"[OptimizedLoop] JSON Parse Error: {raw_content}")
                last_action_result = {"status": "error", "message": "Invalid JSON response from model"}
                continue

        except Exception as e:
            print(f"[OptimizedLoop] Error with model {current_model}: {e}")
            next_model = model_router.get_fallback(current_model)
            if next_model:
                current_model = next_model
                print(f"[OptimizedLoop] Switched to fallback model: {current_model}")
            else:
                return f"Error: {str(e)}"

    return "Reached maximum steps."

async def execute_atomic_action(session_id: str, action_data: dict, goal: str, snapshot_id: str):
    action = action_data.get("action")
    
    bridge_command = None
    params = {}

    if action == "click":
        bridge_command = "CLICK_ELEMENT"
        params = {"selector": action_data.get("selector")}
    elif action == "type":
        bridge_command = "TYPE_TEXT"
        params = {"selector": action_data.get("selector"), "text": action_data.get("text")}
    elif action == "navigate":
        bridge_command = "OPEN_URL"
        params = {"url": action_data.get("url")}
    elif action == "scroll":
        bridge_command = "SCROLL"
        params = {"direction": action_data.get("direction", "down"), "amount": action_data.get("amount", 300)}
    
    if bridge_command:
        result = await bridge.execute_command(session_id, bridge_command, params)
        await log_execution(session_id, goal, action, action_data, result, snapshot_id)
        return result
    return {"status": "error", "message": f"Unknown action: {action}"}
