"use client";

/**
 * Sidebar with branding, new-chat button, and conversation history list.
 */
export default function Sidebar({
  conversations,
  activeId,
  onSelectConversation,
  onNewChat,
}) {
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

      {/* New Chat */}
      <button className="new-chat-btn" onClick={onNewChat} id="new-chat-btn">
        ＋ Nouvelle conversation
      </button>

      {/* Conversations */}
      <div className="sidebar-conversations">
        {conversations.length > 0 && (
          <div className="sidebar-section-label">Historique</div>
        )}
        {conversations.map((conv) => (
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
    </aside>
  );
}
