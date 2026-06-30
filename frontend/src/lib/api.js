const API_BASE = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

/**
 * Send a chat message to the backend AI assistant.
 * @param {string} message  - User's natural-language question
 * @param {string|null} conversationId - Optional thread ID for multi-turn
 * @returns {Promise<{response: string, sources: Array, chart_data: object|null, conversation_id: string}>}
 */
export async function sendChatMessage(message, conversationId = null) {
  const res = await fetch(`${API_BASE}/api/chat`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      message,
      conversation_id: conversationId,
    }),
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error(err.detail || `API error ${res.status}`);
  }
  return res.json();
}

/**
 * Fetch conversation history by ID.
 */
export async function getConversationHistory(conversationId) {
  const res = await fetch(`${API_BASE}/api/history/${conversationId}`);
  if (!res.ok) throw new Error("Failed to fetch history");
  return res.json();
}

/**
 * List all conversations.
 */
export async function listConversations() {
  const res = await fetch(`${API_BASE}/api/conversations`);
  if (!res.ok) throw new Error("Failed to list conversations");
  return res.json();
}

/**
 * Health check.
 */
export async function healthCheck() {
  const res = await fetch(`${API_BASE}/api/health`);
  return res.ok;
}
