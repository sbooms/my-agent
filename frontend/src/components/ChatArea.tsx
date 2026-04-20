import React, { useRef, useEffect } from "react";
import { Message, ToolCall } from "../types";
import { StatusInfo } from "../App";
import MessageBubble from "./MessageBubble";
import ChatInput from "./ChatInput";
import MarkdownRenderer from "./MarkdownRenderer";

interface Props {
  messages: Message[];
  streamingText: string;
  toolCalls: ToolCall[];
  isStreaming: boolean;
  statusInfo: StatusInfo | null;
  onSendMessage: (text: string) => void;
  onInputFocusRef: React.MutableRefObject<() => void>;
}

const StatusBar: React.FC<{ statusInfo: StatusInfo }> = ({ statusInfo }) => {
  const statusClass = statusInfo.status === "error" ? "error" : "active";
  return (
    <div className={`status-bar ${statusClass}`}>
      <div className="status-bar-inner">
        {statusInfo.status !== "error" && <span className="status-spinner" />}
        {statusInfo.status === "error" && <span className="status-error-icon">!</span>}
        <span className="status-message">{statusInfo.message}</span>
      </div>
      {statusInfo.status !== "error" && <div className="status-progress" />}
    </div>
  );
};

const ChatArea: React.FC<Props> = ({
  messages,
  streamingText,
  toolCalls,
  isStreaming,
  statusInfo,
  onSendMessage,
  onInputFocusRef,
}) => {
  const messagesEndRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, streamingText, toolCalls]);

  return (
    <div className="chat-area" data-testid="chat-area">
      <div className="chat-header">
        <span>AINa - AI Agent</span>
        {statusInfo && <StatusBar statusInfo={statusInfo} />}
      </div>
      <div className="message-list" data-testid="message-list">
        {messages.length === 0 && !isStreaming && (
          <div className="welcome-message">
            <div className="welcome-icon">AI</div>
            <h2>AINa에 오신 것을 환영합니다</h2>
            <p>금융 데이터 조회, 분석, 시각화, 이메일 발송 등을 도와드립니다.</p>
          </div>
        )}
        {messages.map((msg) => (
          <MessageBubble key={msg.id} message={msg} />
        ))}
        {(streamingText || toolCalls.length > 0 || (isStreaming && !streamingText && toolCalls.length === 0)) && (
          <div className="message-bubble assistant">
            <div className="message-avatar assistant">AI</div>
            <div className="message-content">
              {toolCalls.map((tc, i) => (
                <ToolCallCardInline key={i} toolCall={tc} />
              ))}
              {streamingText && (
                <div data-testid="streaming-text">
                  <MarkdownRenderer content={streamingText} />
                  <span className="cursor-blink">|</span>
                </div>
              )}
              {isStreaming && !streamingText && toolCalls.length === 0 && (
                <span className="typing-indicator">
                  <span className="dot" /><span className="dot" /><span className="dot" />
                </span>
              )}
            </div>
          </div>
        )}
        <div ref={messagesEndRef} />
      </div>
      <ChatInput onSend={onSendMessage} disabled={isStreaming} onFocusRef={onInputFocusRef} />
    </div>
  );
};

const ToolCallCardInline: React.FC<{ toolCall: ToolCall }> = ({ toolCall }) => {
  const [expanded, setExpanded] = React.useState(false);
  const statusLabels: Record<string, string> = {
    running: "실행 중...",
    success: "완료",
    error: "오류",
    approval_pending: "승인 대기",
    rejected: "거부됨",
  };

  return (
    <div className="tool-call-card" data-testid={`tool-call-${toolCall.tool_name}`}>
      <div className="tool-call-header" onClick={() => setExpanded(!expanded)}>
        <span className={`tool-call-status ${toolCall.status}`} />
        <span className="tool-call-name">{toolCall.tool_name}</span>
        <span className="tool-call-label">{statusLabels[toolCall.status] || toolCall.status}</span>
        <span style={{ marginLeft: "auto", fontSize: 12 }}>
          {expanded ? "▼" : "▶"}
        </span>
      </div>
      {expanded && (
        <div className="tool-call-body">
          <div>Arguments: {JSON.stringify(toolCall.arguments, null, 2)}</div>
          {toolCall.result && (
            <div>Result: {JSON.stringify(toolCall.result, null, 2)}</div>
          )}
        </div>
      )}
    </div>
  );
};

export default ChatArea;
