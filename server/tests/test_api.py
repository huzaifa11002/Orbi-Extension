"""
API Integration Tests
Tests the FastAPI endpoints using a mocked orchestrator so no real
LLM calls are made.
"""
import pytest
from unittest.mock import AsyncMock, patch
from httpx import AsyncClient, ASGITransport
from server.main import app


@pytest.fixture
async def client():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
        yield c


async def test_root_endpoint(client):
    response = await client.get("/")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "message": "Orbi API is running"}


async def test_subagent_creation(client):
    payload = {"name": "TestAgent", "description": "A test subagent that does research."}
    response = await client.post("/subagents/create", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "created"
    assert "id" in data


async def test_subagent_listing(client):
    # First create one
    await client.post("/subagents/create", json={"name": "ListedAgent", "description": "For listing test."})
    # Then list
    response = await client.get("/subagents/list")
    assert response.status_code == 200
    agents = response.json()
    assert isinstance(agents, list)
    assert any(a["name"] == "ListedAgent" for a in agents)


async def test_browser_command_polling_idle(client):
    """Browser command endpoint should return idle immediately if there are no queued commands."""
    response = await client.get("/browser/command", params={"timeout": 0.1})
    assert response.status_code == 200
    assert response.json() == {"status": "idle"}


async def test_chat_endpoint_mocked(client):
    """Tests the /chat endpoint with a fully mocked orchestrator."""
    mock_result = {
        "todos": ["Open Google"],
        "actions": ["Navigated to google.com"],
        "result": "Task completed successfully"
    }
    with patch("server.main.orchestrator.handle_request", new_callable=AsyncMock) as mock_handle:
        mock_handle.return_value = mock_result
        payload = {
            "session_id": "test-session-123",
            "message": "Open google.com"
        }
        response = await client.post("/chat", json=payload)
        assert response.status_code == 200
        data = response.json()
        assert data["result"] == "Task completed successfully"
        assert "actions" in data
        mock_handle.assert_called_once_with(
            message="Open google.com",
            session_id="test-session-123",
            active_subagent_id=None
        )
