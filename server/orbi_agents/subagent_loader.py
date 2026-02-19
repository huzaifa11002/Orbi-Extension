from server.database import fetch_all
from server.models import Subagent
from typing import List, Optional

async def load_subagent_by_id(subagent_id: str) -> Optional[dict]:
    """Loads a subagent configuration from the database by ID"""
    from server.database import fetch_one
    row = await fetch_one("SELECT * FROM subagents WHERE id = ?", (subagent_id,))
    if row:
        return dict(row)
    return None

async def list_subagents() -> List[dict]:
    """Lists all available subagents"""
    rows = await fetch_all("SELECT * FROM subagents ORDER BY created_at DESC")
    return [dict(row) for row in rows]

def get_subagent_prompt(description: str) -> str:
    """Generates a system prompt for a subagent"""
    return f"You are a specialized subagent for: {description}"
