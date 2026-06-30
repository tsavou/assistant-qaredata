"use client";

import { useState } from "react";

/**
 * Renders a single chat message (user or assistant) with optional source citations.
 */
export default function ChatMessage({ role, content, sources, chartData, timestamp }) {
  const [showSources, setShowSources] = useState(false);

  // Simple markdown-like rendering (bold, lists, line breaks)
  const renderContent = (text) => {
    if (!text) return null;

    // Remove chart blocks from display text
    const cleanedText = text.replace(/```chart\s*\n?[\s\S]*?\n?```/g, "").trim();

    // Split by double newlines for paragraphs
    const paragraphs = cleanedText.split(/\n{2,}/);

    return paragraphs.map((para, i) => {
      // Check if it's a list
      const lines = para.split("\n");
      const isList = lines.every(
        (l) => l.trim().startsWith("- ") || l.trim().startsWith("• ") || /^\d+[\.\)]\s/.test(l.trim()) || l.trim() === ""
      );

      if (isList) {
        const items = lines.filter(
          (l) => l.trim().startsWith("- ") || l.trim().startsWith("• ") || /^\d+[\.\)]\s/.test(l.trim())
        );
        return (
          <ul key={i}>
            {items.map((item, j) => (
              <li key={j} dangerouslySetInnerHTML={{ __html: formatInline(item.replace(/^[-•]\s*/, "").replace(/^\d+[\.\)]\s*/, "")) }} />
            ))}
          </ul>
        );
      }

      // Regular paragraph
      return (
        <p key={i} dangerouslySetInnerHTML={{ __html: formatInline(para.replace(/\n/g, "<br/>")) }} />
      );
    });
  };

  // Inline formatting: **bold**, `code`, 🔴/🟢 badges
  const formatInline = (text) => {
    return text
      .replace(/\*\*(.*?)\*\*/g, "<strong>$1</strong>")
      .replace(/`(.*?)`/g, "<code>$1</code>")
      .replace(
        /🔴\s*(EN RETARD[^<\n]*)/g,
        '<span class="alert-badge danger">🔴 $1</span>'
      )
      .replace(
        /🟢\s*(À jour[^<\n]*)/g,
        '<span class="alert-badge success">🟢 $1</span>'
      )
      .replace(
        /⚠️\s*(INDÉTERMINÉ[^<\n]*)/g,
        '<span class="alert-badge warning">⚠️ $1</span>'
      );
  };

  const timeStr = timestamp
    ? new Date(timestamp).toLocaleTimeString("fr-FR", { hour: "2-digit", minute: "2-digit" })
    : null;

  return (
    <div className={`message ${role}`}>
      <div className="message-avatar">
        {role === "user" ? "Vous" : "AI"}
      </div>
      <div>
        <div className="message-bubble">
          {renderContent(content)}

          {/* Chart visualization */}
          {chartData && <ChartDisplay data={chartData} />}

          {/* Source citations toggle */}
          {sources && sources.length > 0 && (
            <>
              <button
                className="sources-toggle"
                onClick={() => setShowSources(!showSources)}
              >
                📎 {sources.length} source{sources.length > 1 ? "s" : ""} {showSources ? "▲" : "▼"}
              </button>
              {showSources && (
                <div className="sources-panel">
                  {sources.map((src, i) => (
                    <div key={i} className="source-item">
                      <span className="source-tool-name">{src.tool}:</span>
                      <span>{src.data_preview}</span>
                    </div>
                  ))}
                </div>
              )}
            </>
          )}
        </div>
        {timeStr && <div className="message-time">{timeStr}</div>}
      </div>
    </div>
  );
}

/**
 * Simple bar/pie chart rendered with pure CSS.
 */
function ChartDisplay({ data }) {
  if (!data) return null;
  const { chart_type, title, labels = [], values = [] } = data;
  const maxVal = Math.max(...values, 1);

  if (chart_type === "bar" || !chart_type) {
    return (
      <div className="chart-container">
        {title && <div className="chart-title">{title}</div>}
        <div className="chart-bar-group">
          {labels.map((label, i) => (
            <div key={i} className="chart-bar-row">
              <span className="chart-bar-label" title={label}>{label}</span>
              <div className="chart-bar-track">
                <div
                  className={`chart-bar-fill color-${i % 6}`}
                  style={{ width: `${(values[i] / maxVal) * 100}%` }}
                >
                  {values[i]}
                </div>
              </div>
            </div>
          ))}
        </div>
      </div>
    );
  }

  if (chart_type === "pie") {
    const total = values.reduce((a, b) => a + b, 0) || 1;
    const colors = ["#6366f1", "#10b981", "#f59e0b", "#ef4444", "#3b82f6", "#8b5cf6"];
    let cumulative = 0;
    const segments = values.map((v, i) => {
      const start = cumulative;
      cumulative += (v / total) * 360;
      return { start, end: cumulative, color: colors[i % colors.length] };
    });
    const conicGradient = segments
      .map((s) => `${s.color} ${s.start}deg ${s.end}deg`)
      .join(", ");

    return (
      <div className="chart-container">
        {title && <div className="chart-title">{title}</div>}
        <div className="chart-pie-container">
          <div
            className="chart-pie"
            style={{ background: `conic-gradient(${conicGradient})` }}
          />
          <div className="chart-legend">
            {labels.map((label, i) => (
              <div key={i} className="chart-legend-item">
                <span
                  className="chart-legend-dot"
                  style={{ background: colors[i % colors.length] }}
                />
                {label}: {values[i]} ({Math.round((values[i] / total) * 100)}%)
              </div>
            ))}
          </div>
        </div>
      </div>
    );
  }

  return null;
}
