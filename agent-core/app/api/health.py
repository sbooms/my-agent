from fastapi import APIRouter

from app.services.mcp_client import mcp_client_manager

router = APIRouter()


@router.get("/health")
async def health_check():
    """Health check endpoint with MCP server status."""
    return {
        "status": "ok",
        "service": "agent-core",
        "mcp_servers": mcp_client_manager.get_server_status(),
    }
