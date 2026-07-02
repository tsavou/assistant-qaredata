"use client";

import { useState, useRef, useEffect, useCallback } from "react";
import { useRouter } from "next/navigation";
import Sidebar from "@/components/Sidebar";
import ChatInput from "@/components/ChatInput";
import ChatMessage from "@/components/ChatMessage";
import { streamChatMessage, getToken, listConversations, getConversationHistory } from "@/lib/api";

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
      let activeId = convId;

      try {
        let currentAssistantMsg = {
          role: "assistant",
          content: "",
          sources: [],
          tools_in_progress: [],
          chartData: null,
          timestamp: new Date().toISOString(),
        };

        // Add empty assistant message to UI
        const key = convId || "__pending__";
        setMessages((prev) => ({
          ...prev,
          [key]: [...(prev[key] || []), currentAssistantMsg],
        }));

        await streamChatMessage(
          text,
          convId,
          (event) => {
            if (event.type === "init") {
              const returnedId = event.conversation_id;
              if (!activeId) {
                // First event for a new conversation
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
                
                activeId = returnedId;
                setActiveConvId(returnedId);
              }
            } else if (event.type === "tool_start") {
              currentAssistantMsg = {
                ...currentAssistantMsg,
                tools_in_progress: [...currentAssistantMsg.tools_in_progress, { name: event.tool, status: "running" }]
              };
            } else if (event.type === "tool_end") {
              currentAssistantMsg = {
                ...currentAssistantMsg,
                tools_in_progress: currentAssistantMsg.tools_in_progress.map(t => 
                  t.name === event.tool ? { ...t, status: "done" } : t
                )
              };
            } else if (event.type === "chunk") {
              currentAssistantMsg = {
                ...currentAssistantMsg,
                content: currentAssistantMsg.content + event.content
              };
            } else if (event.type === "done") {
              currentAssistantMsg = {
                ...currentAssistantMsg,
                sources: event.sources,
                chartData: event.chart_data,
                tools_in_progress: [] // hide tools when done
              };
            } else if (event.type === "error") {
              throw new Error(event.message);
            }

            // Update the specific message in the list
            setMessages((prev) => {
              const targetKey = activeId || "__pending__";
              const msgs = [...(prev[targetKey] || [])];
              // replace the last message
              msgs[msgs.length - 1] = currentAssistantMsg;
              return { ...prev, [targetKey]: msgs };
            });
          },
          (err) => {
            throw err;
          }
        );

      } catch (err) {
        console.error("Chat error:", err);
        const errorMsg = {
          role: "assistant",
          content: `❌ **Une erreur s'est produite.**`,
          errorDetails: err.message || "Erreur inconnue. Veuillez vérifier que le serveur backend est fonctionnel.",
          timestamp: new Date().toISOString(),
        };
        const key = activeId || "__pending__";
        setMessages((prev) => {
          const msgs = [...(prev[key] || [])];
          // If we had a partial streaming message, append error, else create new
          if (msgs.length > 0 && msgs[msgs.length - 1].role === "assistant") {
            msgs[msgs.length - 1] = { 
              ...msgs[msgs.length - 1], 
              content: msgs[msgs.length - 1].content + "\n\n" + errorMsg.content,
              errorDetails: errorMsg.errorDetails
            };
          } else {
            msgs.push(errorMsg);
          }
          return { ...prev, [key]: msgs };
        });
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
                  tools_in_progress={msg.tools_in_progress}
                  errorDetails={msg.errorDetails}
                  isTyping={isLoading && i === activeMessages.length - 1 && msg.role === "assistant"}
                />
              ))}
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
