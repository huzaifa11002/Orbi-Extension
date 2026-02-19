from dataclasses import dataclass, field
from typing import Optional, List

@dataclass
class OrbiContext:
    session_id: str
    user_message: Optional[str] = None
    active_subagent_id: Optional[str] = None
    # We can add more fields like user preferences, current page info, etc.
    current_url: Optional[str] = None
