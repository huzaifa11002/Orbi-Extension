from agents import Agent, ModelSettings
from server.tools.browser_tools import open_url, click_element, type_text, scroll_page, extract_dom, screenshot_page
from server.services.openrouter_client import client as or_client, SDK_MODEL_ALIAS
from server.context import OrbiContext

# Define the General Browser Agent
instructions = """
You are the General Browser Agent for Orbi.
Your job is to execute browser-based tasks.

Capabilities:
- Open URLs
- Click elements
- Type text
- Scroll pages
- Extract DOM structure
- Take screenshots

Rules:
- Always use tools to interact with the browser.
- Report results clearly and concisely.
- If you encounter an error (e.g., element not found), try to solve it (e.g., by extracting DOM again) or report it.
"""

general_agent = Agent[OrbiContext](
    name="GeneralAgent",
    instructions=instructions,
    model=SDK_MODEL_ALIAS,  # Bypasses SDK verification; swapped at runtime
    model_settings=ModelSettings(max_tokens=or_client.max_tokens),
    tools=[
        open_url,
        click_element,
        type_text,
        scroll_page,
        extract_dom,
        screenshot_page
    ]
)
