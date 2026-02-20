import os
from typing import List, Dict, Any, Optional

class ModelRouter:
    """
    Handles model selection and fallback priority for OpenRouter.
    Priority:
    1. Executor: google/gemini-2.0-flash-exp:free
    2. Planner: meta-llama/llama-3.1-8b-instruct:free
    3. Fallback: microsoft/phi-4 (or similar stable free)
    4. Heavy: anthropic/claude-3.5-sonnet (ONLY if enabled/failed)
    """
    
    # Updated to valid OpenRouter free IDs
    EXECUTOR_MODEL = os.getenv("ORBI_MODEL", "google/gemini-2.0-flash-001")
    PLANNER_MODEL = os.getenv("ORBI_MODEL", "google/gemini-2.0-flash-001")
    
    FALLBACK_MODELS = [
        "google/gemini-2.0-flash-001",
        "google/gemini-2.0-flash-lite-001",
        "mistralai/mistral-7b-instruct:free",
        "microsoft/phi-4"
    ]

    HEAVY_MODEL = "anthropic/claude-3.5-sonnet"

    def __init__(self):
        self.error_counts = {} # model_id -> count

    def get_model(self, role: str, use_heavy: bool = False) -> str:
        if use_heavy:
            return self.HEAVY_MODEL
        
        if role == "executor":
            return self.EXECUTOR_MODEL
        if role == "planner":
            return self.PLANNER_MODEL
        
        return self.EXECUTOR_MODEL

    def get_fallback(self, failed_model: str) -> Optional[str]:
        """Returns the next model in the priority list if one fails."""
        try:
            current_index = self.FALLBACK_MODELS.index(failed_model)
            if current_index + 1 < len(self.FALLBACK_MODELS):
                return self.FALLBACK_MODELS[current_index + 1]
        except ValueError:
            return self.FALLBACK_MODELS[0]
        return None

model_router = ModelRouter()
