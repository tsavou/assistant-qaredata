"use client";

import { useState } from "react";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import rehypeRaw from "rehype-raw";

/**
 * Renders a single chat message (user or assistant) with optional source citations.
 */
export default function ChatMessage({ role, content, sources, chartData, timestamp, tools_in_progress, errorDetails, isTyping }) {
  const [showSources, setShowSources] = useState(false);
  const [showTools, setShowTools] = useState(true);

  // Markdown rendering
  const renderContent = (text) => {
    if (!text) return null;

    // Remove chart blocks from display text
    let cleanedText = text.replace(/```chart\s*\n?[\s\S]*?\n?```/g, "").trim();
    cleanedText = formatInline(cleanedText);

    return (
      <div className="markdown-body">
        <ReactMarkdown 
          remarkPlugins={[remarkGfm]} 
          rehypePlugins={[rehypeRaw]}
        >
          {cleanedText}
        </ReactMarkdown>
      </div>
    );
  };

  // Inline formatting for custom badges
  const formatInline = (text) => {
    return text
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
          {/* Tools in progress accordion */}
          {tools_in_progress && tools_in_progress.length > 0 && (
            <div className="tools-accordion">
              <button 
                className="tools-toggle"
                onClick={() => setShowTools(!showTools)}
              >
                <span className="tools-spinner">⚙️</span> L'IA réfléchit... {showTools ? "▲" : "▼"}
              </button>
              {showTools && (
                <div className="tools-list">
                  {tools_in_progress.map((t, idx) => (
                    <div key={idx} className={`tool-item ${t.status}`}>
                      <span className="tool-icon">{t.status === 'running' ? '🔄' : '✅'}</span>
                      <span className="tool-name">Appel de l'outil : <code>{t.name}</code></span>
                    </div>
                  ))}
                </div>
              )}
            </div>
          )}

          {renderContent(content)}
          
          {/* Typing indicator BEFORE content starts */}
          {isTyping && !content && (
            <div className="typing-dots-inline">
              <span />
              <span />
              <span />
            </div>
          )}

          {/* Error Details */}
          {errorDetails && (
            <details className="error-details">
              <summary>Détails de l'erreur</summary>
              <pre>{errorDetails}</pre>
            </details>
          )}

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
