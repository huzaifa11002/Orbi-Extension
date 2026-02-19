from agents import Agent, Runner, RunConfig
from server.orbi_agents.planner import create_plan
from server.orbi_agents.subagent_loader import load_subagent_by_id
from server.orbi_agents.general_agent import general_agent
from server.services.openrouter_client import client as or_client
from server.tools.todo_tools import update_todo_status, get_todos
from server.context import OrbiContext
from typing import Optional

class Orchestrator:
    def __init__(self):
        self.model = or_client.model
        
        self.instructions = """
        You are the Orbi Orchestrator.
        Your job is to coordinate browser task execution.
        
        Workflow:
        1. Decompose the request into steps (done via TaskPlanner tool or internal call).
        2. Execute each step using the General Agent or a specialized Subagent.
        3. Update the state of the task list.
        
        You have direct control over the agents and will manage the sequential progression of the task.
        """
        
        # In a more advanced SDK pattern, the Orchestrator itself would be an Agent
        # and it would use GeneralAgent and Subagents as TOOLS (handoffs or as_tool).
        # For this implementation, we'll use it as a manager class for better control over the SQLite state.
        
    async def handle_request(self, message: str, session_id: str, active_subagent_id: Optional[str] = None):
        ctx = OrbiContext(
            session_id=session_id, 
            user_message=message, 
            active_subagent_id=active_subagent_id
        )
        
        # 1. Plan (Internal call for now, could be an agent too)
        steps, todo_ids = await create_plan(session_id, message)
        
        # 2. Sequential Execution
        results = []
        for i, step in enumerate(steps):
            # Update status to in_progress
            await update_todo_status(todo_ids[i], "in_progress")
            
            # Decide which agent to use
            # (In a production system, we might have another agent decide this)
            current_agent = general_agent
            
            # If subagent is active, we could use it here. 
            # For simplicity, we use the general agent which is already equipped with all tools.
            
            try:
                result = await Runner.run(
                    current_agent,
                    input=f"Current step: {step}. Context: {message}",
                    context=ctx,
                    run_config=RunConfig(
                        workflow_name=f"Executing: {step}"
                    )
                )
                
                results.append(str(result.final_output))
                await update_todo_status(todo_ids[i], "completed")
            except Exception as e:
                print(f"Execution Error: {str(e)}")
                results.append(f"Error: {str(e)}")
                await update_todo_status(todo_ids[i], "failed")
                break # Stop if a step fails
            
        return {
            "todos": steps,
            "actions": results,
            "result": "Task completed successfully" if all("error" not in r.lower() for r in results) else "Some steps failed"
        }

# Global Orchestrator instance
orchestrator = Orchestrator()
