import uuid

from fastapi import APIRouter

from app.models.schemas import ConversationResponse, MessageResponse
from app.services.conversation_service import conversation_service

router = APIRouter()


@router.get("/conversations")
async def list_conversations():
    """List all conversations ordered by most recent."""
    convs = conversation_service.list_all()
    return [
        ConversationResponse(
            id=c["id"], title=c["title"],
            created_at=c["created_at"], updated_at=c["updated_at"],
        )
        for c in convs
    ]


@router.get("/conversations/{conversation_id}/messages")
async def get_messages(conversation_id: uuid.UUID):
    """Get all messages for a conversation."""
    messages = conversation_service.get_messages(conversation_id)
    return [
        MessageResponse(
            id=m["id"], role=m["role"], content=m["content"],
            tool_calls=m["tool_calls"], created_at=m["created_at"],
        )
        for m in messages
    ]
