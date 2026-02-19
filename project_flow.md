```md
# Orbi — OpenRouter Browser Agent with Subagent Orchestration
**Production Architecture & Constitution Report**  
Version: 3.0  
Status: Production Specification  
Compatibility: Antigravity IDE, OpenAI Agents SDK, OpenRouter  

---

# 1. Project Overview

## Project Name
**Orbi**

## Objective
Orbi is a production-grade browser agent system that provides Claude-like browsing capabilities using:

- OpenRouter API
- OpenAI Agents SDK
- Browser Extension
- Planner-Orchestrator-Executor Architecture
- User-defined Subagents
- SQLite session and task storage

Orbi enables:

- Autonomous browser analysis
- Task decomposition
- Tool execution
- User-created specialized subagents
- Persistent memory
- Fully local execution

---

# 2. Core Principles (Project Constitution)

This constitution MUST be strictly followed.

## 2.1 Architectural Principles

1. All tasks MUST be decomposed before execution.
2. All agent actions MUST go through the orchestrator.
3. Agents MUST NOT directly access browser APIs.
4. Agents MUST ONLY use tools.
5. All state MUST be stored in SQLite.
6. Subagents MUST be optional.
7. General agent MUST always exist as fallback.

---

## 2.2 Agent Hierarchy Law

Execution hierarchy MUST follow:

```

Agent
  ↓
Tool call
  ↓
FastAPI Server
  ↓
Extension Background Script
  ↓
Content Script
  ↓
Browser DOM
  ↓
Real action happens


```

---

## 2.3 Tool Usage Law

Agents MUST:

- NEVER simulate tool output
- ALWAYS use tool when required
- WAIT for tool result before continuing

---

## 2.4 State Persistence Law

System MUST persist:

- Sessions
- Tasks
- Subagents
- Execution state

In SQLite.

---

## 2.5 Determinism Law

Execution MUST follow structured TODO list.

Agents MUST NOT skip steps.

---

# 3. System Architecture

## 3.1 High Level Architecture

```

Browser Extension
│
▼
FastAPI Server
│
├── Planner Agent
│
├── Orchestrator Agent
│
├── General Browser Agent
│
├── Subagent Registry
│
├── Tool Execution Layer
│
└── SQLite Database

```

---

# 4. Technology Stack

## Backend

- Python 3.11+
- FastAPI
- OpenAI Agents SDK
- OpenRouter API
- SQLite
- Uvicorn
- Pydantic

---

## Frontend (Browser Extension)

- Manifest V3
- JavaScript / TypeScript
- Chrome Extension APIs

---

## Agent Framework

- OpenAI Agents SDK
- Tool Calling
- Orchestration Model

---

# 5. Core Components

---

# 5.1 Planner Agent

## Purpose

Convert user request into executable TODO list.

## Input

```

User request

```

## Output

```

Structured task steps

```

## Prompt Specification

```

You are the Planner Agent.

Your job is to break the user's request into small executable steps.

Rules:

* Each step must be atomic
* Each step must be executable
* Each step must be clear
* Steps must be ordered

Output JSON format:

{
"steps": [
{
"step_number": 1,
"action": "action_name",
"description": "description"
}
]
}

```

---

# 5.2 Orchestrator Agent

## Purpose

Select which agent executes each task.

## Logic

```

IF subagent matches task:
use subagent
ELSE:
use general agent

```

## Prompt

```

You are the Orchestrator Agent.

Your job:

* Receive execution plan
* Select correct agent
* Ensure tasks execute sequentially
* Use subagent if appropriate
* Otherwise use general agent

```

---

# 5.3 General Browser Agent

## Purpose

Default browser agent.

Handles all tasks if no subagent exists.

## Prompt

```

You are the General Browser Agent.

Capabilities:

* Analyze current browser tab
* Extract information
* Summarize content
* Use tools

Rules:

* Always use tools
* Follow execution plan
* Do not skip steps

```

---

# 5.4 Subagent System

Subagents are user-created specialized agents.

## Subagent Prompt Template

```

You are {agent_name}.

Your purpose:

{agent_description}

Rules:

* Execute tasks relevant to your specialization
* Use tools when required
* Follow execution plan strictly

````

---

# 6. Tool System

Agents interact with browser via tools.

---

## Required Tools

### Tool 1: get_tab_content

Returns tab content.

### Tool 2: extract_links

Extracts links.

### Tool 3: extract_tables

Extracts tables.

### Tool 4: analyze_content

Analyzes structured content.

---

## Tool Interface Example

```python
@function_tool
def get_tab_content():
    """Returns browser tab content"""
````

---

# 7. SQLite Database Schema

---

## Table: sessions

```sql
CREATE TABLE sessions (
    id TEXT PRIMARY KEY,
    created_at TIMESTAMP
);
```

---

## Table: subagents

```sql
CREATE TABLE subagents (
    id INTEGER PRIMARY KEY,
    name TEXT,
    description TEXT,
    system_prompt TEXT,
    created_at TIMESTAMP
);
```

---

## Table: tasks

```sql
CREATE TABLE tasks (
    id INTEGER PRIMARY KEY,
    session_id TEXT,
    step_number INTEGER,
    action TEXT,
    description TEXT,
    status TEXT,
    result TEXT
);
```

---

# 8. Execution Flow

---

## Complete Flow

```
User input
   ↓
Planner Agent
   ↓
Task steps created
   ↓
Orchestrator Agent
   ↓
Agent selected
   ↓
Tool execution
   ↓
Browser interaction
   ↓
Result stored
   ↓
Response returned
```

---

# 9. Browser Extension Architecture

---

## Components

```
manifest.json
background.js
content.js
popup.js
```

---

## Responsibilities

Content Script:

Extract page content.

Background Script:

Communicate with server.

Popup:

User interface.

---

# 10. OpenRouter Integration

---

## Client Setup

```python
from openai import OpenAI

client = OpenAI(
    api_key="OPENROUTER_API_KEY",
    base_url="https://openrouter.ai/api/v1"
)
```

---

# 11. Project File Structure

```
orbi/
│
├── server/
│   ├── main.py
│   ├── planner.py
│   ├── orchestrator.py
│   ├── agents.py
│   ├── tools.py
│   ├── database.py
│
├── extension/
│   ├── manifest.json
│   ├── background.js
│   ├── content.js
│   ├── popup.js
│
├── storage/
│   └── orbi.db
```

---

# 12. Antigravity IDE TODO Execution Plan

These MUST be executed sequentially.

---

# Phase 1 — Foundation

TODO-1
Create project directory structure

TODO-2
Create FastAPI server

TODO-3
Create SQLite database

TODO-4
Create database schema

TODO-5
Create OpenRouter client

---

# Phase 2 — Agent System

TODO-6
Install OpenAI Agents SDK

TODO-7
Implement Planner Agent

TODO-8
Implement Orchestrator Agent

TODO-9
Implement General Agent

TODO-10
Implement Subagent system

---

# Phase 3 — Tool System

TODO-11
Create tool interface

TODO-12
Create tab content tool

TODO-13
Create extraction tools

TODO-14
Create tool execution layer

---

# Phase 4 — Execution Engine

TODO-15
Implement task state manager

TODO-16
Implement task executor

TODO-17
Implement orchestration pipeline

---

# Phase 5 — Browser Extension

TODO-18
Create manifest.json

TODO-19
Create content script

TODO-20
Create background script

TODO-21
Create popup interface

---

# Phase 6 — Integration

TODO-22
Connect extension to server

TODO-23
Implement communication API

TODO-24
Implement full execution loop

---

# Phase 7 — Production Hardening

TODO-25
Add logging

TODO-26
Add error handling

TODO-27
Add timeout handling

TODO-28
Add recovery system

---

# 13. Environment Variables

```
OPENROUTER_API_KEY=
DATABASE_PATH=storage/orbi.db
SERVER_PORT=8000
```

---

# 14. Completion Criteria

System is complete when:

* Planner works
* Orchestrator works
* General agent works
* Subagents work
* Tools work
* Browser extension works
* SQLite persistence works

---

# 15. Expected Capabilities

Orbi will support:

* Claude-level browser analysis
* Autonomous browsing
* Tool usage
* Task planning
* Subagent specialization
* Persistent memory

---

# 16. Final System Architecture

```
User
  ↓
Extension
  ↓
Server
  ↓
Planner
  ↓
Orchestrator
  ↓
(Subagent OR General Agent)
  ↓
Tools
  ↓
Browser
  ↓
Response
```

---

# End of Orbi Production Report

```
```
