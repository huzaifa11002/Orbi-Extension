import os
import httpx
from dotenv import load_dotenv

load_dotenv()

def test_key():
    api_key = os.getenv("OPENROUTER_API_KEY")
    if not api_key:
        print("Error: OPENROUTER_API_KEY not found in .env")
        return

    print(f"Testing key: {api_key[:10]}...")
    
    response = httpx.get(
        "https://openrouter.ai/api/v1/models",
        headers={
            "Authorization": f"Bearer {api_key}",
            "HTTP-Referer": "https://github.com/orbi-agent",
            "X-Title": "Orbi Test Script"
        }
    )
    
    print(f"Status: {response.status_code}")
    if response.status_code == 200:
        print("Success: API Key is likely valid.")
    else:
        print(f"Response: {response.text}")

if __name__ == "__main__":
    test_key()
