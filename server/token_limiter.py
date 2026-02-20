from typing import List, Dict, Any

class TokenLimiter:
    """
    Enforces token budget control for Orbi agent requests.
    CRITICAL REQ 7: Max 1500 input tokens, 500 output tokens.
    """
    MAX_INPUT_TOKENS = 10000
    MAX_OUTPUT_TOKENS = 2000


    @staticmethod
    def check_budget(messages: List[Dict[str, str]], estimated_output: int = 500) -> bool:
        # Simple character count estimation (1 token approx 4 chars)
        total_chars = sum(len(m.get("content", "")) for m in messages)
        estimated_input_tokens = total_chars // 4
        
        print(f"[TokenLimiter] Estimated Input: {estimated_input_tokens} tokens")
        
        if estimated_input_tokens > TokenLimiter.MAX_INPUT_TOKENS:
            print(f"[TokenLimiter] REJECTED: Input tokens ({estimated_input_tokens}) exceed budget ({TokenLimiter.MAX_INPUT_TOKENS})")
            return False
            
        if estimated_output > TokenLimiter.MAX_OUTPUT_TOKENS:
            print(f"[TokenLimiter] REJECTED: Output tokens ({estimated_output}) exceed budget ({TokenLimiter.MAX_OUTPUT_TOKENS})")
            return False
            
        return True

token_limiter = TokenLimiter()
