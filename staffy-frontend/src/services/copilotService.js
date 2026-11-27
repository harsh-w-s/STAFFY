// Client for the staffy-copilot service. Sends the same JWT the Spring backend issued.

export const COPILOT_URL =
  import.meta.env.VITE_COPILOT_URL || "http://localhost:8000";

export class CopilotError extends Error {
  constructor(message, status) {
    super(message);
    this.status = status;
  }
}

function authHeaders() {
  return {
    Authorization: `Bearer ${localStorage.getItem("token")}`,
    "Content-Type": "application/json",
  };
}

async function errorFrom(response) {
  let detail = response.statusText;
  try {
    const body = await response.json();
    detail = body.detail || detail;
  } catch {
    // not JSON
  }
  if (response.status === 401) {
    detail = "Your session has expired. Please log in again.";
  }
  return new CopilotError(detail, response.status);
}

async function request(method, path, body) {
  const response = await fetch(`${COPILOT_URL}${path}`, {
    method,
    headers: authHeaders(),
    body: body === undefined ? undefined : JSON.stringify(body),
  });
  if (!response.ok) throw await errorFrom(response);
  return response.status === 204 ? null : response.json();
}

export const listConversations = () => request("GET", "/conversations");
export const createConversation = () => request("POST", "/conversations", {});
export const getConversation = (id) => request("GET", `/conversations/${id}`);
export const deleteConversation = (id) =>
  request("DELETE", `/conversations/${id}`);
export const confirmAction = (id) => request("POST", `/actions/${id}/confirm`);
export const rejectAction = (id) => request("POST", `/actions/${id}/reject`);

// Sends a message and calls onEvent for each Server-Sent Event in the reply.
// fetch + a stream reader is used instead of EventSource because EventSource
// cannot send an Authorization header.
export async function streamChat(conversationId, content, onEvent, signal) {
  const response = await fetch(
    `${COPILOT_URL}/conversations/${conversationId}/chat`,
    {
      method: "POST",
      headers: authHeaders(),
      body: JSON.stringify({ content }),
      signal,
    },
  );
  if (!response.ok) throw await errorFrom(response);

  const reader = response.body.getReader();
  const decoder = new TextDecoder();
  let buffer = "";

  for (;;) {
    const { done, value } = await reader.read();
    if (done) break;
    buffer += decoder.decode(value, { stream: true });

    // Events are separated by a blank line; each has a "data: {json}" line.
    let boundary;
    while ((boundary = buffer.indexOf("\n\n")) !== -1) {
      const raw = buffer.slice(0, boundary);
      buffer = buffer.slice(boundary + 2);
      const data = raw
        .split("\n")
        .filter((line) => line.startsWith("data: "))
        .map((line) => line.slice(6))
        .join("\n");
      if (data) onEvent(JSON.parse(data));
    }
  }
}
