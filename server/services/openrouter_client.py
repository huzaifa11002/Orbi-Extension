import os
from openai import AsyncOpenAI, AsyncStream
from openai.types.chat import ChatCompletion
from typing import Any, Union, AsyncGenerator
from dotenv import load_dotenv
from agents import set_default_openai_client, set_default_openai_api

load_dotenv()

# The "fake" model name we tell the SDK to use to bypass validation
SDK_MODEL_ALIAS = "gpt-4o"
REAL_MODEL = os.getenv("ORBI_MODEL", "google/gemma-3n-e2b-it:free")


class OpenRouterClient:
    def __init__(self):
        self.api_key = os.getenv("OPENROUTER_API_KEY")
        self.base_url = "https://openrouter.ai/api/v1"
        self.model = REAL_MODEL
        self.max_tokens = int(os.getenv("ORBI_MAX_TOKENS", 4096))
        self._client: AsyncOpenAI | None = None

    def _get_client(self) -> AsyncOpenAI:
        if self._client is None:
            if not self.api_key:
                raise ValueError("OPENROUTER_API_KEY is not set.")
            self._client = AsyncOpenAI(
                api_key=self.api_key,
                base_url=self.base_url,
                default_headers={
                    "HTTP-Referer": "https://github.com/orbi-agent",
                    "X-Title": "Orbi Browser Agent",
                },
            )
        return self._client

    async def get_completion(self, messages, tools=None, tool_choice=None):
        params = {
            "model": self.model,
            "messages": messages,
            "max_tokens": self.max_tokens,
        }
        if tools:
            params["tools"] = tools
        if tool_choice:
            params["tool_choice"] = tool_choice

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
        raise ValueError("OPENROUTER_API_KEY is not set.")

    # Create standard client
    chat_client = AsyncOpenAI(
        api_key=api_key,
        base_url="https://openrouter.ai/api/v1",
        default_headers={
            "HTTP-Referer": "https://github.com/orbi-agent",
            "X-Title": "Orbi Browser Agent",
        },
    )

    # We need to patch the create method on this specific instance
    # But python methods on instances are bound. We need to overwrite the method on the instance itself.
    # Since chat.completions is an instance of AsyncCompletions, we patch that instance.
    
    original_create = chat_client.chat.completions.create

    async def create_wrapper(*args, **kwargs) -> Union[ChatCompletion, AsyncStream[ChatCompletion], AsyncGenerator[ChatCompletion, None]]:
        # Swap model if it matches our alias
        if kwargs.get("model") == SDK_MODEL_ALIAS:
            # Swap model alias
            kwargs["model"] = REAL_MODEL
            
            # Ensure max_tokens is present if not set
            if "max_tokens" not in kwargs:
                kwargs["max_tokens"] = int(os.getenv("ORBI_MAX_TOKENS", 4096))
            
            # Sanitize roles: Gemma/OpenRouter doesn't support 'developer' role, swap to 'system'
            if "messages" in kwargs:
                # Iterate and modify in-place if it's a list of dicts
                for msg in kwargs["messages"]:
                    if isinstance(msg, dict) and msg.get("role") == "developer":
                        msg["role"] = "system"
        
        return await original_create(*args, **kwargs)

    # Monkey-patch the create method on the completions resource instance
    chat_client.chat.completions.create = create_wrapper

    set_default_openai_client(chat_client)
    set_default_openai_api("chat_completions")

    print(f"[Orbi] Agents SDK configured → OpenRouter (Real: {REAL_MODEL}, Alias: {SDK_MODEL_ALIAS})")
