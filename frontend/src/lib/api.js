const API_BASE = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

// --- Auth Helpers ---
export function getToken() {
  if (typeof window !== "undefined") {
    return localStorage.getItem("token");
  }
  return null;
}

export function setToken(token) {
  if (typeof window !== "undefined") {
    localStorage.setItem("token", token);
  }
}

export function removeToken() {
  if (typeof window !== "undefined") {
    localStorage.removeItem("token");
  }
}

function getAuthHeaders() {
  const token = getToken();
  return token ? { Authorization: `Bearer ${token}` } : {};
}

// --- API Calls ---

export async function getMe() {
  const res = await fetch(`${API_BASE}/api/auth/me`, {
    headers: { ...getAuthHeaders() }
  });
  if (!res.ok) throw new Error("Not logged in");
  return res.json();
}

export async function login(username, password) {
  const res = await fetch(`${API_BASE}/api/auth/login`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ username, password }),
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    let errMsg = "Login failed";
    if (err.detail) {
      if (typeof err.detail === "string") {
        errMsg = err.detail;
      } else if (Array.isArray(err.detail)) {
        errMsg = err.detail.map((e) => e.msg || "Erreur inconnue").join(", ");
      } else {
        errMsg = JSON.stringify(err.detail);
      }
    }
    throw new Error(errMsg);
  }
  const data = await res.json();
  setToken(data.access_token);
  return data;
}

export async function register(username, password) {
  const res = await fetch(`${API_BASE}/api/auth/register`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ username, password }),
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    let errMsg = "Registration failed";
    if (err.detail) {
      if (typeof err.detail === "string") {
        errMsg = err.detail;
      } else if (Array.isArray(err.detail)) {
        errMsg = err.detail.map((e) => e.msg || "Erreur inconnue").join(", ");
      } else {
        errMsg = JSON.stringify(err.detail);
      }
    }
    throw new Error(errMsg);
  }
  const data = await res.json();
  setToken(data.access_token);
  return data;
}

export async function sendChatMessage(message, conversationId = null) {
  const res = await fetch(`${API_BASE}/api/chat`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      ...getAuthHeaders()
    },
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

export async function streamChatMessage(message, conversationId, onEvent, onError) {
  try {
    const res = await fetch(`${API_BASE}/api/chat`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        ...getAuthHeaders()
      },
      body: JSON.stringify({
        message,
        conversation_id: conversationId,
      }),
    });

    if (!res.ok) {
      const err = await res.json().catch(() => ({}));
      throw new Error(err.detail || `API error ${res.status}`);
    }

    const reader = res.body.getReader();
    const decoder = new TextDecoder("utf-8");
    let buffer = "";

    while (true) {
      const { done, value } = await reader.read();
      if (done) break;
      
      buffer += decoder.decode(value, { stream: true });
      const lines = buffer.split("\n\n");
      buffer = lines.pop() || ""; // Keep the incomplete line in the buffer

      for (const line of lines) {
        if (line.startsWith("data: ")) {
          let data;
          try {
            const dataStr = line.substring(6);
            data = JSON.parse(dataStr);
          } catch (e) {
            console.error("Error parsing SSE JSON:", e, line);
            continue;
          }
          onEvent(data);
        }
      }
    }
  } catch (err) {
    onError(err);
  }
}

export async function getConversationHistory(conversationId) {
  const res = await fetch(`${API_BASE}/api/history/${conversationId}`, {
    headers: { ...getAuthHeaders() }
  });
  if (!res.ok) throw new Error("Failed to fetch history");
  return res.json();
}

export async function listConversations() {
  const res = await fetch(`${API_BASE}/api/conversations`, {
    headers: { ...getAuthHeaders() }
  });
  if (!res.ok) throw new Error("Failed to list conversations");
  return res.json();
}

export async function healthCheck() {
  const res = await fetch(`${API_BASE}/api/health`);
  return res.ok;
}

export async function getDashboardData() {
  const res = await fetch(`${API_BASE}/api/dashboard`, {
    headers: { ...getAuthHeaders() }
  });
  if (!res.ok) throw new Error("Failed to fetch dashboard data");
  return res.json();
}
