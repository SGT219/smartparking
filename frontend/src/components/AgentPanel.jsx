import React, { useState, useRef, useEffect } from 'react'
import { useAuth } from '../context/auth'

const API = '/api'

export default function AgentPanel() {
  const { user } = useAuth()
  const [messages, setMessages] = useState([
    { role: 'bot', text: '你好！我是 SmartPark 智能助手。有什么可以帮你的？' }
  ])
  const [input, setInput] = useState('')
  const [sending, setSending] = useState(false)
  const bottomRef = useRef(null)

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages])

  const send = async () => {
    const text = input.trim()
    if (!text || sending) return
    const userMsg = { role: 'user', text }
    setMessages(prev => [...prev, userMsg])
    setInput('')
    setSending(true)

    try {
      const res = await fetch(`${API}/chat`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ message: text, plate: user?.plate })
      })
      const data = await res.json()
      setMessages(prev => [...prev, { role: 'bot', text: data.reply || '收到，请稍候...' }])
    } catch {
      setMessages(prev => [...prev, { role: 'bot', text: '抱歉，助手暂时不可用' }])
    } finally {
      setSending(false)
    }
  }

  const handleKey = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault()
      send()
    }
  }

  return (
    <div style={{ display: 'flex', flexDirection: 'column', height: '100%' }}>
      {/* Header */}
      <div style={{
        display: 'flex', alignItems: 'center', gap: 10, padding: '12px 14px',
        borderBottom: '1px solid rgba(255,255,255,0.06)', flexShrink: 0
      }}>
        <div style={{
          width: 30, height: 30, borderRadius: 10,
          background: 'linear-gradient(135deg, #38bdf8, #818cf8)',
          display: 'flex', alignItems: 'center', justifyContent: 'center',
          fontSize: 13, fontWeight: 700, color: '#fff'
        }}>
          AI
        </div>
        <div>
          <div style={{ fontSize: '0.82rem', fontWeight: 600 }}>智能助手</div>
          <div style={{ fontSize: 11, color: 'var(--text-muted)' }}>始终在线</div>
        </div>
      </div>

      {/* Messages */}
      <div style={{ flex: 1, overflowY: 'auto', padding: '10px 10px' }}>
        <div style={{ display: 'flex', flexDirection: 'column', gap: 8 }}>
          {messages.map((m, i) => (
            <div key={i} className={`agent-msg ${m.role}`}>
              {m.text}
            </div>
          ))}
          {sending && (
            <div className="agent-msg bot" style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
              <span className="spinner" style={{ width: 10, height: 10, borderWidth: 2 }} />
              <span style={{ color: 'var(--text-muted)', fontSize: 12 }}>思考中...</span>
            </div>
          )}
          <div ref={bottomRef} />
        </div>
      </div>

      {/* Input */}
      <div style={{ padding: '10px 12px', borderTop: '1px solid rgba(255,255,255,0.06)', flexShrink: 0 }}>
        <div style={{ display: 'flex', gap: 8 }}>
          <input
            value={input}
            onChange={e => setInput(e.target.value)}
            onKeyDown={handleKey}
            placeholder="输入消息..."
            disabled={sending}
            className="glass-input"
            style={{ flex: 1, height: 36, fontSize: 13, padding: '0 12px' }}
          />
          <button
            onClick={send}
            disabled={sending || !input.trim()}
            style={{
              width: 36, height: 36, borderRadius: 10, border: 'none',
              background: sending ? 'rgba(56,189,248,0.08)' : 'linear-gradient(135deg, #38bdf8, #2dd4bf)',
              color: '#fff', cursor: 'pointer', display: 'flex', alignItems: 'center', justifyContent: 'center',
              fontSize: 14, flexShrink: 0, opacity: (sending || !input.trim()) ? 0.4 : 1,
              transition: 'all 0.2s ease'
            }}
          >
            ↑
          </button>
        </div>
      </div>
    </div>
  )
}
