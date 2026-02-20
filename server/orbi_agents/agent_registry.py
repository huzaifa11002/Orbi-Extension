import json
from typing import List, Optional, Dict, Any
from server.database import fetch_all
from server.services.openrouter_client import client as or_client
from server.model_router import model_router

async def get_all_subagents() -> List[Dict[str, Any]]:
    """Retrieves all registered sub-agents from the database."""
    rows = await fetch_all("SELECT id, name, description, system_prompt FROM subagents")
    return [dict(row) for row in rows]

async def select_best_agent(goal: str) -> Optional[Dict[str, Any]]:
    """
    Uses LLM classification to select the best specialized sub-agent for a given goal.
    Returns None if no specialized agent is a good match.
    """
    subagents = await get_all_subagents()
    if not subagents:
        return None

    # Prepare the agent descriptions for the classifier
    agent_list_str = "\n".join([
        f"- ID: {sa['id']}\n  Name: {sa['name']}\n  Description: {sa['description']}"
        for sa in subagents
    ])

    messages = [
        {
            "role": "system",
            "content": (
                "You are an agent classifier. Your job is to select the most relevant specialized sub-agent for the user's goal.\n\n"
                "Available Agents:\n"
                f"{agent_list_str}\n\n"
                "Rules:\n"
                "1. If a specialized agent relates even broadly to the task (e.g., an Email Agent for any email, Gmail, or inbox task), return ONLY its ID.\n"
                "2. If NO specialized agent is even remotely relevant, return ONLY 'NONE'.\n"
                "3. Your response MUST be ONLY the exact Agent ID string or 'NONE'. No prose, no formatting, no ID: prefix."
            )
        },
        {"role": "user", "content": f"Analyze this goal: {goal}"}
    ]

    try:
        classifier_model = model_router.get_model("planner")
        response = await or_client.get_completion(messages, model=classifier_model)
        raw_choice = response.choices[0].message.content.strip()
        print(f"[AgentRegistry] Raw Classifier Response: '{raw_choice}'")
        
        # Clean up choice in case models add ID: or formatting
        choice = raw_choice.split()[-1].strip("'\"")

        if choice == "NONE":
            return None

        # Robust Matching: 
        # 1. Exact ID
        # 2. Substring ID (for partial UUIDs)
        # 3. Exact Name (case-insensitive)
        for sa in subagents:
            sa_id = sa['id'].lower()
            sa_name = sa['name'].lower()
            clean_choice = choice.lower()
            
            if sa_id == clean_choice:
                return sa
            if clean_choice in sa_id and len(clean_choice) > 8:
                return sa
            if sa_name == clean_choice:
                return sa
        
        return None
    except Exception as e:
        print(f"[AgentRegistry] Error: {e}")
        return None
