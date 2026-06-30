"use client";

import { useState, useRef, useEffect } from "react";

/**
 * Auto-resizing textarea with send button.
 */
export default function ChatInput({ onSend, disabled }) {
  const [text, setText] = useState("");
  const textareaRef = useRef(null);

  // Auto-resize the textarea
  useEffect(() => {
    const el = textareaRef.current;
    if (el) {
      el.style.height = "auto";
      el.style.height = Math.min(el.scrollHeight, 120) + "px";
    }
  }, [text]);

  const handleSubmit = () => {
    const trimmed = text.trim();
    if (!trimmed || disabled) return;
    onSend(trimmed);
    setText("");
  };

  const handleKeyDown = (e) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      handleSubmit();
    }
  };

  return (
    <div className="chat-input-area">
      <div className="chat-input-wrapper">
        <textarea
          ref={textareaRef}
          className="chat-input"
          rows={1}
          value={text}
          onChange={(e) => setText(e.target.value)}
          onKeyDown={handleKeyDown}
          placeholder="Posez votre question sur la maintenance…"
          disabled={disabled}
          id="chat-input"
        />
        <button
          className="chat-send-btn"
          onClick={handleSubmit}
          disabled={disabled || !text.trim()}
          aria-label="Envoyer"
          id="send-button"
        >
          ➤
        </button>
      </div>
      <p className="chat-input-hint">
        Appuyez sur Entrée pour envoyer · Shift+Entrée pour un retour à la ligne
      </p>
    </div>
  );
}
