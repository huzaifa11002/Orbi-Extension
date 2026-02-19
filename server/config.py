import os
from pydantic_settings import BaseSettings
from dotenv import load_dotenv

load_dotenv()

class Settings(BaseSettings):
    openrouter_api_key: str = os.getenv("OPENROUTER_API_KEY")
    database_path: str = os.getenv("DATABASE_PATH", "server/storage/orbi.db")
    model: str = os.getenv("ORBI_MODEL", "google/gemma-3n-e2b-it:free")
    max_tokens: int = int(os.getenv("ORBI_MAX_TOKENS", 4096))
    server_port: int = int(os.getenv("SERVER_PORT", 8000))


settings = Settings()
