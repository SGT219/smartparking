import React, { useState } from 'react'
import { Outlet, NavLink } from 'react-router-dom'
import { useAuth } from '../context/auth'
import AgentPanel from '../components/AgentPanel'

export default function MainLayout() {
  const { user, logout, canAccess } = useAuth()
  const [chatOpen, setChatOpen] = useState(true)

  const links = [
    { to: '/entry', label: '入场登记', icon: '↓', page: 'entry' },
    { to: '/payment', label: '停车缴费', icon: '¥', page: 'payment' },
    { to: '/exit', label: '车辆出场', icon: '↑', page: 'exit' },
    { to: '/dashboard', label: '统计管理', icon: '≡', page: 'dashboard' },
  ].filter(l => canAccess(l.page))

  const roleBadgeStyle = (role) => {
    switch (role) {
      case 'owner': return { background: 'rgba(251,191,36,0.12)', color: '#fbbf24', border: '1px solid rgba(251,191,36,0.2)' }
      case 'admin': return { background: 'rgba(167,139,250,0.12)', color: '#a78bfa', border: '1px solid rgba(167,139,250,0.2)' }
      default: return { background: 'rgba(56,189,248,0.12)', color: '#38bdf8', border: '1px solid rgba(56,189,248,0.2)' }
    }
  }

  return (
    <div style={{ display: 'flex', height: '100vh', overflow: 'hidden', position: 'relative', zIndex: 1 }}>
      {/* Sidebar — glass */}
      <aside style={{
        display: 'flex', flexDirection: 'column', flexShrink: 0,
        background: 'rgba(255,255,255,0.04)', backdropFilter: 'blur(16px)', WebkitBackdropFilter: 'blur(16px)',
        borderRight: '1px solid rgba(255,255,255,0.08)',
        transition: 'width 0.3s ease', width: chatOpen ? 280 : 64,
      }}>
        {/* Logo */}
        <div style={{ display: 'flex', alignItems: 'center', gap: 8, padding: '0 14px', height: 52, flexShrink: 0, borderBottom: '1px solid rgba(255,255,255,0.06)' }}>
          <div className="dot" style={{ width: 9, height: 9, flexShrink: 0 }} />
          {chatOpen && <span style={{ fontWeight: 700, fontSize: '1rem', letterSpacing: '-0.02em' }}>SmartPark</span>}
          <button
            onClick={() => setChatOpen(!chatOpen)}
            style={{ marginLeft: 'auto', width: 28, height: 28, borderRadius: 8, border: 'none', background: 'rgba(255,255,255,0.06)', color: 'var(--text-secondary)', cursor: 'pointer', display: 'flex', alignItems: 'center', justifyContent: 'center', fontSize: 14, flexShrink: 0 }}
          >
            {chatOpen ? '✕' : '☰'}
          </button>
        </div>

        {/* Nav */}
        <nav style={{ flex: 1, overflowY: 'auto', padding: '8px 8px' }}>
          {links.map(l => (
            <NavLink
              key={l.to}
              to={l.to}
              style={({ isActive }) => ({
                display: 'flex', alignItems: 'center', gap: 10, padding: '10px 12px',
                borderRadius: 10, fontSize: '0.82rem', fontWeight: 500,
                textDecoration: 'none', marginBottom: 2,
                color: isActive ? 'var(--text-primary)' : 'var(--text-secondary)',
                background: isActive ? 'rgba(56,189,248,0.12)' : 'transparent',
                boxShadow: isActive ? '0 0 12px rgba(56,189,248,0.08)' : 'none',
                justifyContent: chatOpen ? 'flex-start' : 'center',
                transition: 'all 0.2s ease',
              })}
            >
              <span style={{ fontSize: 16, width: 22, textAlign: 'center', flexShrink: 0 }}>{l.icon}</span>
              {chatOpen && <span>{l.label}</span>}
            </NavLink>
          ))}
        </nav>

        {/* User */}
        <div style={{ borderTop: '1px solid rgba(255,255,255,0.06)', padding: 10, flexShrink: 0 }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: 8, justifyContent: chatOpen ? 'flex-start' : 'center' }}>
            <div style={{
              width: 32, height: 32, borderRadius: 10, display: 'flex', alignItems: 'center', justifyContent: 'center',
              fontSize: 13, fontWeight: 700, flexShrink: 0,
              background: 'rgba(56,189,248,0.15)', color: 'var(--accent)'
            }}>
              {user?.name?.[0] || '?'}
            </div>
            {chatOpen && (
              <>
                <div style={{ flex: 1, minWidth: 0 }}>
                  <div style={{ fontSize: '0.82rem', fontWeight: 500, overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>{user?.name}</div>
                  <span style={{ fontSize: '0.65rem', padding: '1px 6px', borderRadius: 99, fontWeight: 600, display: 'inline-block', marginTop: 2, ...roleBadgeStyle(user?.role) }}>
                    {user?.role === 'owner' ? '业主' : user?.role === 'admin' ? '管理员' : '访客'}
                  </span>
                </div>
                <button
                  onClick={logout}
                  title="退出"
                  style={{ width: 28, height: 28, borderRadius: 8, border: 'none', background: 'rgba(248,113,113,0.1)', color: 'var(--danger)', cursor: 'pointer', display: 'flex', alignItems: 'center', justifyContent: 'center', fontSize: 12, flexShrink: 0 }}
                >
                  ⏻
                </button>
              </>
            )}
          </div>
        </div>
      </aside>

      {/* Main */}
      <main style={{ flex: 1, overflowY: 'auto', padding: '24px 32px' }}>
        <div style={{ maxWidth: 900, margin: '0 auto' }}>
          <Outlet />
        </div>
      </main>

      {/* Agent Panel — right */}
      <aside style={{
        flexShrink: 0, overflow: 'hidden',
        background: 'rgba(255,255,255,0.04)', backdropFilter: 'blur(16px)', WebkitBackdropFilter: 'blur(16px)',
        borderLeft: '1px solid rgba(255,255,255,0.08)',
        transition: 'width 0.3s ease', width: chatOpen ? 280 : 0,
      }}>
        <AgentPanel />
      </aside>
    </div>
  )
}
