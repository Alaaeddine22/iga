export default function ThinkingIndicator() {
  return (
    <div className="message-row row-ai thinking-row">
      <div className="avatar avatar-ai">🧠</div>
      <div className="bubble bubble-ai thinking-bubble">
        <div className="thinking-label">Agent is reasoning...</div>
        <div className="thinking-dots">
          <span className="dot dot-1" />
          <span className="dot dot-2" />
          <span className="dot dot-3" />
        </div>
        <div className="thinking-steps">
          <span>Memory retrieval</span>
          <span className="step-arrow">→</span>
          <span>Planning</span>
          <span className="step-arrow">→</span>
          <span>Tool use</span>
          <span className="step-arrow">→</span>
          <span>Response</span>
        </div>
      </div>
    </div>
  )
}
