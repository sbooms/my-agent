import asyncio
import uuid
from datetime import datetime

from app.config import settings
from app.models.database import create_approval_log, resolve_approval_log


class PendingApproval:
    def __init__(self, approval_id: uuid.UUID, conversation_id: uuid.UUID,
                 tool_name: str, arguments: dict):
        self.id = approval_id
        self.conversation_id = conversation_id
        self.tool_name = tool_name
        self.arguments = arguments
        self.event = asyncio.Event()
        self.approved: bool | None = None
        self.created_at = datetime.utcnow()


class ApprovalService:
    def __init__(self):
        self._pending: dict[uuid.UUID, PendingApproval] = {}

    def requires_approval(self, tool_name: str) -> bool:
        return tool_name in settings.HITL_TOOLS

    async def request_approval(self, conversation_id: uuid.UUID,
                               tool_name: str, arguments: dict) -> PendingApproval:
        approval_id = create_approval_log(conversation_id, tool_name, arguments)
        pending = PendingApproval(approval_id, conversation_id, tool_name, arguments)
        self._pending[approval_id] = pending
        return pending

    async def wait_for_approval(self, pending: PendingApproval) -> bool | None:
        """Wait for approval with timeout. Returns True/False or None on timeout."""
        try:
            await asyncio.wait_for(pending.event.wait(), timeout=settings.APPROVAL_TIMEOUT)
            return pending.approved
        except asyncio.TimeoutError:
            self._pending.pop(pending.id, None)
            return None

    def resolve(self, approval_id: uuid.UUID, approved: bool) -> bool:
        """Resolve a pending approval. Returns True if found."""
        pending = self._pending.get(approval_id)
        if not pending:
            return False
        pending.approved = approved
        pending.event.set()
        resolve_approval_log(approval_id, approved)
        self._pending.pop(approval_id, None)
        return True


approval_service = ApprovalService()
