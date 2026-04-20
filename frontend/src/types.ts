export interface Conversation {
  id: string;
  title: string;
  created_at: string;
  updated_at: string;
}

export interface ToolCall {
  tool_name: string;
  arguments: Record<string, any>;
  result?: Record<string, any>;
  status: "running" | "success" | "error" | "approval_pending" | "rejected";
}

export interface GeneratedFile {
  name: string;
  content_base64: string;
  mime_type: string;
}

export interface Message {
  id: string;
  role: "user" | "assistant";
  content: string;
  tool_calls?: ToolCall[];
  created_at: string;
}

export interface PendingApproval {
  approval_id: string;
  tool_name: string;
  arguments: Record<string, any>;
  description: string;
}
