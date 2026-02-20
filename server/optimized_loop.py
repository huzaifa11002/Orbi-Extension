import asyncio
from typing import Optional
from agents import Runner

from server.orbi_agents.general_agent import general_agent
from server.context import OrbiContext

async def run_optimized_loop(session_id: str, goal: str, max_steps: int = 15, system_prompt: Optional[str] = None):
    """
    Autonomous Execution Loop using the OpenAI Agents SDK.
    Replaces the manual stateless loop with native tool calling and state management.
    """
    print(f"[Orbi] Starting autonomous interaction for: {goal}")
    
    # Create the run context
    ctx = OrbiContext(session_id=session_id)
    
    # Use specialized instructions if provided, otherwise general agent
    agent_to_run = general_agent
    if system_prompt:
        from agents import Agent
        agent_to_run = Agent(
            name="SpecializedAssistant",
            instructions=system_prompt,
            model=general_agent.model,
            tools=general_agent.tools
        )

    # Execute the agent loop (Read -> Act -> Verify)
    try:
        result = await Runner.run(
            agent_to_run,
            goal,
            context=ctx,
            max_turns=max_steps
        )
        
        # Log outcome for debugging
        print(f"[Orbi] Task outcome: {result.final_output}")
        return result.final_output
        
    except Exception as e:
        print(f"[Orbi] Error during autonomous run: {e}")
        return f"Error: {str(e)}"

# We keep this for backward compatibility if needed, but the agent now calls tools directly
async def execute_atomic_action(session_id: str, action_data: dict, goal: str, snapshot_id: str):
    # This is now handled by tool functions in browser_tools.py
    pass
