"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { removeToken, getToken, getMe } from "@/lib/api";
import { useEffect, useState } from "react";

/**
 * Sidebar with branding, navigation, new-chat button, and conversation history list.
 */
export default function Sidebar({
  conversations = [],
  activeId,
  onSelectConversation,
  onNewChat,
}) {
  const pathname = usePathname();
  const router = useRouter();
  const [isAuthenticated, setIsAuthenticated] = useState(false);
  const [username, setUsername] = useState(null);

  useEffect(() => {
    const token = getToken();
    setIsAuthenticated(!!token);
    if (token) {
      getMe().then((data) => setUsername(data.username)).catch(() => {});
    }
  }, []);

  const handleLogout = () => {
    removeToken();
    router.push("/login");
  };

  return (
    <aside className="sidebar" id="sidebar">
      {/* Header */}
      <div className="sidebar-header">
        <div className="sidebar-logo">Q</div>
        <div>
          <div className="sidebar-title">QareData</div>
          <div className="sidebar-subtitle">Assistant IA</div>
        </div>
      </div>

      {/* Navigation */}
      <div className="sidebar-nav" style={{ padding: "1rem", display: "flex", gap: "0.5rem" }}>
        <Link 
          href="/" 
          style={{ flex: 1, textAlign: "center", padding: "0.5rem", borderRadius: "8px", background: pathname === "/" ? "rgba(255,255,255,0.1)" : "transparent", color: pathname === "/" ? "white" : "var(--text-muted)" }}
        >
          💬 Chat
        </Link>
        <Link 
          href="/dashboard" 
          style={{ flex: 1, textAlign: "center", padding: "0.5rem", borderRadius: "8px", background: pathname === "/dashboard" ? "rgba(255,255,255,0.1)" : "transparent", color: pathname === "/dashboard" ? "white" : "var(--text-muted)" }}
        >
          📊 Dashboard
        </Link>
      </div>

      {/* New Chat (Only if on chat page) */}
      {pathname === "/" && onNewChat && (
        <button className="new-chat-btn" onClick={onNewChat} id="new-chat-btn">
          ＋ Nouvelle conversation
        </button>
      )}

      {/* Conversations */}
      <div className="sidebar-conversations">
        {pathname === "/" && conversations.length > 0 && (
          <div className="sidebar-section-label">Historique</div>
        )}
        {pathname === "/" && conversations.map((conv) => (
          <div
            key={conv.id}
            className={`conversation-item ${conv.id === activeId ? "active" : ""}`}
            onClick={() => onSelectConversation(conv.id)}
            title={conv.title}
          >
            <span className="conversation-item-icon">💬</span>
            {conv.title || "Conversation"}
          </div>
        ))}
      </div>

      {/* Footer Auth */}
      {isAuthenticated ? (
        <div style={{ padding: "1rem", borderTop: "1px solid var(--border)", display: "flex", justifyContent: "space-between", alignItems: "center" }}>
          <span style={{ fontSize: "0.8rem", color: "var(--success)" }}>🟢 {username ? username : "Connecté"}</span>
          <button onClick={handleLogout} style={{ background: "transparent", border: "none", color: "var(--text-muted)", cursor: "pointer", fontSize: "0.8rem" }}>
            Déconnexion
          </button>
        </div>
      ) : (
        <div style={{ padding: "1rem", borderTop: "1px solid var(--border)" }}>
          <Link href="/login" style={{ display: "block", textAlign: "center", background: "var(--bg-glass)", padding: "0.5rem", borderRadius: "8px", color: "white", fontSize: "0.85rem" }}>
            Se connecter
          </Link>
        </div>
      )}
    </aside>
  );
}
