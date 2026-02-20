import os
from dotenv import load_dotenv

load_dotenv()
k = os.getenv('OPENROUTER_API_KEY')
if k:
    print(f"LEN: {len(k)}")
    # Only show first and last 4 to be safe but check for characters
    print(f"START: {k[:10]}")
    print(f"END: {k[-10:]}")
    print(f"REPR: {repr(k)}")
else:
    print("NOT FOUND")
