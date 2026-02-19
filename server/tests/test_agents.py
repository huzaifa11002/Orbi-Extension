"""
Agent System Tests
Tests the Task Planner and Orchestrator logic independently of the LLM
by mocking the Runner and Agent SDK calls.
"""
import pytest
from unittest.mock import AsyncMock, patch, MagicMock


async def test_task_planner_decomposes_request():
    """
    Verifies the Task Planner correctly calls Runner.run and persists TODOs.
    We mock Runner.run to return a structured plan without calling the LLM.
    """
    from server.orbi_agents.planner import create_plan, TaskPlan

    mock_plan = TaskPlan(steps=["Step 1: Open Google", "Step 2: Search for cats"])
    mock_result = MagicMock()
    mock_result.final_output = mock_plan

    with patch("server.orbi_agents.planner.Runner.run", new_callable=AsyncMock) as mock_run:
        mock_run.return_value = mock_result

        steps, todo_ids = await create_plan("planner-session", "Search for cats on Google")

        assert len(steps) == 2
        assert steps[0] == "Step 1: Open Google"
        assert steps[1] == "Step 2: Search for cats"
        assert len(todo_ids) == 2
        mock_run.assert_called_once()


async def test_orchestrator_executes_steps_sequentially():
    """
    Verifies the Orchestrator creates a plan and executes each step in
    order, updating TODO status at each stage.
    """
    from server.orbi_agents.orchestrator import orchestrator

    mock_steps = ["Open site", "Click button"]
    mock_ids = ["id-1", "id-2"]

    mock_agent_result = MagicMock()
    mock_agent_result.final_output = "Done"

    with patch("server.orbi_agents.orchestrator.create_plan", new_callable=AsyncMock) as mock_plan:
        mock_plan.return_value = (mock_steps, mock_ids)

        with patch("server.orbi_agents.orchestrator.Runner.run", new_callable=AsyncMock) as mock_run:
            mock_run.return_value = mock_agent_result

            with patch("server.orbi_agents.orchestrator.update_todo_status", new_callable=AsyncMock) as mock_update:
                result = await orchestrator.handle_request("Do my task", "orch-session")

    # Plan was called with the correct args
    mock_plan.assert_called_once_with("orch-session", "Do my task")

    # Agent ran for each step
    assert mock_run.call_count == 2

    # Status was updated: in_progress + completed for each step = 4 calls
    assert mock_update.call_count == 4

    # Result structure is correct
    assert result["todos"] == mock_steps
    assert len(result["actions"]) == 2
    assert "Task completed" in result["result"]


async def test_orchestrator_handles_step_failure():
    """
    Verifies the Orchestrator stops executing after a step fails and
    marks its TODO as 'failed'.
    """
    from server.orbi_agents.orchestrator import orchestrator

    mock_steps = ["Step 1", "Step 2 (never runs)"]
    mock_ids = ["id-1", "id-2"]

    with patch("server.orbi_agents.orchestrator.create_plan", new_callable=AsyncMock) as mock_plan:
        mock_plan.return_value = (mock_steps, mock_ids)

        with patch("server.orbi_agents.orchestrator.Runner.run", new_callable=AsyncMock) as mock_run:
            mock_run.side_effect = Exception("Browser not reachable")

            with patch("server.orbi_agents.orchestrator.update_todo_status", new_callable=AsyncMock) as mock_update:
                result = await orchestrator.handle_request("Failing task", "fail-session")

    # Only ran once before stopping
    assert mock_run.call_count == 1

    # Status calls: in_progress for step 1, then failed for step 1 = 2 calls total
    status_calls = [call.args[1] for call in mock_update.call_args_list]
    assert "in_progress" in status_calls
    assert "failed" in status_calls

    # Step 2 never ran
    assert mock_run.call_count == 1

    # The final result reflects the failure
    assert "failed" in result["result"].lower() or "error" in result["actions"][0].lower()
