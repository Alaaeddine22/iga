import { useState } from 'react'

// All 10 AGI characteristics with description
const AGI_CHARS = [
  { key: 'generalization',     icon: '🔄', label: 'Generalization',     num: 1 },
  { key: 'continual_learning', icon: '📚', label: 'Continual Learning', num: 2 },
  { key: 'causal_reasoning',   icon: '🧠', label: 'Causal Reasoning',   num: 3 },
  { key: 'planning',           icon: '📋', label: 'Planning',           num: 4 },
  { key: 'memory',             icon: '💾', label: 'Long-Term Memory',   num: 5 },
  { key: 'multi_modal',        icon: '👁️',  label: 'Multi-Modal',        num: 6 },
  { key: 'adaptability',       icon: '🌐', label: 'Adaptability',       num: 7 },
  { key: 'goal_oriented',      icon: '🎯', label: 'Goal-Oriented',      num: 8 },
  { key: 'self_reflection',    icon: '🪞', label: 'Self-Reflection',    num: 9 },
  { key: 'efficiency',         icon: '⚡', label: 'Efficiency',         num: 10 },
]

export default function Sidebar({
  memoryStats, agentInfo, agiStatus, goals,
  lastSteps, onClearMemory, onAddGoal, messages
}) {
  const [goalInput, setGoalInput] = useState('')
  const userCount = messages.filter(m => m.role === 'user').length
  const aiCount   = messages.filter(m => m.role === 'assistant').length
  const activeAgi = agiStatus ? Object.values(agiStatus).filter(v => v?.active).length : 0

  const handleAddGoal = () => {
    if (goalInput.trim()) {
      onAddGoal(goalInput.trim())
      setGoalInput('')
    }
  }

  return (
    <div className="sidebar">

      {/* Agent Status */}
      <div className="sidebar-card">
        <h3 className="sidebar-title">🤖 Agent Status</h3>
        <div className="info-row">
          <span className="info-label">Mode</span>
          <span className={`badge ${agentInfo?.brain?.mode === 'offline' ? 'badge-error' : 'badge-success'}`}>
            {agentInfo?.brain?.mode || '...'}
          </span>
        </div>
        <div className="info-row">
          <span className="info-label">Device</span>
          <span className="info-val">{agentInfo?.brain?.device?.toUpperCase() || '...'}</span>
        </div>
        <div className="info-row">
          <span className="info-label">Model</span>
          <span className="info-val info-val-sm">{agentInfo?.brain?.model?.split('/').pop() || '...'}</span>
        </div>
        <div className="info-row">
          <span className="info-label">AGI Active</span>
          <span className="info-val" style={{ color: 'var(--cyan)' }}>{activeAgi} / 10</span>
        </div>
      </div>

      {/* AGI Characteristics */}
      <div className="sidebar-card">
        <h3 className="sidebar-title">⚡ AGI Capabilities</h3>
        <div className="agi-list">
          {AGI_CHARS.map(c => {
            const data = agiStatus?.[c.key]
            const active = data?.active ?? false
            return (
              <div key={c.key} className={`agi-item ${active ? 'agi-active' : 'agi-inactive'}`} title={data?.detail || ''}>
                <span className="agi-num">{c.num}</span>
                <span className="agi-icon">{c.icon}</span>
                <span className="agi-label">{c.label}</span>
                <span className={`agi-dot ${active ? 'dot-on' : 'dot-off'}`} />
              </div>
            )
          })}
        </div>
      </div>

      {/* Memory */}
      <div className="sidebar-card">
        <h3 className="sidebar-title">💾 Memory</h3>
        <div className="memory-grid">
          <div className="memory-item">
            <div className="memory-num">{memoryStats.short_term_count}</div>
            <div className="memory-label">Short-Term</div>
          </div>
          <div className="memory-item">
            <div className="memory-num">{memoryStats.long_term_count}</div>
            <div className="memory-label">Long-Term</div>
          </div>
          <div className="memory-item">
            <div className="memory-num">{memoryStats.episodic_count}</div>
            <div className="memory-label">Episodes</div>
          </div>
        </div>
        <button className="clear-btn" onClick={onClearMemory}>🗑 Clear Memory</button>
      </div>

      {/* Goals */}
      <div className="sidebar-card">
        <h3 className="sidebar-title">🎯 Goals</h3>
        <div className="goals-summary">
          <span className="goal-stat"><b style={{ color: 'var(--cyan)' }}>{goals.active}</b> active</span>
          <span className="goal-stat"><b style={{ color: 'var(--green)' }}>{goals.completed}</b> done</span>
        </div>

        {goals.goals?.filter(g => g.status === 'active').slice(0, 3).map(g => (
          <div key={g.id} className="goal-item">
            <div className="goal-desc">{g.description.slice(0, 60)}{g.description.length > 60 ? '…' : ''}</div>
            <div className="goal-progress-bar">
              <div className="goal-progress-fill" style={{ width: `${g.progress}%` }} />
            </div>
            <div className="goal-progress-label">{g.progress}%</div>
          </div>
        ))}

        {/* Add goal */}
        <div className="goal-input-row">
          <input
            className="goal-input"
            placeholder="Add a goal..."
            value={goalInput}
            onChange={e => setGoalInput(e.target.value)}
            onKeyDown={e => e.key === 'Enter' && handleAddGoal()}
          />
          <button className="goal-add-btn" onClick={handleAddGoal}>+</button>
        </div>
      </div>

      {/* Session */}
      <div className="sidebar-card">
        <h3 className="sidebar-title">📊 Session</h3>
        <div className="info-row"><span className="info-label">Messages sent</span><span className="info-val">{userCount}</span></div>
        <div className="info-row"><span className="info-label">Agent replies</span><span className="info-val">{aiCount}</span></div>
      </div>

      {/* Tools */}
      <div className="sidebar-card">
        <h3 className="sidebar-title">🔧 Tools</h3>
        <div className="tools-list">
          {(agentInfo?.tools || ['calculator', 'python_exec', 'web_search', 'read_file', 'system_info']).map(t => (
            <span key={t} className="tool-tag">{t}</span>
          ))}
        </div>
      </div>

      {/* Last Plan */}
      {lastSteps.length > 0 && (
        <div className="sidebar-card">
          <h3 className="sidebar-title">📋 Last Plan</h3>
          {lastSteps.map((s, i) => (
            <div key={i} className="plan-item">
              <span className="plan-num">{s.step || i + 1}</span>
              <span className="plan-txt">{s.action}</span>
            </div>
          ))}
        </div>
      )}

      <div className="sidebar-footer">
        <p>AGI Agent v2.0 — 10 Characteristics</p>
        <p>PyTorch · FastAPI · React · FAISS</p>
      </div>
    </div>
  )
}
