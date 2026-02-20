import aiosqlite
import os
import uuid
import json
from datetime import datetime
from dotenv import load_dotenv

load_dotenv()

DATABASE_PATH = os.getenv("DATABASE_PATH", "server/storage/orbi.db")

async def init_db():
    os.makedirs(os.path.dirname(DATABASE_PATH), exist_ok=True)
    async with aiosqlite.connect(DATABASE_PATH) as db:
        await db.execute("""
            CREATE TABLE IF NOT EXISTS sessions (
                id TEXT PRIMARY KEY,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        await db.execute("""
            CREATE TABLE IF NOT EXISTS subagents (
                id TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                description TEXT NOT NULL,
                system_prompt TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        await db.execute("""
            CREATE TABLE IF NOT EXISTS todos (
                id TEXT PRIMARY KEY,
                session_id TEXT NOT NULL,
                description TEXT NOT NULL,
                status TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (session_id) REFERENCES sessions (id)
            )
        """)
        await db.execute("""
            CREATE TABLE IF NOT EXISTS snapshots (
                id TEXT PRIMARY KEY,
                session_id TEXT NOT NULL,
                dom_json TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (session_id) REFERENCES sessions (id)
            )
        """)
        await db.execute("""
            CREATE TABLE IF NOT EXISTS execution_logs (
                id TEXT PRIMARY KEY,
                session_id TEXT NOT NULL,
                goal TEXT NOT NULL,
                tool_name TEXT NOT NULL,
                tool_input TEXT NOT NULL,
                tool_output TEXT NOT NULL,
                snapshot_id TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (session_id) REFERENCES sessions (id),
                FOREIGN KEY (snapshot_id) REFERENCES snapshots (id)
            )
        """)
        await db.execute("""
            CREATE TABLE IF NOT EXISTS planner_cache (
                goal TEXT PRIMARY KEY,
                steps_json TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        await db.commit()

async def save_snapshot(session_id: str, dom_data: dict) -> str:
    """Saves a DOM snapshot to SQLite and returns the ID"""
    snapshot_id = str(uuid.uuid4())
    await execute_query(
        "INSERT INTO snapshots (id, session_id, dom_json) VALUES (?, ?, ?)",
        (snapshot_id, session_id, json.dumps(dom_data))
    )
    return snapshot_id

async def log_execution(session_id: str, goal: str, tool_name: str, tool_input: any, tool_output: any, snapshot_id: str = None):
    """Logs a tool execution to the database"""
    log_id = str(uuid.uuid4())
    await execute_query(
        "INSERT INTO execution_logs (id, session_id, goal, tool_name, tool_input, tool_output, snapshot_id) VALUES (?, ?, ?, ?, ?, ?, ?)",
        (log_id, session_id, goal, tool_name, json.dumps(tool_input), json.dumps(tool_output), snapshot_id)
    )

async def get_db():
    async with aiosqlite.connect(DATABASE_PATH) as db:
        db.row_factory = aiosqlite.Row
        yield db

async def execute_query(query: str, params: tuple = ()):
    async with aiosqlite.connect(DATABASE_PATH) as db:
        async with db.execute(query, params) as cursor:
            await db.commit()
            return await cursor.fetchall()

async def fetch_one(query: str, params: tuple = ()):
    async with aiosqlite.connect(DATABASE_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute(query, params) as cursor:
            return await cursor.fetchone()

async def fetch_all(query: str, params: tuple = ()):
    async with aiosqlite.connect(DATABASE_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute(query, params) as cursor:
            return await cursor.fetchall()
