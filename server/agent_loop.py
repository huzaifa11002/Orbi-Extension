import json
import uuid
import asyncio
from datetime import datetime
from typing import List, Dict, Any, Optional

from server.database import execute_query, save_snapshot, log_execution
from server.services.openrouter_client import client as or_client
from server.tools.browser_tools import bridge, BROWSER_TOOLS, TOOL_COMMAND_MAP

async def extract_dom_state(session_id: str) -> Dict[str, Any]:
    """Helper to get current DOM state from the extension"""
    print(f"[Loop] Extracting DOM for session {session_id}")
    result = await bridge.execute_command(session_id, "EXTRACT_DOM", {})
    if result.get("status") == "success":
        return result.get("data", {})
    return {"error": result.get("detail", "Failed to extract DOM")}

async def run_agent_loop(session_id: str, goal: str, max_steps: int = 15, system_prompt: Optional[str] = None):
    """
    Main Orchestrator Loop:
    1. Extract DOM
    2. Save Snapshot
    3. Decide Action (LLM)
    4. Execute Tool
    5. Verify & Repeat
    """
    print(f"[Loop] Starting agent loop for goal: {goal}")
    
    default_prompt = (
        "You are Orbi, a browser automation agent. "
        "You MUST use tools to perform all browser actions. "
        "You are NOT allowed to only describe actions. "
        "You MUST execute actions using tools. "
        "After each action, you MUST extract DOM again and reassess state. "
        "You MUST continue until the user's goal is fully completed. "
        "Never stop at planning. Always act."
    )
    
    active_prompt = system_prompt if system_prompt else default_prompt

    messages = [
        {
            "role": "system", 
            "content": active_prompt
        },
        {"role": "user", "content": f"My goal is: {goal}"}
    ]

    for step in range(max_steps):
        print(f"[Loop] Step {step+1}/{max_steps}")
        
        # 1. Extract DOM state
        dom_data = await extract_dom_state(session_id)
        
        # 2. Save Snapshot
        snapshot_id = await save_snapshot(session_id, dom_data)
        
        # 3. Add DOM context to messages (minified for token saving)
        # We only keep the last DOM state to avoid context bloating
        dom_context = f"Current DOM State (Actionable elements):\n{json.dumps(dom_data.get('elements', [])[:50])}" # Limit to 50 for now
        
        # Remove previous DOM states to keep context clean
        messages = [m for m in messages if not (m["role"] == "user" and m["content"].startswith("Current DOM State"))]
        messages.append({"role": "user", "content": dom_context})

        # 4. Get completion from OpenRouter
        try:
            response = await or_client.get_completion(messages, tools=BROWSER_TOOLS, tool_choice="auto")
        except Exception as e:
            print(f"[Loop] OpenRouter Error: {e}")
            return f"Error: {str(e)}"

        msg = response.choices[0].message
        
        # Process tool calls
        if msg.tool_calls:
            # Log and execute
            assistant_msg = {"role": "assistant", "content": msg.content or ""}
            assistant_msg["tool_calls"] = [
                {
                    "id": tc.id,
                    "type": "function",
                    "function": {"name": tc.function.name, "arguments": tc.function.arguments}
                }
                for tc in msg.tool_calls
            ]
            messages.append(assistant_msg)

            for tc in msg.tool_calls:
                fn_name = tc.function.name
                try:
                    fn_args = json.loads(tc.function.arguments or "{}")
                except json.JSONDecodeError:
                    fn_args = {}

                print(f"[Loop] Executing Tool: {fn_name}")
                
                if fn_name in TOOL_COMMAND_MAP:
                    bridge_command, args_fn = TOOL_COMMAND_MAP[fn_name]
                    result = await bridge.execute_command(session_id, bridge_command, args_fn(fn_args))
                    
                    # Log execution
                    await log_execution(session_id, goal, fn_name, fn_args, result, snapshot_id)
                    
                    # Step 5 & 6: Verification
                    print(f"[Loop] Tool Result: {result.get('status')}")
                    
                    # Feed result back with a verification instruction
                    messages.append({
                        "role": "tool",
                        "tool_call_id": tc.id,
                        "name": fn_name,
                        "content": json.dumps(result)
                    })
                    
                    # Add a verification prompt to the next message
                    messages.append({
                        "role": "system",
                        "content": "Action executed. Re-extracting DOM to verify. Compare the new state with your expected outcome. If it failed, try a different approach."
                    })
                else:
                    messages.append({
                        "role": "tool",
                        "tool_call_id": tc.id,
                        "name": fn_name,
                        "content": json.dumps({"status": "error", "message": f"Unknown tool: {fn_name}"})
                    })
            
            # Continue the loop to reassess state
            continue
        
        # If no tool calls and a content is returned, maybe we are done
        if msg.content:
            print(f"[Loop] Agent responded: {msg.content}")
            # If the agent says "Goal completed" or similar, we can stop
            # We'll rely on the agent to stop calling tools when done.
            return msg.content

    return "Reached maximum steps without completion."
