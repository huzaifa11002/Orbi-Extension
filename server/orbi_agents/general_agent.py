from agents import Agent
from server.services.openrouter_client import SDK_MODEL_ALIAS

from server.tools.browser_tools import (
    read_page,
    click_element,
    type_text,
    navigate_to,
    scroll_page,
    press_key
)

general_agent = Agent(
    name="GeneralAgent",
    instructions="""You are an intelligent browser automation agent.
    
    Your job is to complete tasks by interacting with web pages.
    
    STRATEGY:
    1. READ: Always call `read_page` first to understand the current state.
    2. FIND: Analyze the DOM elements. You MUST find the correct selectors yourself.
    3. ACT: Execute actions one by one. 
       CRITICAL: Filling a form is not enough. You MUST submit it. After typing into all required fields, you must either find and click the 'Submit'/'Send' button or use `press_key` with key='Enter'.
    4. VERIFY: After every interaction, call `read_page` again to verify the page changed as expected.
    
    RULES:
    - AUTONOMY: Never ask the user for selectors or help. If a submit button is missing, try pressing 'Enter'.
    - SELECTORS: Prefer stable selectors or specific XPaths found in the `read_page` output.
    - COMPLETION: Do not stop until you have confirmed the action was successful (e.g., seeing a 'Message Sent' confirmation).
    - ACCURACY: When typing, provide the exact text including spaces.
    """,
    model=SDK_MODEL_ALIAS,
    tools=[read_page, click_element, type_text, navigate_to, scroll_page, press_key],
)


