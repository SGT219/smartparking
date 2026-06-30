import React, { useState } from 'react'
import { useNavigate, Link } from 'react-router-dom'

const API = '/api'

export default function RegisterPage() {
  const navigate = useNavigate()
  const [step, setStep] = useState('form') // form | verify | done
  const [email, setEmail] = useState('')
  const [username, setUsername] = useState('')
  const [password, setPassword] = useState('')
  const [role, setRole] = useState('owner')
  const [displayName, setDisplayName] = useState('')
  const [plateNumber, setPlateNumber] = useState('')
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const [code, setCode] = useState('')
  const [codeLoading, setCodeLoading] = useState(false)

  const handleRegister = async (e) => {
    e.preventDefault()
    if (!email.trim() || !username.trim() || !password.trim()) {
      setError('请填写邮箱、账号和密码')
      return
    }
    if (password.length < 6) {
      setError('密码至少6位')
      return
    }
    setLoading(true)
    setError('')
    try {
      const r = await fetch(`${API}/register`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          email: email.trim(),
          username: username.trim(),
          password: password,
          role,
          display_name: displayName.trim(),
          plate_number: plateNumber.trim().toUpperCase(),
        })
      })
      const d = await r.json()
      if (d.success) {
        setStep('verify')
      } else {
        setError(d.error || '注册失败')
      }
    } catch {
      setError('服务器连接失败')
    } finally {
      setLoading(false)
    }
  }

  const handleVerify = async () => {
    if (!code.trim() || code.length !== 6) {
      setError('请输入6位验证码')
      return
    }
    setCodeLoading(true)
    setError('')
    try {
      const r = await fetch(`${API}/verify-email`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ code: code.trim() })
      })
      const d = await r.json()
      if (d.success) {
        setStep('done')
      } else {
        setError(d.error || '验证失败')
      }
    } catch {
      setError('服务器连接失败')
    } finally {
      setCodeLoading(false)
    }
  }

  const roles = [
    { key: 'owner', label: '业主' },
    { key: 'visitor', label: '访客' },
  ]

  return (
    <div className="min-h-screen flex items-center justify-center p-6 relative z-10">
      <div className="w-full max-w-md">
        <div className="text-center mb-8">
          <div className="topbar-logo justify-center mb-2">
            <span className="dot" />
            <span>SmartPark</span>
          </div>
          <p style={{ color: 'var(--text-secondary)', fontSize: '0.85rem' }}>
            {step === 'form' && '注册新账户'}
            {step === 'verify' && '验证邮箱'}
            {step === 'done' && '注册成功'}
          </p>
        </div>

        <div className="glass-card p-8">
          {/* Step 1: Registration Form */}
          {step === 'form' && (
            <form onSubmit={handleRegister}>
              <h2 style={{ fontSize: '1.15rem', fontWeight: 600, marginBottom: '0.25rem' }}>创建账户</h2>
              <p style={{ color: 'var(--text-muted)', fontSize: '0.8rem', marginBottom: '1.25rem' }}>
                填写信息完成注册，邮箱将用于验证
              </p>

              <div style={{ marginBottom: '0.85rem' }}>
                <label style={labelStyle}>邮箱 *</label>
                <input className="glass-input" type="email" placeholder="your@email.com"
                  value={email} onChange={e => { setEmail(e.target.value); setError('') }} autoFocus />
              </div>

              <div style={{ marginBottom: '0.85rem' }}>
                <label style={labelStyle}>账号 *</label>
                <input className="glass-input" type="text" placeholder="登录用户名"
                  value={username} onChange={e => { setUsername(e.target.value); setError('') }} />
              </div>

              <div style={{ marginBottom: '0.85rem' }}>
                <label style={labelStyle}>密码 *</label>
                <input className="glass-input" type="password" placeholder="至少6位"
                  value={password} onChange={e => { setPassword(e.target.value); setError('') }} />
              </div>

              <div style={{ marginBottom: '0.85rem' }}>
                <label style={labelStyle}>身份</label>
                <div className="glass-tabs" style={{ marginTop: 4 }}>
                  {roles.map(r => (
                    <button key={r.key} type="button" onClick={() => setRole(r.key)}
                      className={`glass-tab${role === r.key ? ' active' : ''}`}>
                      {r.label}
                    </button>
                  ))}
                </div>
              </div>

              <div style={{ marginBottom: '0.85rem' }}>
                <label style={labelStyle}>显示名称</label>
                <input className="glass-input" type="text" placeholder="您的称呼（可选）"
                  value={displayName} onChange={e => { setDisplayName(e.target.value); setError('') }} />
              </div>

              <div style={{ marginBottom: '1.25rem' }}>
                <label style={labelStyle}>车牌号（可选）</label>
                <input className="glass-input" type="text" placeholder="京A12345"
                  style={{ textTransform: 'uppercase' }}
                  value={plateNumber} onChange={e => { setPlateNumber(e.target.value); setError('') }} />
              </div>

              {error && <div className="msg-error" style={{ marginBottom: '1rem' }}>{error}</div>}

              <button type="submit" className="glass-btn glass-btn-primary glass-btn-large" disabled={loading}>
                {loading ? <><span className="spinner" style={{ width: 14, height: 14, borderWidth: 2 }} /> 发送验证码...</> : '注册并发送验证码'}
              </button>

              <div style={{ textAlign: 'center', marginTop: '1rem' }}>
                <Link to="/login" style={{ color: 'var(--text-muted)', fontSize: '0.8rem', textDecoration: 'none' }}>
                  已有账户？去登录 →
                </Link>
              </div>
            </form>
          )}

          {/* Step 2: Email Verification */}
          {step === 'verify' && (
            <div>
              <h2 style={{ fontSize: '1.15rem', fontWeight: 600, marginBottom: '0.25rem' }}>验证邮箱</h2>
              <p style={{ color: 'var(--text-secondary)', fontSize: '0.8rem', marginBottom: '1.25rem' }}>
                验证码已发送至 <strong style={{ color: 'var(--accent)' }}>{email}</strong>，请查收
              </p>

              <div style={{ marginBottom: '1rem' }}>
                <label style={labelStyle}>验证码</label>
                <input className="glass-input" type="text" placeholder="输入6位验证码" maxLength={6}
                  style={{ textAlign: 'center', fontSize: 22, letterSpacing: '0.5em', fontFamily: 'var(--font-mono)' }}
                  value={code} onChange={e => { setCode(e.target.value.replace(/\D/g, '')); setError('') }}
                  onKeyDown={e => e.key === 'Enter' && handleVerify()}
                  autoFocus />
              </div>

              {error && <div className="msg-error" style={{ marginBottom: '1rem' }}>{error}</div>}

              <button onClick={handleVerify} className="glass-btn glass-btn-primary glass-btn-large" disabled={codeLoading || code.length !== 6}>
                {codeLoading ? <><span className="spinner" style={{ width: 14, height: 14, borderWidth: 2 }} /> 验证中...</> : '验证邮箱'}
              </button>

              <div style={{ textAlign: 'center', marginTop: '1rem', fontSize: '0.8rem', color: 'var(--text-muted)' }}>
                未收到邮件？检查垃圾箱或
                <button onClick={() => setStep('form')}
                  style={{ border: 'none', background: 'none', color: 'var(--accent)', cursor: 'pointer', fontSize: '0.8rem', padding: 0, marginLeft: 4 }}>
                  返回修改邮箱
                </button>
              </div>
            </div>
          )}

          {/* Step 3: Done */}
          {step === 'done' && (
            <div style={{ textAlign: 'center' }}>
              <div style={{ fontSize: '3rem', marginBottom: '0.75rem' }}>🎉</div>
              <h2 style={{ fontSize: '1.15rem', fontWeight: 600, marginBottom: '0.5rem', color: 'var(--success)' }}>
                注册成功！
              </h2>
              <p style={{ color: 'var(--text-secondary)', fontSize: '0.85rem', marginBottom: '1.5rem' }}>
                您现在可以登录 SmartPark 系统了
              </p>
              <Link to="/login" className="glass-btn glass-btn-primary glass-btn-large" style={{ textDecoration: 'none' }}>
                前往登录
              </Link>
            </div>
          )}
        </div>
      </div>
    </div>
  )
}

const labelStyle = {
  display: 'block',
  fontSize: '0.8rem',
  color: 'var(--text-secondary)',
  marginBottom: '0.35rem',
}
