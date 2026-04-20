import React, { useState, useEffect, useCallback, useRef } from "react";
import { Conversation, Message, ToolCall, PendingApproval } from "./types";
import { getConversations, getMessages, sendMessageSSE, approveAction } from "./api";
import Sidebar from "./components/Sidebar";
import ChatArea from "./components/ChatArea";
import ApprovalDialog from "./components/ApprovalDialog";
import "./App.css";

export interface StatusInfo {
  status: string;
  message: string;
}

function App() {
  const [conversations, setConversations] = useState<Conversation[]>([]);
  const [currentConvId, setCurrentConvId] = useState<string | null>(null);
  const [messages, setMessages] = useState<Message[]>([]);
  const [isStreaming, setIsStreaming] = useState(false);
  const [streamingText, setStreamingText] = useState("");
  const [toolCalls, setToolCalls] = useState<ToolCall[]>([]);
  const [pendingApproval, setPendingApproval] = useState<PendingApproval | null>(null);
  const [statusInfo, setStatusInfo] = useState<StatusInfo | null>(null);

  const convIdRef = useRef<string | null>(null);
  const inputFocusRef = useRef<() => void>(() => {});

  useEffect(() => {
    convIdRef.current = currentConvId;
  }, [currentConvId]);

  const loadConversations = useCallback(async () => {
    try {
      const data = await getConversations();
      setConversations(data);
    } catch {
      // ignore
    }
  }, []);

  useEffect(() => {
    loadConversations();
  }, [loadConversations]);

  const loadMessages = useCallback(async (convId: string) => {
    try {
      const data = await getMessages(convId);
      setMessages(data);
    } catch {
      // ignore
    }
  }, []);

  const handleSelectConversation = useCallback(
    (convId: string) => {
      setCurrentConvId(convId);
      loadMessages(convId);
      setStreamingText("");
      setToolCalls([]);
      setStatusInfo(null);
      setTimeout(() => inputFocusRef.current(), 100);
    },
    [loadMessages]
  );

  const handleNewChat = useCallback(() => {
    setCurrentConvId(null);
    setMessages([]);
    setStreamingText("");
    setToolCalls([]);
    setStatusInfo(null);
    setTimeout(() => inputFocusRef.current(), 100);
  }, []);

  const handleSendMessage = useCallback(
    (text: string) => {
      if (isStreaming) return;

      const userMsg: Message = {
        id: Math.random().toString(36).substring(2) + Date.now().toString(36),
        role: "user",
        content: text,
        created_at: new Date().toISOString(),
      };
      setMessages((prev) => [...prev, userMsg]);
      setIsStreaming(true);
      setStreamingText("");
      setToolCalls([]);
      setStatusInfo({ status: "connecting", message: "서버에 연결 중..." });

      sendMessageSSE(
        text,
        currentConvId,
        (event, data) => {
          switch (event) {
            case "conversation_id":
              setCurrentConvId(data.conversation_id);
              convIdRef.current = data.conversation_id;
              break;
            case "status":
              setStatusInfo({ status: data.status, message: data.message });
              break;
            case "text_delta":
              setStatusInfo({ status: "streaming", message: "응답 생성 중..." });
              setStreamingText((prev) => prev + data.text);
              break;
            case "tool_call_start":
              setToolCalls((prev) => [
                ...prev,
                {
                  tool_name: data.tool_name,
                  arguments: data.arguments,
                  status: "running",
                },
              ]);
              break;
            case "tool_call_result":
              setToolCalls((prev) =>
                prev.map((tc) =>
                  tc.tool_name === data.tool_name && tc.status === "running"
                    ? {
                        ...tc,
                        result: data.result,
                        status: data.result?.error ? "error" : "success",
                      }
                    : tc
                )
              );
              break;
            case "approval_required":
              setPendingApproval({
                approval_id: data.approval_id,
                tool_name: data.tool_name,
                arguments: data.arguments,
                description: data.description,
              });
              setToolCalls((prev) =>
                prev.map((tc) =>
                  tc.tool_name === data.tool_name && tc.status === "running"
                    ? { ...tc, status: "approval_pending" }
                    : tc
                )
              );
              break;
            case "approval_resolved":
              setPendingApproval(null);
              if (!data.approved) {
                setToolCalls((prev) =>
                  prev.map((tc) =>
                    tc.status === "approval_pending"
                      ? { ...tc, status: "rejected" }
                      : tc
                  )
                );
              } else {
                setToolCalls((prev) =>
                  prev.map((tc) =>
                    tc.status === "approval_pending"
                      ? { ...tc, status: "running" }
                      : tc
                  )
                );
              }
              break;
            case "error":
              setStatusInfo({ status: "error", message: data.message });
              setStreamingText(
                (prev) => prev + `\n\nError: ${data.message}`
              );
              break;
          }
        },
        () => {
          // Add streamed response directly to messages list
          setStreamingText((currentText) => {
            if (currentText) {
              const assistantMsg: Message = {
                id: Math.random().toString(36).substring(2) + Date.now().toString(36),
                role: "assistant",
                content: currentText,
                created_at: new Date().toISOString(),
              };
              setMessages((prev) => [...prev, assistantMsg]);
            }
            return "";
          });
          setIsStreaming(false);
          setStatusInfo(null);
          setToolCalls([]);
          loadConversations();
          setTimeout(() => inputFocusRef.current(), 100);
        },
        (err) => {
          setIsStreaming(false);
          setStatusInfo(null);
          setStreamingText("");
          setTimeout(() => inputFocusRef.current(), 100);
        }
      );
    },
    [isStreaming, currentConvId, loadMessages, loadConversations]
  );

  const handleApproval = useCallback(
    async (approved: boolean) => {
      if (!pendingApproval || !convIdRef.current) return;
      await approveAction(convIdRef.current, pendingApproval.approval_id, approved);
    },
    [pendingApproval]
  );

  return (
    <div className="app" data-testid="app-root">
      <Sidebar
        conversations={conversations}
        currentId={currentConvId}
        onSelect={handleSelectConversation}
        onNewChat={handleNewChat}
      />
      <ChatArea
        messages={messages}
        streamingText={streamingText}
        toolCalls={toolCalls}
        isStreaming={isStreaming}
        statusInfo={statusInfo}
        onSendMessage={handleSendMessage}
        onInputFocusRef={inputFocusRef}
      />
      {pendingApproval && (
        <ApprovalDialog
          approval={pendingApproval}
          onApprove={() => handleApproval(true)}
          onReject={() => handleApproval(false)}
        />
      )}
    </div>
  );
}

export default App;
