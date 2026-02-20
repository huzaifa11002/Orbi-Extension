import pytest
import pytest_asyncio
from server.database import init_db
import os

# Use an in-memory database for tests
os.environ["DATABASE_PATH"] = ":memory:"

@pytest_asyncio.fixture(autouse=True, loop_scope="function")
async def setup_db():
    """Automatically initialize the DB before each test."""
    from server.database import execute_query
    await init_db()
    # Clear tables to ensure test isolation if not using a fresh in-memory DB
    await execute_query("DELETE FROM todos")
    await execute_query("DELETE FROM subagents")
    await execute_query("DELETE FROM sessions")
    yield
