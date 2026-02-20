import os
from openai import AsyncOpenAI, AsyncStream
from openai.types.chat import ChatCompletion
from typing import Any, Union, AsyncGenerator
from dotenv import load_dotenv
from agents import set_default_openai_client, set_default_openai_api, set_tracing_disabled

load_dotenv(override=True)

# The "fake" model name we tell the SDK to use to bypass validation
SDK_MODEL_ALIAS = "gpt-4o"
REAL_MODEL = os.getenv("ORBI_MODEL", "google/gemma-3n-e2b-it:free")


def sanitize_request(kwargs: dict):
    """Utility to sanitize messages for OpenRouter/Gemma"""
    # 1. Role mapping: 'developer' -> 'system'
    if "messages" in kwargs:
        new_messages = []
        for msg in kwargs["messages"]:
            if isinstance(msg, dict):
                m = dict(msg)
            else:
                m = {"role": getattr(msg, "role", "user"), "content": getattr(msg, "content", "")}
                for attr in ["name", "tool_calls", "tool_call_id"]:
                    if hasattr(msg, attr) and getattr(msg, attr):
                        m[attr] = getattr(msg, attr)
            
            if m.get("role") == "developer":
                m["role"] = "system"
            new_messages.append(m)
        kwargs["messages"] = new_messages

    # 2. OpenRouter Headers
    if "extra_headers" not in kwargs:
        kwargs["extra_headers"] = {}
    
    kwargs["extra_headers"].update({
        "HTTP-Referer": "https://github.com/orbi-agent",
        "X-Title": "Orbi Browser Agent",
    })

class OpenRouterClient:
    def __init__(self):
        self.api_key = os.getenv("OPENROUTER_API_KEY")
        self.base_url = "https://openrouter.ai/api/v1"
        self.model = REAL_MODEL
        self.max_tokens = int(os.getenv("ORBI_MAX_TOKENS", 4096))
        self._client: AsyncOpenAI | None = None

    def _get_client(self) -> AsyncOpenAI:
        if self._client is None:
            # Refresh from env in case it was set late
            if not self.api_key:
                self.api_key = os.getenv("OPENROUTER_API_KEY")
            
            if not self.api_key:
                raise ValueError("OPENROUTER_API_KEY is not set.")
            
            print(f"[Orbi] Initializing OpenRouter client with key starting with: {self.api_key[:10]}...")
            self._client = AsyncOpenAI(
                api_key=self.api_key,
                base_url=self.base_url,
            )
        return self._client

    async def get_completion(self, messages, tools=None, tool_choice=None, model=None, max_tokens=None):
        params = {
            "model": model if model else self.model,
            "messages": messages,
            "max_tokens": max_tokens if max_tokens else self.max_tokens,
        }
        if tools:
            params["tools"] = tools
        if tool_choice:
            params["tool_choice"] = tool_choice

        sanitize_request(params)
        
        try:
            return await self._get_client().chat.completions.create(**params)
        except Exception as e:
            print(f"OpenRouter Error: {e}")
            raise

client = OpenRouterClient()

def configure_sdk():
    """Points the Agents SDK at OpenRouter using a patched client."""
    api_key = os.getenv("OPENROUTER_API_KEY")
    if not api_key:
        print("[Orbi] ERROR: OPENROUTER_API_KEY is not set.")
        raise ValueError("OPENROUTER_API_KEY is not set.")

    # Force environment variables for the SDK's internal use
    os.environ["OPENAI_API_KEY"] = api_key
    os.environ["OPENAI_BASE_URL"] = "https://openrouter.ai/api/v1"

    chat_client = AsyncOpenAI(
        api_key=api_key,
        base_url="https://openrouter.ai/api/v1",
    )
    
    original_create = chat_client.chat.completions.create

    async def create_wrapper(*args, **kwargs) -> Union[ChatCompletion, AsyncStream[ChatCompletion], AsyncGenerator[ChatCompletion, None]]:
        # Handle Model Aliasing
        if kwargs.get("model") == SDK_MODEL_ALIAS:
            kwargs["model"] = REAL_MODEL
            if "max_tokens" not in kwargs:
                kwargs["max_tokens"] = int(os.getenv("ORBI_MAX_TOKENS", 4096))
        
        # Sanitize everything
        sanitize_request(kwargs)

        print(f"[Orbi SDK Trace] model={kwargs.get('model')} roles={[m.get('role') for m in kwargs.get('messages', [])]}")
        return await original_create(*args, **kwargs)

    chat_client.chat.completions.create = create_wrapper
    set_default_openai_client(chat_client)
    set_default_openai_api("chat_completions")
    set_tracing_disabled(True) # Prevents SDK from sending traces to OpenAI

    print(f"[Orbi] Agents SDK configured → OpenRouter (Real: {REAL_MODEL}, Alias: {SDK_MODEL_ALIAS})")
