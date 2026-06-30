import React, { useState, useRef, useCallback } from 'react'
import { useNavigate, Link } from 'react-router-dom'
import { useAuth, ROLES } from '../context/auth'
import CaptchaSlider from '../components/CaptchaSlider'

export default function LoginPage() {
  const { login } = useAuth()
  const navigate = useNavigate()
  const [role, setRole] = useState('owner')
  const [username, setUsername] = useState('')
  const [password, setPassword] = useState('')
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const [captchaVerified, setCaptchaVerified] = useState(false)
  const challengeIdRef = useRef(null)

  const isVisitor = role === 'visitor'

  const handleCaptchaVerified = useCallback((challengeId) => {
    setCaptchaVerified(true)
    challengeIdRef.current = challengeId
  }, [])

  const handleCaptchaFail = useCallback(() => {
    setCaptchaVerified(false)
    challengeIdRef.current = null
  }, [])

  const handleSubmit = async (e) => {
    e.preventDefault()
    if (!captchaVerified) {
      setError('请先完成滑块验证')
      return
    }
    if (!isVisitor && (!username.trim() || !password.trim())) {
      setError('请输入账号和密码')
      return
    }
    setLoading(true)
    setError('')
    const result = await login({
      role, username, password,
      challenge_id: challengeIdRef.current
    })
    if (result.success) {
      navigate('/entry', { replace: true })
    } else {
      setError(result.error || '登录失败')
      setCaptchaVerified(false)
      challengeIdRef.current = null
    }
    setLoading(false)
  }

  return (
    <div className="min-h-screen flex items-center justify-center p-6 relative z-10">
      <div className="w-full max-w-md">
        <div className="text-center mb-8">
          <div className="topbar-logo justify-center mb-2">
            <span className="dot" />
            <span>SmartPark</span>
          </div>
          <p style={{color:'var(--text-secondary)',fontSize:'0.85rem'}}>停车场智能管理系统</p>
        </div>

        <form onSubmit={handleSubmit} className="glass-card p-8">
          <h2 style={{fontSize:'1.15rem',fontWeight:600,marginBottom:'0.25rem'}}>登录账户</h2>
          <p style={{color:'var(--text-muted)',fontSize:'0.8rem',marginBottom:'1.5rem'}}>选择身份并登录系统</p>

          <div className="glass-tabs mb-5">
            {Object.entries(ROLES).map(([key, { label }]) => (
              <button
                key={key}
                type="button"
                onClick={() => { setRole(key); setError(''); setUsername(''); setPassword('') }}
                className={`glass-tab${role === key ? ' active' : ''}`}
              >
                {label}
              </button>
            ))}
          </div>

          {isVisitor ? (
            <div style={{textAlign:'center',padding:'1.5rem 0'}}>
              <div style={{fontSize:'2.5rem',marginBottom:'0.5rem',opacity:0.6}}>🚙</div>
              <p style={{color:'var(--text-secondary)',fontSize:'0.85rem',marginBottom:'1.25rem'}}>
                无需注册，直接以游客身份访问
              </p>
            </div>
          ) : (
            <>
              <div style={{marginBottom:'1rem'}}>
                <label style={{display:'block',fontSize:'0.8rem',color:'var(--text-secondary)',marginBottom:'0.4rem'}}>账号</label>
                <input
                  className="glass-input"
                  type="text"
                  placeholder={role === 'admin' ? '输入管理员账号' : '输入业主账号'}
                  value={username}
                  onChange={e => { setUsername(e.target.value); setError('') }}
                  autoFocus
                />
              </div>
              <div style={{marginBottom:'1.25rem'}}>
                <label style={{display:'block',fontSize:'0.8rem',color:'var(--text-secondary)',marginBottom:'0.4rem'}}>密码</label>
                <input
                  className="glass-input"
                  type="password"
                  placeholder="输入登录密码"
                  value={password}
                  onChange={e => { setPassword(e.target.value); setError('') }}
                />
              </div>
            </>
          )}

          <div style={{ marginBottom: '1.25rem' }}>
            <label style={{ display: 'block', fontSize: '0.8rem', color: 'var(--text-secondary)', marginBottom: '0.5rem' }}>
              安全验证
            </label>
            <CaptchaSlider
              onVerified={handleCaptchaVerified}
              onFail={handleCaptchaFail}
            />
          </div>

          {error && (
            <div className="msg-error" style={{marginBottom:'1rem'}}>{error}</div>
          )}

          <button
            type="submit"
            className="glass-btn glass-btn-primary glass-btn-large"
            disabled={loading}
          >
            {loading ? (
              <><span className="spinner" style={{width:14,height:14,borderWidth:2}} /> 验证中...</>
            ) : isVisitor ? (
              '游客访问'
            ) : (
              '登录'
            )}
          </button>

          <div style={{textAlign:'center',marginTop:'1rem',color:'var(--text-muted)',fontSize:'0.72rem'}}>
            {isVisitor ? (
              '游客可进行出入场登记和缴费'
            ) : role === 'admin' ? (
              '管理员可管理放行 · 查看统计'
            ) : (
              '业主可查看统计 · 车辆免费停放'
            )}
          </div>
        </form>

        <div style={{ marginTop: '1rem', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
          <div className="glass" style={{ padding: '0.75rem 1rem', textAlign: 'center', fontSize: '0.72rem', color: 'var(--text-muted)', flex: 1 }}>
            测试账号：admin / admin123 &nbsp;|&nbsp; zhang / owner123
          </div>
          <Link to="/register"
            style={{
              marginLeft: '0.75rem', padding: '0.75rem 1rem', textAlign: 'center',
              fontSize: '0.72rem', color: 'var(--accent)', textDecoration: 'none',
              background: 'rgba(56,189,248,0.08)', borderRadius: '0.75rem',
              border: '1px solid rgba(56,189,248,0.15)', whiteSpace: 'nowrap',
            }}>
            注册新账户 →
          </Link>
        </div>
      </div>
    </div>
  )
}
