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
        
        print(f"[Bridge] Outgoing Command: {command} (ID: {command_id[:10]}...)")
        
        # Put command in queue for the extension to poll or server to push
        await self.pending_commands.put(payload)
        
        # Wait for result
        timeout = 30
        start_time = asyncio.get_event_loop().time()
        
        while asyncio.get_event_loop().time() - start_time < timeout:
            if command_id in self.results:
                res = self.results.pop(command_id)
                print(f"[Bridge] Incoming Result for {command}: {res.get('status')}")
                return res
            await asyncio.sleep(0.5)
            
        print(f"[Bridge] Command Timeout: {command}")
        return {"status": "error", "message": "Command timeout"}

    def set_result(self, command_id: str, result: Dict[str, Any]):
        print(f"[Bridge] Setting Result for ID: {command_id[:10]}...")
        self.results[command_id] = result


# Global bridge instance
bridge = BrowserBridge()

@function_tool
async def read_page(ctx: RunContextWrapper[OrbiContext]):
    """Reads the current page URL, title, and all actionable elements. 
    Always do this first to see what is on the screen."""
    print(f"[Orbi] Agent requested page state...")
    result = await bridge.execute_command(ctx.context.session_id, "EXTRACT_DOM", {})
    if result.get("status") == "success":
        data = result.get("data", {})
        # Return a summarized version for the LLM context
        return f"Current URL: {data.get('page', {}).get('url')}\nElements: {data.get('elements', [])[:100]}"
    return f"Error reading page: {result.get('detail')}"

@function_tool
async def click_element(ctx: RunContextWrapper[OrbiContext], selector: str = None, xpath: str = None, description: str = "element"):
    """Clicks an element by CSS selector or XPath. Provide a description of what you are clicking."""
    print(f"[Orbi] Agent clicking: {description}")
    result = await bridge.execute_command(ctx.context.session_id, "CLICK_ELEMENT", {"selector": selector, "xpath": xpath})
    return f"Clicked {description}: {result.get('status')}"

@function_tool
async def type_text(ctx: RunContextWrapper[OrbiContext], selector: str = None, xpath: str = None, text: str = "", description: str = "field"):
    """Types text into an input field. Provide a description of the field."""
    print(f"[Orbi] Agent typing into {description}")
    result = await bridge.execute_command(ctx.context.session_id, "TYPE_TEXT", {"selector": selector, "xpath": xpath, "text": text})
    return f"Typed into {description}: {result.get('status')}"

@function_tool
async def navigate_to(ctx: RunContextWrapper[OrbiContext], url: str):
    """Navigates the browser to a new URL."""
    print(f"[Orbi] Agent navigating to: {url}")
    result = await bridge.execute_command(ctx.context.session_id, "OPEN_URL", {"url": url})
    return f"Navigation to {url}: {result.get('status')}"

@function_tool
async def scroll_page(ctx: RunContextWrapper[OrbiContext], direction: str = "down", amount: int = 300):
    """Scrolls the page up or down."""
    result = await bridge.execute_command(ctx.context.session_id, "SCROLL", {"direction": direction, "amount": amount})
    return f"Scrolled {direction}: {result.get('status')}"

@function_tool
async def press_key(ctx: RunContextWrapper[OrbiContext], key: str = "Enter", description: str = "submit"):
    """Presses a specific key (default: Enter). Use this to submit forms after typing."""
    print(f"[Orbi] Agent pressing key: {key} for {description}")
    result = await bridge.execute_command(ctx.context.session_id, "PRESS_KEY", {"key": key})
    return f"Pressed {key} for {description}: {result.get('status')}"



# Tools are used directly by agents via function_tool decorators.



