import { useEffect, useRef } from 'react'
import MessageBubble from './MessageBubble'
import ThinkingIndicator from './ThinkingIndicator'
import InputBar from './InputBar'

export default function ChatWindow({ messages, isThinking, onSend, onFileUpload }) {
  const bottomRef = useRef(null)

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages, isThinking])

  return (
    <div className="chat-window">
      {/* Messages area */}
      <div className="messages-area">
        {messages.length === 0 && (
          <div className="empty-state">
            <div className="empty-icon">🧠</div>
            <h2 className="empty-title">AGI Agent Ready</h2>
            <p className="empty-sub">I can reason, use tools, remember conversations, and plan complex tasks.</p>
            <div className="suggested-prompts">
              {[
                'What is machine learning?',
                'Calculate 25 * 4 + 100',
                'Search for latest AI news',
                'Show my system info',
              ].map(p => (
                <button key={p} className="suggested-btn" onClick={() => onSend(p)}>
                  {p}
                </button>
              ))}
            </div>
          </div>
        )}

        {messages.map((msg, i) => (
          <MessageBubble key={i} message={msg} index={i} />
        ))}

        {isThinking && <ThinkingIndicator />}
        <div ref={bottomRef} />
      </div>

      {/* Input bar */}
      <InputBar onSend={onSend} isThinking={isThinking} onFileUpload={onFileUpload} />
    </div>
  )
}
