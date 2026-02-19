import pytest
import pytest_asyncio
from server.database import init_db
import os

# Use an in-memory database for tests
os.environ["DATABASE_PATH"] = ":memory:"

@pytest_asyncio.fixture(autouse=True, loop_scope="function")
async def setup_db():
    """Automatically initialize the DB before each test."""
    await init_db()
    yield
