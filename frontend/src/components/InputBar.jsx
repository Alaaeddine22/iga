import { useState, useRef, useEffect } from 'react'
import VoiceInput from './VoiceInput'

export default function InputBar({ onSend, isThinking, onFileUpload }) {
  const [text, setText]   = useState('')
  const textareaRef       = useRef(null)

  useEffect(() => {
    const el = textareaRef.current
    if (el) {
      el.style.height = 'auto'
      el.style.height = Math.min(el.scrollHeight, 200) + 'px'
    }
  }, [text])

  const handleSend = () => {
    const trimmed = text.trim()
    if (!trimmed || isThinking) return
    onSend(trimmed)
    setText('')
    if (textareaRef.current) textareaRef.current.style.height = 'auto'
  }

  const handleKey = e => {
    if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); handleSend() }
  }

  const handleTranscribed = (t) => {
    setText(t)
    textareaRef.current?.focus()
  }

  return (
    <div className="input-bar">
      <div className="input-container">
        <textarea
          ref={textareaRef}
          className="chat-input"
          placeholder={isThinking ? 'Agent is thinking…' : 'Ask anything — search, calculate, run code, or speak…'}
          value={text}
          onChange={e => setText(e.target.value)}
          onKeyDown={handleKey}
          disabled={isThinking}
          rows={1}
        />

        <div className="input-actions">
          {/* File upload button */}
          <button
            className="action-icon-btn"
            onClick={onFileUpload}
            disabled={isThinking}
            title="Upload image or file"
          >
            📎
          </button>

          {/* Voice recording */}
          <VoiceInput onTranscribed={handleTranscribed} disabled={isThinking} />

          {/* Send */}
          <button
            className={`send-btn ${text.trim() && !isThinking ? 'send-active' : ''}`}
            onClick={handleSend}
            disabled={!text.trim() || isThinking}
          >
            {isThinking ? (
              <span className="send-spinner">⟳</span>
            ) : (
              <svg width="18" height="18" viewBox="0 0 24 24" fill="currentColor">
                <path d="M2.01 21L23 12 2.01 3 2 10l15 2-15 2z"/>
              </svg>
            )}
          </button>
        </div>
      </div>
      <p className="input-hint">Enter to send · Shift+Enter for new line · 🎙️ Voice · 📎 Files</p>
    </div>
  )
}
