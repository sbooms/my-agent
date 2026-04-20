import json
import uuid
from datetime import datetime

import psycopg2
import psycopg2.extras

from app.config import settings

psycopg2.extras.register_uuid()


def get_connection():
    return psycopg2.connect(settings.log_db_dsn)


def init_db():
    """Verify database connection on startup."""
    try:
        conn = get_connection()
        conn.close()
    except Exception as e:
        print(f"Warning: Could not connect to log database: {e}")


# --- Conversation CRUD ---

def create_conversation() -> dict:
    conn = get_connection()
    cur = conn.cursor()
    conv_id = uuid.uuid4()
    now = datetime.utcnow()
    cur.execute(
        "INSERT INTO conversations (id, title, created_at, updated_at) VALUES (%s, %s, %s, %s)",
        (conv_id, "", now, now),
    )
    conn.commit()
    cur.close()
    conn.close()
    return {"id": conv_id, "title": "", "created_at": now, "updated_at": now}


def get_conversations() -> list[dict]:
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT id, title, created_at, updated_at FROM conversations ORDER BY updated_at DESC")
    rows = cur.fetchall()
    cur.close()
    conn.close()
    return [{"id": r[0], "title": r[1], "created_at": r[2], "updated_at": r[3]} for r in rows]


def update_conversation_title(conversation_id: uuid.UUID, title: str):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        "UPDATE conversations SET title = %s, updated_at = %s WHERE id = %s",
        (title[:200], datetime.utcnow(), conversation_id),
    )
    conn.commit()
    cur.close()
    conn.close()


def update_conversation_timestamp(conversation_id: uuid.UUID):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        "UPDATE conversations SET updated_at = %s WHERE id = %s",
        (datetime.utcnow(), conversation_id),
    )
    conn.commit()
    cur.close()
    conn.close()


# --- Message CRUD ---

def save_message(conversation_id: uuid.UUID, role: str, content: str, tool_calls: list | None = None) -> dict:
    conn = get_connection()
    cur = conn.cursor()
    msg_id = uuid.uuid4()
    now = datetime.utcnow()
    tool_calls_json = json.dumps(tool_calls) if tool_calls else None
    cur.execute(
        "INSERT INTO messages (id, conversation_id, role, content, tool_calls, created_at) VALUES (%s, %s, %s, %s, %s, %s)",
        (msg_id, conversation_id, role, content, tool_calls_json, now),
    )
    conn.commit()
    cur.close()
    conn.close()
    update_conversation_timestamp(conversation_id)
    return {"id": msg_id, "role": role, "content": content, "tool_calls": tool_calls, "created_at": now}


def get_messages(conversation_id: uuid.UUID) -> list[dict]:
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        "SELECT id, role, content, tool_calls, created_at FROM messages WHERE conversation_id = %s ORDER BY created_at",
        (conversation_id,),
    )
    rows = cur.fetchall()
    cur.close()
    conn.close()
    return [
        {
            "id": r[0],
            "role": r[1],
            "content": r[2],
            "tool_calls": r[3] if r[3] else None,
            "created_at": r[4],
        }
        for r in rows
    ]


# --- Tool Call Logging ---

def log_tool_call(conversation_id, tool_name, mcp_server, input_params, output, status, duration_ms):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        """INSERT INTO tool_call_logs
        (id, conversation_id, tool_name, mcp_server, input_params, output, status, duration_ms, created_at)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)""",
        (
            uuid.uuid4(), conversation_id, tool_name, mcp_server,
            json.dumps(input_params), json.dumps(output) if output else None,
            status, duration_ms, datetime.utcnow(),
        ),
    )
    conn.commit()
    cur.close()
    conn.close()


# --- Approval Logging ---

def create_approval_log(conversation_id, tool_name, tool_input) -> uuid.UUID:
    conn = get_connection()
    cur = conn.cursor()
    approval_id = uuid.uuid4()
    cur.execute(
        "INSERT INTO approval_logs (id, conversation_id, tool_name, tool_input, created_at) VALUES (%s, %s, %s, %s, %s)",
        (approval_id, conversation_id, tool_name, json.dumps(tool_input), datetime.utcnow()),
    )
    conn.commit()
    cur.close()
    conn.close()
    return approval_id


def resolve_approval_log(approval_id: uuid.UUID, approved: bool):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        "UPDATE approval_logs SET approved = %s, resolved_at = %s WHERE id = %s",
        (approved, datetime.utcnow(), approval_id),
    )
    conn.commit()
    cur.close()
    conn.close()
