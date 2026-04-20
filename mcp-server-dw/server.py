import os
import re
from decimal import Decimal
from datetime import date, datetime

import psycopg2
from mcp.server.fastmcp import FastMCP

DB_CONFIG = {
    "host": os.environ.get("POSTGRES_DW_HOST", "postgres-dw"),
    "port": int(os.environ.get("POSTGRES_DW_PORT", "5432")),
    "dbname": os.environ.get("POSTGRES_DW_DB", "aina_dw"),
    "user": os.environ.get("POSTGRES_DW_USER", "dw_user"),
    "password": os.environ.get("POSTGRES_DW_PASSWORD", "dw_password"),
}

FORBIDDEN_KEYWORDS = [
    "DROP", "DELETE", "INSERT", "UPDATE", "ALTER", "CREATE",
    "TRUNCATE", "GRANT", "REVOKE", "EXECUTE",
]

FORBIDDEN_PATTERNS = [r"--", r"/\*", r"xp_"]
MAX_ROWS = 1000

mcp = FastMCP("mcp-server-dw", host="0.0.0.0", port=5002)


def _get_connection():
    return psycopg2.connect(**DB_CONFIG)


def _validate_sql(sql: str) -> str | None:
    stripped = sql.strip().rstrip(";").strip()
    if not stripped:
        return "Empty query"
    upper = stripped.upper()
    if not upper.startswith("SELECT"):
        return "Only SELECT queries are allowed"
    for kw in FORBIDDEN_KEYWORDS:
        pattern = r"\b" + kw + r"\b"
        if re.search(pattern, upper):
            return f"Forbidden keyword: {kw}"
    for pat in FORBIDDEN_PATTERNS:
        if re.search(pat, sql):
            return "Forbidden pattern detected"
    return None


def _serialize_value(val):
    if isinstance(val, Decimal):
        return float(val)
    if isinstance(val, (date, datetime)):
        return val.isoformat()
    return val


@mcp.tool()
def list_tables() -> dict:
    """List all available tables and their columns in the data warehouse."""
    try:
        conn = _get_connection()
        cur = conn.cursor()
        cur.execute("""
            SELECT table_name FROM information_schema.tables
            WHERE table_schema = 'public' AND table_type = 'BASE TABLE'
            ORDER BY table_name
        """)
        tables = []
        for (table_name,) in cur.fetchall():
            cur.execute("""
                SELECT column_name, data_type
                FROM information_schema.columns
                WHERE table_schema = 'public' AND table_name = %s
                ORDER BY ordinal_position
            """, (table_name,))
            columns = [{"name": c[0], "type": c[1]} for c in cur.fetchall()]
            tables.append({"name": table_name, "columns": columns})
        cur.close()
        conn.close()
        return {"tables": tables}
    except Exception as e:
        return {"error": str(e)}


@mcp.tool()
def execute_query(sql: str) -> dict:
    """Execute a read-only SQL query against the data warehouse. Only SELECT queries are allowed."""
    error = _validate_sql(sql)
    if error:
        return {"error": f"Query blocked: {error}"}
    try:
        conn = _get_connection()
        conn.set_session(readonly=True, autocommit=True)
        cur = conn.cursor()
        cur.execute(sql)
        columns = [desc[0] for desc in cur.description] if cur.description else []
        rows = cur.fetchmany(MAX_ROWS)
        row_count = len(rows)
        serialized_rows = [
            [_serialize_value(v) for v in row] for row in rows
        ]
        cur.close()
        conn.close()
        return {"columns": columns, "rows": serialized_rows, "row_count": row_count}
    except Exception as e:
        return {"error": f"Query failed: {str(e)}"}


@mcp.custom_route("/health", methods=["GET"])
async def health(request):
    from starlette.responses import JSONResponse
    try:
        conn = _get_connection()
        conn.close()
        return JSONResponse({"status": "ok", "server": "mcp-server-dw", "db": "connected"})
    except Exception as e:
        return JSONResponse({"status": "error", "server": "mcp-server-dw", "error": str(e)}, status_code=503)


if __name__ == "__main__":
    mcp.run(transport="sse")
