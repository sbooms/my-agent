import React from "react";
import { Conversation } from "../types";

interface Props {
  conversations: Conversation[];
  currentId: string | null;
  onSelect: (id: string) => void;
  onNewChat: () => void;
}

const Sidebar: React.FC<Props> = ({ conversations, currentId, onSelect, onNewChat }) => {
  return (
    <div className="sidebar" data-testid="sidebar">
      <div className="sidebar-header">
        <button className="new-chat-btn" onClick={onNewChat} data-testid="new-chat-btn">
          + New Chat
        </button>
      </div>
      <div className="conversation-list" data-testid="conversation-list">
        {conversations.map((conv) => (
          <div
            key={conv.id}
            className={`conversation-item ${conv.id === currentId ? "active" : ""}`}
            onClick={() => onSelect(conv.id)}
            data-testid={`conversation-item-${conv.id}`}
          >
            {conv.title || "New conversation"}
          </div>
        ))}
      </div>
    </div>
  );
};

export default Sidebar;
