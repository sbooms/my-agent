import json
import time
import uuid
import logging
from typing import AsyncGenerator

import anthropic
import boto3

from app.config import settings
from app.services.mcp_client import mcp_client_manager
from app.services.approval_service import approval_service
from app.services.conversation_service import conversation_service
from app.services.logging_service import logging_service

logger = logging.getLogger(__name__)


def _serialize_content(content) -> list[dict]:
    """Convert SDK ContentBlock objects to plain dicts for message reuse."""
    result = []
    for block in content:
        if block.type == "text":
            result.append({"type": "text", "text": block.text})
        elif block.type == "tool_use":
            result.append({"type": "tool_use", "id": block.id, "name": block.name, "input": block.input})
    return result


SYSTEM_PROMPT = """You are AINa, an AI assistant for a financial institution.
You have access to the following tools through MCP servers:

1. **send_mail(to, subject, body)** - Send emails via SMTP
2. **list_tables()** - List available tables in the data warehouse
3. **execute_query(sql)** - Execute read-only SQL queries on the data warehouse (only SELECT allowed)
4. **run_python_script(code)** - Execute Python scripts (matplotlib, pandas, numpy, seaborn available)

When using execute_query, write valid PostgreSQL SELECT queries.
When using run_python_script, save any generated files (charts, etc.) to the current directory.
Always explain what you're doing to the user in Korean.
For sensitive operations (sending emails, running code), user approval will be requested automatically."""


class AgentService:
    def __init__(self):
        self.client = self._create_client()

    def _create_client(self):
        if settings.USE_BEDROCK:
            return self._create_bedrock_client()
        else:
            return anthropic.Anthropic(api_key=settings.ANTHROPIC_API_KEY)

    def _create_bedrock_client(self):
        """Create Bedrock client with fresh credentials from EC2 instance metadata."""
        import botocore.session
        botocore_session = botocore.session.Session()
        credentials = botocore_session.get_credentials().get_frozen_credentials()
        logger.info("Got AWS credentials, access_key=%s...", credentials.access_key[:8] if credentials.access_key else "None")
        return anthropic.AnthropicBedrock(
            aws_access_key=credentials.access_key,
            aws_secret_key=credentials.secret_key,
            aws_session_token=credentials.token,
            aws_region=settings.AWS_REGION,
        )

    def _refresh_client(self):
        """Recreate client with fresh credentials from EC2 instance metadata."""
        logger.info("Refreshing Bedrock client due to expired credentials")
        self.client = self._create_bedrock_client()

    async def process_message(
        self, conversation_id: uuid.UUID, user_message: str
    ) -> AsyncGenerator[dict, None]:
        """Process a user message and yield SSE events."""

        conversation_service.add_message(conversation_id, "user", user_message)

        messages = conversation_service.build_claude_messages(
            conversation_id, settings.MAX_CONVERSATION_MESSAGES
        )

        tools = mcp_client_manager.get_all_tools()

        full_response_text = ""
        tool_calls_log = []
        credential_retried = False

        yield {"event": "status", "data": {"status": "thinking", "message": "AI가 생각하고 있습니다..."}}

        while True:
            try:
                with self.client.messages.stream(
                    model=settings.ANTHROPIC_MODEL,
                    max_tokens=settings.MAX_TOKENS,
                    system=SYSTEM_PROMPT,
                    messages=messages,
                    tools=tools if tools else anthropic.NOT_GIVEN,
                ) as stream:
                    for event in stream:
                        if event.type == "content_block_start":
                            if event.content_block.type == "tool_use":
                                yield {
                                    "event": "status",
                                    "data": {"status": "tool_calling", "message": f"도구 호출 준비: {event.content_block.name}"},
                                }
                        elif event.type == "text":
                            full_response_text += event.text
                            yield {"event": "text_delta", "data": {"text": event.text}}

                    response = stream.get_final_message()

            except (anthropic.AuthenticationError, anthropic.PermissionDeniedError) as e:
                if "expired" in str(e).lower() and settings.USE_BEDROCK and not credential_retried:
                    credential_retried = True
                    logger.warning("AWS credentials expired, refreshing and retrying...")
                    self._refresh_client()
                    yield {"event": "status", "data": {"status": "thinking", "message": "AWS 인증 갱신 중..."}}
                    continue  # retry the while loop with refreshed client
                else:
                    yield {"event": "status", "data": {"status": "error", "message": f"오류 발생: {str(e)}"}}
                    yield {"event": "error", "data": {"message": f"Claude API error: {str(e)}"}}
                    return
            except Exception as e:
                yield {"event": "status", "data": {"status": "error", "message": f"오류 발생: {str(e)}"}}
                yield {"event": "error", "data": {"message": f"Claude API error: {str(e)}"}}
                return

            # Collect all tool_use blocks from this response
            tool_use_blocks = [b for b in response.content if b.type == "tool_use"]

            if not tool_use_blocks:
                break

            # Process all tool calls and collect results
            tool_results = []

            for block in tool_use_blocks:
                tool_name = block.name
                tool_input = block.input
                tool_use_id = block.id

                yield {
                    "event": "tool_call_start",
                    "data": {"tool_name": tool_name, "arguments": tool_input},
                }

                # HITL check
                if approval_service.requires_approval(tool_name):
                    yield {"event": "status", "data": {"status": "approval_waiting", "message": f"승인 대기 중: {tool_name}"}}
                    pending = await approval_service.request_approval(
                        conversation_id, tool_name, tool_input
                    )
                    yield {
                        "event": "approval_required",
                        "data": {
                            "approval_id": str(pending.id),
                            "tool_name": tool_name,
                            "arguments": tool_input,
                            "description": f"'{tool_name}' 도구 실행을 승인하시겠습니까?",
                        },
                    }

                    approved = await approval_service.wait_for_approval(pending)
                    yield {
                        "event": "approval_resolved",
                        "data": {
                            "approval_id": str(pending.id),
                            "approved": approved,
                        },
                    }

                    if approved is None:
                        tool_result = {"error": "Approval timed out after 5 minutes"}
                        tool_results.append({
                            "type": "tool_result",
                            "tool_use_id": tool_use_id,
                            "content": json.dumps(tool_result),
                            "is_error": True,
                        })
                        yield {"event": "tool_call_result", "data": {"tool_name": tool_name, "result": tool_result}}
                        continue
                    elif not approved:
                        tool_result = {"error": "User rejected this action"}
                        tool_results.append({
                            "type": "tool_result",
                            "tool_use_id": tool_use_id,
                            "content": json.dumps(tool_result),
                            "is_error": True,
                        })
                        yield {"event": "tool_call_result", "data": {"tool_name": tool_name, "result": tool_result}}
                        continue

                # Execute tool
                yield {"event": "status", "data": {"status": "tool_executing", "message": f"도구 실행 중: {tool_name}"}}
                start_time = time.time()
                tool_result = await mcp_client_manager.call_tool(tool_name, tool_input)
                duration_ms = int((time.time() - start_time) * 1000)

                # Log tool call
                server_name = mcp_client_manager.get_tool_server_name(tool_name)
                status = "error" if "error" in tool_result else "success"
                logging_service.log_tool_call(
                    conversation_id, tool_name, server_name,
                    tool_input, tool_result, status, duration_ms,
                )
                tool_calls_log.append({
                    "tool_name": tool_name,
                    "arguments": tool_input,
                    "result": tool_result,
                })

                yield {
                    "event": "tool_call_result",
                    "data": {"tool_name": tool_name, "result": tool_result},
                }

                tool_results.append({
                    "type": "tool_result",
                    "tool_use_id": tool_use_id,
                    "content": json.dumps(tool_result, default=str),
                })

            # Append assistant message once, then all tool results in one user message
            messages.append({"role": "assistant", "content": _serialize_content(response.content)})
            messages.append({"role": "user", "content": tool_results})

            if response.stop_reason == "end_turn":
                break

            yield {"event": "status", "data": {"status": "thinking", "message": "AI가 결과를 분석하고 있습니다..."}}

        # Save assistant response
        conversation_service.add_message(
            conversation_id, "assistant", full_response_text,
            tool_calls=tool_calls_log if tool_calls_log else None,
        )

        conv_messages = conversation_service.get_messages(conversation_id)
        user_msgs = [m for m in conv_messages if m["role"] == "user"]
        if len(user_msgs) == 1:
            title = user_message[:30] + ("..." if len(user_message) > 30 else "")
            conversation_service.set_title(conversation_id, title)

        yield {"event": "done", "data": {}}


agent_service = AgentService()
