import React, { useState } from "react";
import { Message } from "../types";
import MarkdownRenderer from "./MarkdownRenderer";

interface Props {
  message: Message;
}

const MessageBubble: React.FC<Props> = ({ message }) => {
  return (
    <div
      className={`message-bubble ${message.role}`}
      data-testid={`message-${message.id}`}
    >
      <div className={`message-avatar ${message.role}`}>
        {message.role === "user" ? "U" : "AI"}
      </div>
      <div className="message-content">
        {message.tool_calls?.map((tc, i) => (
          <ToolCallDisplay key={i} toolCall={tc} />
        ))}
        {message.role === "assistant" ? (
          <MarkdownRenderer content={message.content} />
        ) : (
          message.content
        )}
        {message.tool_calls?.map((tc, i) =>
          tc.result?.files?.map((file: any, j: number) => (
            <FilePreview key={`${i}-${j}`} file={file} />
          ))
        )}
      </div>
    </div>
  );
};

const ToolCallDisplay: React.FC<{ toolCall: any }> = ({ toolCall }) => {
  const [expanded, setExpanded] = useState(false);

  return (
    <div className="tool-call-card">
      <div className="tool-call-header" onClick={() => setExpanded(!expanded)}>
        <span className={`tool-call-status ${toolCall.result?.error ? "error" : "success"}`} />
        <span>{toolCall.tool_name}</span>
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

const FilePreview: React.FC<{ file: any }> = ({ file }) => {
  if (file.mime_type?.startsWith("image/")) {
    return (
      <div className="file-preview">
        <img
          src={`data:${file.mime_type};base64,${file.content_base64}`}
          alt={file.name}
          data-testid={`file-preview-${file.name}`}
        />
      </div>
    );
  }
  return (
    <div className="file-preview">
      <a
        href={`data:${file.mime_type};base64,${file.content_base64}`}
        download={file.name}
      >
        📎 {file.name}
      </a>
    </div>
  );
};

export default MessageBubble;
