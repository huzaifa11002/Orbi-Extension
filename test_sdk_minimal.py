import asyncio
import os
from openai import AsyncOpenAI
from agents import Agent, Runner, set_default_openai_client, set_default_openai_api
from dotenv import load_dotenv

load_dotenv(override=True)

async def test_minimal_sdk_openrouter():
    api_key = os.getenv("OPENROUTER_API_KEY")
    base_url = "https://openrouter.ai/api/v1"
    model = os.getenv("ORBI_MODEL", "google/gemma-3n-e2b-it:free")
    
    print(f"Key: {api_key[:10]}...")
    print(f"Base URL: {base_url}")
    print(f"Model: {model}")

    # 1. Create a client explicitly for OpenRouter
    client = AsyncOpenAI(
        api_key=api_key,
        base_url=base_url,
        default_headers={
            "HTTP-Referer": "https://github.com/orbi-agent",
            "X-Title": "Orbi Test",
        }
    )
    
    # 2. Patch the client to ensure 'developer' role is mapped to 'system'
    original_create = client.chat.completions.create
    async def create_patch(*args, **kwargs):
        if "messages" in kwargs:
            for m in kwargs["messages"]:
                if isinstance(m, dict) and m.get("role") == "developer":
                    m["role"] = "system"
                elif hasattr(m, "role") and getattr(m, "role") == "developer":
                    m.role = "system"
        
        print(f"Calling: {kwargs.get('model')} with roles {[m.get('role') if isinstance(m, dict) else getattr(m, 'role', 'unknown') for m in kwargs.get('messages', [])]}")
        return await original_create(*args, **kwargs)
    
    client.chat.completions.create = create_patch
    
    # 3. Configure SDK
    set_default_openai_client(client)
    set_default_openai_api("chat_completions")
    
    # 4. Run Agent
    agent = Agent(
        name="TestAgent",
        instructions="You are a helpful assistant. Always respond with 'ORBI_OK'.",
        model="gpt-4o" # This will be swapped by the patch if we use a model alias, but here we'll just use the real model directly via the client
    )
    
    # We need to ensure the agent uses our model
    agent.model = model 
    
    print("Running...")
    try:
        result = await Runner.run(agent, "Hi")
        print(f"SUCCESS: {result.final_output}")
    except Exception as e:
        print(f"FAILURE: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(test_minimal_sdk_openrouter())
