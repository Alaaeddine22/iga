import { useState, useRef, useEffect } from 'react'
import ChatWindow from './components/ChatWindow'
import Sidebar from './components/Sidebar'
import NeuralBackground from './components/NeuralBackground'
import FileUpload from './components/FileUpload'

const API_BASE = 'http://localhost:8000/api'

export default function App() {
  const [messages, setMessages]         = useState([])
  const [sessionId, setSessionId]       = useState(null)
  const [isThinking, setIsThinking]     = useState(false)
  const [memoryStats, setMemoryStats]   = useState({ short_term_count: 0, long_term_count: 0, episodic_count: 0 })
  const [agentInfo, setAgentInfo]       = useState(null)
  const [agiStatus, setAgiStatus]       = useState(null)
  const [sidebarOpen, setSidebarOpen]   = useState(true)
  const [lastSteps, setLastSteps]       = useState([])
  const [goals, setGoals]               = useState({ total: 0, active: 0, completed: 0, goals: [] })
  const [showFileUpload, setShowFileUpload] = useState(false)
  const [modelStatus, setModelStatus]   = useState({ ready: false, phase: 'starting', message: 'Connecting to server…' })

  useEffect(() => {
    // Poll model status until ready
    const pollStatus = async () => {
      try {
        const res = await fetch(`${API_BASE}/status`)
        if (res.ok) {
          const data = await res.json()
          setModelStatus(data)
          if (!data.ready) return false
          return true
        }
      } catch { /* server not up yet */ }
      return false
    }

    const interval = setInterval(async () => {
      const ready = await pollStatus()
      if (ready) {
        clearInterval(interval)
        fetch(`${API_BASE}/agent/info`).then(r => r.json()).then(setAgentInfo).catch(() => {})
        fetchMemoryStats()
        fetchAgiStatus()
        fetchGoals()
      }
    }, 2000)

    // Also try right away
    pollStatus()

    // AGI status refresh
    const agiInterval = setInterval(fetchAgiStatus, 20000)
    return () => { clearInterval(interval); clearInterval(agiInterval) }
  }, [])

  const fetchMemoryStats = () => fetch(`${API_BASE}/memory/stats`).then(r => r.json()).then(setMemoryStats).catch(() => {})
  const fetchAgiStatus   = () => fetch(`${API_BASE}/agi/status`).then(r => r.json()).then(setAgiStatus).catch(() => {})
  const fetchGoals       = () => fetch(`${API_BASE}/goals`).then(r => r.json()).then(setGoals).catch(() => {})

  const sendMessage = async (text) => {
    if (!text.trim() || isThinking) return
    setMessages(prev => [...prev, { role: 'user', content: text, ts: Date.now() }])
    setIsThinking(true)
    setLastSteps([])

    try {
      const res = await fetch(`${API_BASE}/chat`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ message: text, session_id: sessionId }),
      })
      if (!res.ok) throw new Error(`HTTP ${res.status}`)
      const data = await res.json()
      if (!sessionId) setSessionId(data.session_id)

      setMessages(prev => [...prev, {
        role: 'assistant', content: data.response,
        tool_used: data.tool_used, processing_time: data.processing_time,
        steps_count: data.steps_count, memory_used: data.memory_used,
        is_complex: data.is_complex, plan: data.plan,
        domain: data.domain, quality: data.quality,
        goal_detected: data.goal_detected, kt_used: data.kt_used,
        ts: Date.now(),
      }])
      setLastSteps(data.plan || [])
      fetchMemoryStats(); fetchGoals(); fetchAgiStatus()

    } catch (err) {
      setMessages(prev => [...prev, {
        role: 'error',
        content: `⚠️ Connection error: ${err.message}. Start backend: uvicorn api.main:app --reload`,
        ts: Date.now(),
      }])
    } finally {
      setIsThinking(false)
    }
  }

  const handleFileAnalysis = (analysis) => {
    if (analysis) {
      setMessages(prev => [...prev, {
        role: 'assistant', content: analysis,
        tool_used: 'file_analysis', processing_time: null,
        ts: Date.now(),
      }])
    }
    setShowFileUpload(false)
  }

  const clearMemory = async () => {
    await fetch(`${API_BASE}/memory`, { method: 'DELETE' })
    fetchMemoryStats()
  }

  const addGoal = async (desc) => {
    await fetch(`${API_BASE}/goals`, {
      method: 'POST', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ description: desc }),
    })
    fetchGoals()
  }

  return (
    <div className="app-shell">
      <NeuralBackground />

      {/* File Upload Modal */}
      {showFileUpload && (
        <FileUpload onAnalysis={handleFileAnalysis} onClose={() => setShowFileUpload(false)} />
      )}

      {/* Header */}
      <header className="top-bar">
        <button className="sidebar-toggle" onClick={() => setSidebarOpen(o => !o)}>
          <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
            <line x1="3" y1="6" x2="21" y2="6"/><line x1="3" y1="12" x2="21" y2="12"/>
            <line x1="3" y1="18" x2="21" y2="18"/>
          </svg>
        </button>
        <div className="logo">
          <span className="logo-icon">🧠</span>
          <span className="logo-text">AGI<span className="logo-accent">Agent</span></span>
        </div>
        <div className="top-bar-center">
          <span className="agi-count">
            {agiStatus ? Object.keys(agiStatus).length : 0} / 10 AGI Characteristics Active
          </span>
        </div>
        <div className="top-bar-badges">
          {agentInfo && (
            <span className={`badge ${agentInfo.brain?.mode === 'offline' ? 'badge-error' : 'badge-success'}`}>
              ● {agentInfo.brain?.mode || 'loading'}
            </span>
          )}
          <span className="badge badge-muted">v2.0</span>
        </div>
      </header>

      {/* Model loading banner */}
      {!modelStatus.ready && (
        <div className="loading-banner">
          <span className="loading-spinner-sm">⟳</span>
          <span>{modelStatus.message}</span>
          {modelStatus.phase === 'loading_brain' && (
            <span className="loading-sub"> First run downloads ~250MB — one time only</span>
          )}
        </div>
      )}

      <div className="main-layout">
        <aside className={`sidebar-wrapper ${sidebarOpen ? 'open' : 'closed'}`}>
          <Sidebar
            memoryStats={memoryStats} agentInfo={agentInfo}
            agiStatus={agiStatus} goals={goals}
            lastSteps={lastSteps} onClearMemory={clearMemory}
            onAddGoal={addGoal} messages={messages}
          />
        </aside>
        <main className="chat-area">
          <ChatWindow
            messages={messages} isThinking={isThinking}
            onSend={sendMessage} onFileUpload={() => setShowFileUpload(true)}
          />
        </main>
      </div>
    </div>
  )
}
