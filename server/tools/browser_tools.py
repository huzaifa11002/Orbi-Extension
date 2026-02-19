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
async def open_url(ctx: RunContextWrapper[OrbiContext], url: str):
    """Opens a URL in the browser. Use this tool when you need to navigate to a new page."""
    return await bridge.execute_command(ctx.context.session_id, "open_url", {"url": url})

@function_tool
async def click_element(ctx: RunContextWrapper[OrbiContext], selector: str):
    """Clicks an element specified by CSS selector. Use this to interact with buttons, links, etc."""
    return await bridge.execute_command(ctx.context.session_id, "click_element", {"selector": selector})

@function_tool
async def type_text(ctx: RunContextWrapper[OrbiContext], selector: str, text: str):
    """Types text into an element found by selector. Use this for input fields."""
    return await bridge.execute_command(ctx.context.session_id, "type_text", {"selector": selector, "text": text})

@function_tool
async def scroll_page(ctx: RunContextWrapper[OrbiContext], direction: str, amount: int):
    """Scrolls the page. direction can be 'up' or 'down'."""
    return await bridge.execute_command(ctx.context.session_id, "scroll_page", {"direction": direction, "amount": amount})

@function_tool
async def extract_dom(ctx: RunContextWrapper[OrbiContext]):
    """Extracts the DOM structure of the current page. Use this to understand the page content and find selectors."""
    return await bridge.execute_command(ctx.context.session_id, "extract_dom", {})

@function_tool
async def screenshot_page(ctx: RunContextWrapper[OrbiContext]):
    """Takes a screenshot of the current page. Use this for visual verification."""
    return await bridge.execute_command(ctx.context.session_id, "screenshot_page", {})

