"use client";

import { useState, useRef, useEffect, useCallback } from "react";
import { useRouter } from "next/navigation";
import Sidebar from "@/components/Sidebar";
import ChatInput from "@/components/ChatInput";
import ChatMessage from "@/components/ChatMessage";
import { sendChatMessage, getToken, listConversations, getConversationHistory } from "@/lib/api";

const SUGGESTED_QUESTIONS = [
  {
    icon: "🏢",
    text: "Quels sont les équipements de la copropriété Blanchemaille ?",
  },
  {
    icon: "🔧",
    text: "Y a-t-il des maintenances en retard sur le site Blanchemaille ?",
  },
  {
    icon: "👷",
    text: "Quel prestataire intervient sur les équipements incendie ?",
  },
  {
    icon: "📊",
    text: "Donne-moi un résumé de l'état de maintenance de Blanchemaille.",
  },
  {
    icon: "🔥",
    text: "Quelles sont les fréquences de maintenance pour la sécurité incendie ?",
  },
  {
    icon: "📋",
    text: "Quels sont les bâtiments / copropriétés disponibles ?",
  },
];

export default function ChatPage() {
  const router = useRouter();
  // ── State ────────────────────────────────────────────────────────
  const [conversations, setConversations] = useState([]);
  const [activeConvId, setActiveConvId] = useState(null);
  const [messages, setMessages] = useState({}); // { convId: [msg, …] }
  const [isLoading, setIsLoading] = useState(false);
  const messagesEndRef = useRef(null);

  // Auth Check & Load Conversations
  useEffect(() => {
    if (!getToken()) {
      router.push("/login");
    } else {
      listConversations()
        .then((data) => {
          const sorted = data.sort((a, b) => {
            const dateA = a.last_updated ? new Date(a.last_updated).getTime() : 0;
            const dateB = b.last_updated ? new Date(b.last_updated).getTime() : 0;
            return dateB - dateA;
          });
          const formatted = sorted.map((c) => ({
            id: c.conversation_id,
            title: c.title || `Conversation ${c.conversation_id.slice(0, 6)}`
          }));
          setConversations(formatted);
        })
        .catch((err) => console.error("Failed to load conversations", err));
    }
  }, [router]);

  // Load conversation history when a conversation is selected
  useEffect(() => {
    if (activeConvId && !messages[activeConvId]) {
      setIsLoading(true);
      getConversationHistory(activeConvId)
        .then((data) => {
          setMessages((prev) => ({
            ...prev,
            [activeConvId]: data.turns.map(turn => ({
              role: turn.role,
              content: turn.content,
              timestamp: turn.timestamp,
            })),
          }));
        })
        .catch((err) => console.error("Failed to load history", err))
        .finally(() => setIsLoading(false));
    }
  }, [activeConvId, messages]);

  // Scroll to bottom when messages change
  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, activeConvId, isLoading]);

  // ── Helpers ──────────────────────────────────────────────────────

  const activeMessages = activeConvId
    ? messages[activeConvId] || []
    : messages["__pending__"] || [];

  const startNewChat = useCallback(() => {
    setActiveConvId(null);
  }, []);

  const selectConversation = useCallback((id) => {
    setActiveConvId(id);
  }, []);

  // ── Send message ─────────────────────────────────────────────────

  const handleSend = useCallback(
    async (text) => {
      const convId = activeConvId;
      const now = new Date().toISOString();

      // User message
      const userMsg = { role: "user", content: text, timestamp: now };

      // Optimistically add user message
      setMessages((prev) => {
        const key = convId || "__pending__";
        return { ...prev, [key]: [...(prev[key] || []), userMsg] };
      });
      setIsLoading(true);

      try {
        const data = await sendChatMessage(text, convId);
        const returnedId = data.conversation_id;

        // If this was a new conversation, register it
        if (!convId) {
          setConversations((prev) => [
            { id: returnedId, title: text.slice(0, 50) },
            ...prev,
          ]);
          // Move pending messages to the real conversation
          setMessages((prev) => {
            const pending = prev["__pending__"] || [];
            const { __pending__, ...rest } = prev;
            return { ...rest, [returnedId]: pending };
          });
        }

        setActiveConvId(returnedId);

        // Assistant message
        const assistantMsg = {
          role: "assistant",
          content: data.response,
          sources: data.sources,
          chartData: data.chart_data,
          timestamp: new Date().toISOString(),
        };

        setMessages((prev) => ({
          ...prev,
          [returnedId]: [...(prev[returnedId] || []), assistantMsg],
        }));
      } catch (err) {
        console.error("Chat error:", err);
        const errorMsg = {
          role: "assistant",
          content: `❌ **Erreur :** ${err.message}\n\nVeuillez vérifier que le serveur backend est lancé sur \`http://localhost:8000\`.`,
          timestamp: new Date().toISOString(),
        };
        const key = convId || "__pending__";
        setMessages((prev) => ({
          ...prev,
          [key]: [...(prev[key] || []), errorMsg],
        }));
        // If new conv that errored, still set it
        if (!convId) {
          const tempId = "error-" + Date.now();
          setConversations((prev) => [
            { id: tempId, title: text.slice(0, 50) },
            ...prev,
          ]);
          setMessages((prev) => {
            const pending = prev["__pending__"] || [];
            const { __pending__, ...rest } = prev;
            return { ...rest, [tempId]: pending };
          });
          setActiveConvId(tempId);
        }
      } finally {
        setIsLoading(false);
      }
    },
    [activeConvId]
  );

  // ── Render ───────────────────────────────────────────────────────

  const showWelcome = activeMessages.length === 0 && !isLoading;

  return (
    <div className="app-layout">
      {/* Sidebar */}
      <Sidebar
        conversations={conversations}
        activeId={activeConvId}
        onSelectConversation={selectConversation}
        onNewChat={startNewChat}
      />

      {/* Main chat area */}
      <main className="main-content">
        {/* Header bar */}
        <div className="chat-header">
          <h1 className="chat-header-title">
            {activeConvId
              ? conversations.find((c) => c.id === activeConvId)?.title ||
              "Conversation"
              : "Nouvelle conversation"}
          </h1>
          <div className="chat-header-status">
            <span className="status-dot" />
            En ligne
          </div>
        </div>

        {/* Messages / Welcome */}
        <div className="messages-container" id="messages-container">
          {showWelcome ? (
            <div className="welcome-screen">
              <div className="welcome-icon">🏗️</div>
              <h2 className="welcome-title">
                Bienvenue sur QareData AI
              </h2>
              <p className="welcome-subtitle">
                Je suis votre assistant intelligent de maintenance immobilière.
                Posez-moi une question sur vos copropriétés, équipements,
                interventions ou prestataires.
              </p>
              <div className="suggestions">
                {SUGGESTED_QUESTIONS.map((q, i) => (
                  <button
                    key={i}
                    className="suggestion-card"
                    onClick={() => handleSend(q.text)}
                    id={`suggestion-${i}`}
                  >
                    <div className="suggestion-card-icon">{q.icon}</div>
                    {q.text}
                  </button>
                ))}
              </div>
            </div>
          ) : (
            <>
              {activeMessages.map((msg, i) => (
                <ChatMessage
                  key={i}
                  role={msg.role}
                  content={msg.content}
                  sources={msg.sources}
                  chartData={msg.chartData}
                  timestamp={msg.timestamp}
                />
              ))}
              {isLoading && (
                <div className="typing-indicator">
                  <div className="message-avatar" style={{
                    background: "linear-gradient(135deg, #10b981, #059669)",
                    color: "white",
                    width: 32, height: 32, borderRadius: 8,
                    display: "flex", alignItems: "center", justifyContent: "center",
                    fontSize: "0.8rem", fontWeight: 600, flexShrink: 0,
                  }}>
                    AI
                  </div>
                  <div className="typing-dots">
                    <span />
                    <span />
                    <span />
                  </div>
                </div>
              )}
              <div ref={messagesEndRef} />
            </>
          )}
        </div>

        {/* Input */}
        <ChatInput onSend={handleSend} disabled={isLoading} />
      </main>
    </div>
  );
}
