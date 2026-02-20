import asyncio
from agents import Agent, Runner
from server.services.openrouter_client import configure_sdk, SDK_MODEL_ALIAS

async def test_sdk_integration():
    print("Configuring SDK...")
    configure_sdk()
    
    agent = Agent(
        name="TestAgent",
        instructions="Say hello.",
        model=SDK_MODEL_ALIAS
    )
    
    print("Running agent...")
    try:
        result = await Runner.run(agent, "Hello")
        print(f"Result: {result.final_output}")
    except Exception as e:
        print(f"SDK Error: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(test_sdk_integration())
