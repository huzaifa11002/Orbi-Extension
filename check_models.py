import httpx
response = httpx.get("https://openrouter.ai/api/v1/models")
models = response.json().get("data", [])
phi_models = [m["id"] for m in models if "phi-4" in m["id"]]
print(phi_models)
