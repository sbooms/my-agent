import json
import uuid

from fastapi import APIRouter
from fastapi.responses import StreamingResponse

from app.models.schemas import ChatRequest, ApprovalAction
from app.services.agent_service import agent_service
from app.services.approval_service import approval_service
from app.services.conversation_service import conversation_service

router = APIRouter()


@router.post("/chat")
async def chat(request: ChatRequest):
    """Send a message and receive SSE streaming response."""
    # Create or use existing conversation
    if request.conversation_id:
        conversation_id = request.conversation_id
    else:
        conv = conversation_service.create()
        conversation_id = conv["id"]

    async def event_stream():
        # Send conversation_id first
        yield f"event: conversation_id\ndata: {json.dumps({'conversation_id': str(conversation_id)})}\n\n"

        async for event in agent_service.process_message(conversation_id, request.message):
            event_type = event["event"]
            data = json.dumps(event["data"], default=str, ensure_ascii=False)
            yield f"event: {event_type}\ndata: {data}\n\n"

    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


@router.post("/chat/{conversation_id}/approve")
async def approve_action(conversation_id: uuid.UUID, action: ApprovalAction):
    """Approve or reject a pending HITL action."""
    found = approval_service.resolve(action.approval_id, action.approved)
    if not found:
        return {"error": "Approval not found or already resolved"}
    return {"success": True, "approval_id": str(action.approval_id), "approved": action.approved}
