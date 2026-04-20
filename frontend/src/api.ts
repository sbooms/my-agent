const API_BASE = "/api";

export async function getConversations() {
  const res = await fetch(`${API_BASE}/conversations`);
  if (!res.ok) return [];
  return res.json();
}

export async function getMessages(conversationId: string) {
  const res = await fetch(`${API_BASE}/conversations/${conversationId}/messages`);
  if (!res.ok) return [];
  return res.json();
}

export async function approveAction(
  conversationId: string,
  approvalId: string,
  approved: boolean
) {
  const res = await fetch(`${API_BASE}/chat/${conversationId}/approve`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ approval_id: approvalId, approved }),
  });
  return res.json();
}

export function sendMessageSSE(
  message: string,
  conversationId: string | null,
  onEvent: (event: string, data: any) => void,
  onDone: () => void,
  onError: (err: string) => void
): AbortController {
  const controller = new AbortController();

  fetch(`${API_BASE}/chat`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      message,
      conversation_id: conversationId,
    }),
    signal: controller.signal,
  })
    .then(async (response) => {
      if (!response.ok) {
        onError(`Server error: ${response.status}`);
        return;
      }

      const reader = response.body?.getReader();
      if (!reader) {
        onError("No response stream");
        return;
      }

      const decoder = new TextDecoder();
      let buffer = "";

      while (true) {
        const { done, value } = await reader.read();
        if (done) break;

        buffer += decoder.decode(value, { stream: true });

        // Process complete SSE messages (separated by double newline)
        const parts = buffer.split("\n\n");
        buffer = parts.pop() || "";

        for (const part of parts) {
          const trimmed = part.trim();
          if (!trimmed) continue;

          let eventName = "";
          let dataStr = "";

          for (const line of trimmed.split("\n")) {
            if (line.startsWith("event: ")) {
              eventName = line.slice(7).trim();
            } else if (line.startsWith("data: ")) {
              dataStr = line.slice(6);
            }
          }

          if (eventName && dataStr) {
            try {
              const data = JSON.parse(dataStr);
              onEvent(eventName, data);
              if (eventName === "done") {
                onDone();
                return;
              }
            } catch {
              // ignore parse errors
            }
          }
        }
      }
      // Stream ended without done event
      onDone();
    })
    .catch((err) => {
      if (err.name !== "AbortError") {
        onError(err.message);
      }
    });

  return controller;
}
