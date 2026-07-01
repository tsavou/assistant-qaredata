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

import { PieChart, Pie, Cell, Tooltip as RechartsTooltip, ResponsiveContainer, BarChart, Bar, XAxis, YAxis, CartesianGrid } from "recharts";

/**
 * Chart rendered with Recharts.
 */
function ChartDisplay({ data }) {
  if (!data) return null;
  const { chart_type, title, labels = [], values = [] } = data;

  if (labels.length === 0 || values.length === 0) return null;

  // Format data for recharts
  const chartData = labels.map((label, i) => ({
    name: label,
    value: values[i]
  }));

  const COLORS = ['#6366f1', '#10b981', '#f59e0b', '#ef4444', '#3b82f6', '#8b5cf6'];

  const CustomTooltip = ({ active, payload, label }) => {
    if (active && payload && payload.length) {
      return (
        <div style={{ background: "var(--bg-card)", border: "1px solid var(--border)", padding: "10px", borderRadius: "8px" }}>
          <p style={{ margin: 0, color: "var(--text-secondary)" }}>{payload[0].name || label}</p>
          <p style={{ margin: 0, color: "var(--text-primary)", fontWeight: "bold" }}>{payload[0].value}</p>
        </div>
      );
    }
    return null;
  };

  if (chart_type === "bar" || !chart_type) {
    return (
      <div className="chart-container" style={{ height: 350 }}>
        {title && <div className="chart-title">{title}</div>}
        <ResponsiveContainer width="100%" height="85%">
          <BarChart data={chartData} layout="vertical" margin={{ top: 5, right: 30, left: 20, bottom: 5 }}>
            <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.1)" horizontal={false} />
            <XAxis type="number" stroke="var(--text-muted)" />
            <YAxis dataKey="name" type="category" width={100} stroke="var(--text-muted)" tick={{fill: "var(--text-secondary)", fontSize: 12}} />
            <RechartsTooltip content={<CustomTooltip />} />
            <Bar dataKey="value" radius={[0, 4, 4, 0]}>
              {chartData.map((entry, index) => (
                <Cell key={`cell-${index}`} fill={COLORS[index % COLORS.length]} />
              ))}
            </Bar>
          </BarChart>
        </ResponsiveContainer>
      </div>
    );
  }

  if (chart_type === "pie") {
    return (
      <div className="chart-container" style={{ height: 350 }}>
        {title && <div className="chart-title">{title}</div>}
        <ResponsiveContainer width="100%" height="85%">
          <PieChart>
            <Pie
              data={chartData}
              cx="50%"
              cy="50%"
              innerRadius={60}
              outerRadius={100}
              paddingAngle={5}
              dataKey="value"
              label={({ name, percent }) => `${name} ${(percent * 100).toFixed(0)}%`}
              labelLine={{ stroke: "var(--text-muted)" }}
            >
              {chartData.map((entry, index) => (
                <Cell key={`cell-${index}`} fill={COLORS[index % COLORS.length]} />
              ))}
            </Pie>
            <RechartsTooltip content={<CustomTooltip />} />
          </PieChart>
        </ResponsiveContainer>
      </div>
    );
  }

  return null;
}
