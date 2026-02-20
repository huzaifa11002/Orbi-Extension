import asyncio
from typing import Dict, Any, Optional
from agents import RunContextWrapper, function_tool
from server.context import OrbiContext

# This bridge will store pending commands and wait for results from the extension
class BrowserBridge:
    def __init__(self):
        self.pending_commands = asyncio.Queue()
        self.results = {}
        self.lock = asyncio.Lock()

    async def execute_command(self, session_id: str, command: str, params: Dict[str, Any]) -> Dict[str, Any]:

        command_id = f"{session_id}_{command}_{asyncio.get_event_loop().time()}"
        payload = {
            "id": command_id,
            "session_id": session_id,
            "command": command,
            "params": params
        }
        
        # Put command in queue for the extension to poll or server to push
        await self.pending_commands.put(payload)
        
        # Wait for result (in a production system, we'd use a more robust pub/sub or websocket)
        timeout = 30
        start_time = asyncio.get_event_loop().time()
        
        while asyncio.get_event_loop().time() - start_time < timeout:
            if command_id in self.results:
                return self.results.pop(command_id)
            await asyncio.sleep(0.5)
            
        return {"status": "error", "message": "Command timeout"}

    def set_result(self, command_id: str, result: Dict[str, Any]):
        self.results[command_id] = result

# Global bridge instance
bridge = BrowserBridge()

@function_tool
async def open_url_tool(ctx: RunContextWrapper[OrbiContext], url: str):
    """Opens a URL in the browser tab. Use this to navigate to a specific website."""
    return await bridge.execute_command(ctx.context.session_id, "OPEN_URL", {"url": url})

@function_tool
async def extract_dom_tool(ctx: RunContextWrapper[OrbiContext]):
    """Extracts a structured JSON representation of the current page DOM. 
    Always use this before clicking or typing to identify elements."""
    return await bridge.execute_command(ctx.context.session_id, "EXTRACT_DOM", {})

@function_tool
async def click_element_tool(ctx: RunContextWrapper[OrbiContext], selector: str):
    """Clicks an element on the page using its CSS selector or XPath."""
    return await bridge.execute_command(ctx.context.session_id, "CLICK_ELEMENT", {"selector": selector})

@function_tool
async def type_text_tool(ctx: RunContextWrapper[OrbiContext], selector: str, text: str):
    """Types text into an input field identified by its CSS selector or XPath."""
    return await bridge.execute_command(ctx.context.session_id, "TYPE_TEXT", {"selector": selector, "text": text})

@function_tool
async def scroll_tool(ctx: RunContextWrapper[OrbiContext], direction: str, amount: int = 300):
    """Scrolls the page in a specified direction ('up' or 'down') by a certain pixel amount."""
    return await bridge.execute_command(ctx.context.session_id, "SCROLL", {"direction": direction, "amount": amount})

# ── Tool definitions for direct LLM function-calling ─────────────────────────
BROWSER_TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "open_url_tool",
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
            "name": "click_element_tool",
            "description": "Clicks an element on the page by CSS selector.",
            "parameters": {
                "type": "object",
                "properties": {
                    "selector": {"type": "string", "description": "CSS selector"}
                },
                "required": ["selector"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "type_text_tool",
            "description": "Types text into an input field.",
            "parameters": {
                "type": "object",
                "properties": {
                    "text":     {"type": "string"},
                    "selector": {"type": "string"}
                },
                "required": ["text", "selector"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "scroll_tool",
            "description": "Scrolls the page.",
            "parameters": {
                "type": "object",
                "properties": {
                    "direction": {"type": "string", "enum": ["up", "down"]},
                    "amount": {"type": "integer"}
                },
                "required": ["direction"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "extract_dom_tool",
            "description": "Extracts the current page DOM to find elements.",
            "parameters": {"type": "object", "properties": {}}
        }
    },
]

TOOL_COMMAND_MAP = {
    "open_url_tool":    ("OPEN_URL",   lambda p: p),
    "click_element_tool": ("CLICK_ELEMENT", lambda p: p),
    "type_text_tool":   ("TYPE_TEXT",  lambda p: p),
    "scroll_tool":      ("SCROLL",     lambda p: p),
    "extract_dom_tool": ("EXTRACT_DOM", lambda p: {}),
}

