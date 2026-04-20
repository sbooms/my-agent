import uuid

from app.models.database import log_tool_call as db_log_tool_call


class LoggingService:
    def log_tool_call(self, conversation_id: uuid.UUID, tool_name: str,
                      mcp_server: str, input_params: dict,
                      output: dict | None, status: str, duration_ms: int):
        try:
            db_log_tool_call(
                conversation_id, tool_name, mcp_server,
                input_params, output, status, duration_ms,
            )
        except Exception as e:
            print(f"Warning: Failed to log tool call: {e}")


logging_service = LoggingService()
