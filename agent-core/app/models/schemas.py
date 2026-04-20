from datetime import datetime
from typing import Any, Optional
from uuid import UUID

from pydantic import BaseModel


class ChatRequest(BaseModel):
    conversation_id: Optional[UUID] = None
    message: str


class ApprovalAction(BaseModel):
    approval_id: UUID
    approved: bool


class ConversationResponse(BaseModel):
    id: UUID
    title: str
    created_at: datetime
    updated_at: datetime


class MessageResponse(BaseModel):
    id: UUID
    role: str
    content: str
    tool_calls: Optional[list[dict[str, Any]]] = None
    created_at: datetime


class HealthResponse(BaseModel):
    status: str
    mcp_servers: dict[str, str]
