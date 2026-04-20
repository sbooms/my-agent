import uuid

from app.models.database import (
    create_conversation,
    get_conversations,
    get_messages,
    save_message,
    update_conversation_title,
)


class ConversationService:
    def create(self) -> dict:
        return create_conversation()

    def list_all(self) -> list[dict]:
        return get_conversations()

    def get_messages(self, conversation_id: uuid.UUID) -> list[dict]:
        return get_messages(conversation_id)

    def add_message(self, conversation_id: uuid.UUID, role: str,
                    content: str, tool_calls: list | None = None) -> dict:
        return save_message(conversation_id, role, content, tool_calls)

    def set_title(self, conversation_id: uuid.UUID, title: str):
        update_conversation_title(conversation_id, title)

    def build_claude_messages(self, conversation_id: uuid.UUID, limit: int = 50) -> list[dict]:
        """Build messages array for Claude API from conversation history."""
        messages = get_messages(conversation_id)
        recent = messages[-limit:] if len(messages) > limit else messages
        claude_messages = []
        for msg in recent:
            if msg["role"] == "user":
                claude_messages.append({"role": "user", "content": msg["content"]})
            elif msg["role"] == "assistant":
                claude_messages.append({"role": "assistant", "content": msg["content"]})
        return claude_messages


conversation_service = ConversationService()
