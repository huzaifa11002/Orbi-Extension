from pydantic import BaseModel
from typing import List, Optional
from datetime import datetime
import uuid

class Session(BaseModel):
    id: str
    created_at: datetime

class SubagentCreate(BaseModel):
    name: str
    description: str
    system_prompt: str

class Subagent(BaseModel):
    id: str
    name: str
    description: str
    system_prompt: str
    created_at: datetime

class Todo(BaseModel):
    id: str
    session_id: str
    description: str
    status: str
    created_at: datetime

class ChatRequest(BaseModel):
    message: str
    session_id: str
    active_subagent: Optional[str] = None

class ChatResponse(BaseModel):
    todos: List[Todo]
    actions: List[str]
    result: Optional[str] = None

class BrowserCommand(BaseModel):
    command: str
    params: dict
    session_id: str

class BrowserResult(BaseModel):
    session_id: str
    result: dict
    status: Optional[str] = None

