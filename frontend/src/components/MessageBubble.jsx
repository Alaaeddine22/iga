import { useState } from 'react'

// Domain icons
const DOMAIN_ICONS = {
  cybersecurity: '🔒', machine_learning: '🤖', mathematics: '📐',
  programming: '💻', physics: '⚛️', biology: '🧬', economics: '📈',
  reasoning: '🧠', data_science: '📊', philosophy: '🔮',
  networking: '🌐', medicine: '🏥', language: '💬', general: '💡',
}

// Quality to color
function qualityColor(q) {
  if (!q) return 'var(--text-muted)'
  if (q >= 0.85) return 'var(--green)'
  if (q >= 0.60) return 'var(--amber)'
  return 'var(--red)'
}

export default function MessageBubble({ message, index }) {
  const [expanded, setExpanded] = useState(false)
  const isUser      = message.role === 'user'
  const isError     = message.role === 'error'
  const isAssistant = message.role === 'assistant'

  return (
    <div
      className={`message-row ${isUser ? 'row-user' : 'row-ai'}`}
      style={{ animationDelay: `${index * 0.04}s` }}
    >
      {/* AI avatar */}
      {!isUser && <div className="avatar avatar-ai">🧠</div>}

      <div className={`bubble ${isUser ? 'bubble-user' : isError ? 'bubble-error' : 'bubble-ai'}`}>

        {/* Message text */}
        <div className="bubble-text">{message.content}</div>

        {/* AGI metadata badges */}
        {isAssistant && (
          <div className="bubble-meta">

            {/* Domain */}
            {message.domain && message.domain !== 'general' && (
              <span className="meta-badge badge-domain" title="Knowledge domain detected">
                {DOMAIN_ICONS[message.domain] || '🔷'} {message.domain}
              </span>
            )}

            {/* Tool used */}
            {message.tool_used && (
              <span className="meta-badge badge-tool">🔧 {message.tool_used}</span>
            )}

            {/* Knowledge transfer */}
            {message.kt_used && (
              <span className="meta-badge badge-kt" title="Cross-domain knowledge transfer applied">
                🔗 cross-domain
              </span>
            )}

            {/* Complex / planned */}
            {message.is_complex && (
              <span className="meta-badge badge-complex">📋 planned</span>
            )}

            {/* Goal detected */}
            {message.goal_detected && (
              <span className="meta-badge badge-goal" title={message.goal_detected}>
                🎯 goal saved
              </span>
            )}

            {/* Memory */}
            {message.memory_used > 0 && (
              <span className="meta-badge badge-memory">💾 {message.memory_used} memories</span>
            )}

            {/* Quality (self-reflection) */}
            {message.quality != null && (
              <span className="meta-badge" style={{ background: 'rgba(0,0,0,0.2)', color: qualityColor(message.quality) }}>
                ✦ {Math.round(message.quality * 100)}%
              </span>
            )}

            {/* Time */}
            {message.processing_time != null && (
              <span className="meta-badge badge-time">⚡ {message.processing_time}s</span>
            )}

            {/* Plan toggle */}
            {message.plan?.length > 0 && (
              <button className="meta-badge badge-plan" onClick={() => setExpanded(e => !e)}>
                {expanded ? '▲' : '▼'} {message.plan.length} steps
              </button>
            )}
          </div>
        )}

        {/* Plan steps */}
        {expanded && message.plan && (
          <div className="plan-steps">
            {message.plan.map((s, i) => (
              <div key={i} className="plan-step">
                <span className="step-num">{s.step || i + 1}</span>
                <span className="step-text">{s.action}</span>
              </div>
            ))}
          </div>
        )}
      </div>

      {/* User avatar */}
      {isUser && <div className="avatar avatar-user">👤</div>}
    </div>
  )
}
