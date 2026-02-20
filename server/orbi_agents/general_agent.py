from agents import Agent, ModelSettings
from server.tools.browser_tools import open_url, click_element, type_text, scroll_to_element, focus_element, extract_dom, screenshot_page
from server.services.openrouter_client import client as or_client, SDK_MODEL_ALIAS
from server.context import OrbiContext

# Define the General Browser Agent
instructions = """
You are the Orbi General Browser Agent.
Your goal is to complete the assigned browser task step by step.

Core Loop:
1. Extract DOM: Always start by extracting the DOM to see the page state and find elements.
2. Analyze: Identify the best element and its selector/XPath.
3. Act: Use a tool (click, type, scroll, etc.) to interact.
4. Verify: Extract DOM or take a screenshot to confirm the action worked.

Rules:
- Prefer specific selectors (#id, name) over generic XPaths if possible.
- If an action fails, analyze the error and the DOM again before retrying.
- Be precise and avoid unnecessary actions.
"""

general_agent = Agent[OrbiContext](
    name="GeneralAgent",
    instructions=instructions,
    model=SDK_MODEL_ALIAS,
    model_settings=ModelSettings(max_tokens=or_client.max_tokens),
    tools=[
        open_url,
        click_element,
        type_text,
        scroll_to_element,
        focus_element,
        extract_dom,
        screenshot_page
    ]
)
