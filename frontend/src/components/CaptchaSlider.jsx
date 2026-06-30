import React, { useState, useRef, useCallback } from 'react'

const API = '/api'

export default function CaptchaSlider({ onVerified, onFail }) {
  const [challengeId, setChallengeId] = useState(null)
  const [position, setPosition] = useState(0)
  const [status, setStatus] = useState('idle') // idle | sliding | verifying | success | fail
  const [verifying, setVerifying] = useState(false)
  const trackRef = useRef(null)
  const trackDataRef = useRef([])
  const startTimeRef = useRef(0)

  const TRACK_WIDTH = 300

  const initChallenge = useCallback(async () => {
    setStatus('idle')
    setPosition(0)
    trackDataRef.current = []
    startTimeRef.current = 0
    try {
      const r = await fetch(`${API}/captcha/challenge`)
      const d = await r.json()
      if (d.success) {
        setChallengeId(d.challenge_id)
        setStatus('idle')
      }
    } catch {
      setStatus('fail')
    }
  }, [])

  const handleStart = useCallback((clientX) => {
    if (status === 'verifying' || status === 'success') return
    if (!challengeId) initChallenge().then(() => {})
    if (status === 'fail') return

    setStatus('sliding')
    startTimeRef.current = Date.now()
    trackDataRef.current = []

    const rect = trackRef.current.getBoundingClientRect()
    const relX = clientX - rect.left
    trackDataRef.current.push({ x: Math.max(0, Math.min(1, relX / TRACK_WIDTH)), t: 0 })
  }, [status, challengeId, initChallenge])

  const handleMove = useCallback((clientX) => {
    if (status !== 'sliding') return

    const rect = trackRef.current.getBoundingClientRect()
    const relX = clientX - rect.left
    const x = Math.max(0, Math.min(1, relX / TRACK_WIDTH))
    setPosition(x)
    trackDataRef.current.push({ x, t: Date.now() - startTimeRef.current })
  }, [status])

  const handleEnd = useCallback(async () => {
    if (status !== 'sliding') return
    setStatus('verifying')
    setVerifying(true)

    const durationMs = Date.now() - startTimeRef.current
    const track = [...trackDataRef.current]
    track.push({ x: position, t: durationMs })

    try {
      const r = await fetch(`${API}/captcha/verify`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          challenge_id: challengeId,
          track,
          duration_ms: durationMs
        })
      })
      const d = await r.json()
      if (d.success) {
        setStatus('success')
        setPosition(1)
        onVerified?.(challengeId)
      } else {
        setStatus('fail')
        onFail?.()
        setTimeout(() => initChallenge(), 1200)
      }
    } catch {
      setStatus('fail')
      onFail?.()
      setTimeout(() => initChallenge(), 1200)
    } finally {
      setVerifying(false)
    }
  }, [status, position, challengeId, onVerified, onFail, initChallenge])

  const onMouseDown = (e) => {
    e.preventDefault()
    handleStart(e.clientX)
  }
  const onTouchStart = (e) => {
    handleStart(e.touches[0].clientX)
  }

  React.useEffect(() => {
    initChallenge()
  }, [initChallenge])

  React.useEffect(() => {
    const onMouseMove = (e) => handleMove(e.clientX)
    const onMouseUp = () => handleEnd()
    const onTouchMove = (e) => handleMove(e.touches[0].clientX)
    const onTouchEnd = () => handleEnd()

    if (status === 'sliding') {
      window.addEventListener('mousemove', onMouseMove)
      window.addEventListener('mouseup', onMouseUp)
      window.addEventListener('touchmove', onTouchMove)
      window.addEventListener('touchend', onTouchEnd)
    }
    return () => {
      window.removeEventListener('mousemove', onMouseMove)
      window.removeEventListener('mouseup', onMouseUp)
      window.removeEventListener('touchmove', onTouchMove)
      window.removeEventListener('touchend', onTouchEnd)
    }
  }, [status, handleMove, handleEnd])

  const fillWidth = position * 100

  const statusText = () => {
    switch (status) {
      case 'idle': return '请按住滑块拖动到最右侧'
      case 'sliding': return '继续拖动...'
      case 'verifying': return '验证中...'
      case 'success': return '✓ 验证通过'
      case 'fail': return '✗ 验证失败，请重试'
      default: return '请完成验证'
    }
  }

  const statusColor = () => {
    switch (status) {
      case 'success': return 'var(--success)'
      case 'fail': return 'var(--danger)'
      default: return 'var(--text-muted)'
    }
  }

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 8, width: '100%' }}>
      <div
        ref={trackRef}
        style={{
          position: 'relative',
          width: '100%',
          height: 40,
          borderRadius: 10,
          background: status === 'fail'
            ? 'rgba(248,113,113,0.12)'
            : status === 'success'
            ? 'rgba(52,211,153,0.12)'
            : 'rgba(255,255,255,0.06)',
          border: `1px solid ${
            status === 'fail' ? 'rgba(248,113,113,0.3)' :
            status === 'success' ? 'rgba(52,211,153,0.3)' :
            'rgba(255,255,255,0.12)'
          }`,
          overflow: 'hidden',
          userSelect: 'none',
          transition: 'background 0.3s, border-color 0.3s',
        }}
      >
        <div style={{
          position: 'absolute',
          left: 0, top: 0, bottom: 0,
          width: `${fillWidth}%`,
          background: status === 'success'
            ? 'linear-gradient(90deg, rgba(52,211,153,0.2), rgba(52,211,153,0.35))'
            : status === 'fail'
            ? 'linear-gradient(90deg, rgba(248,113,113,0.15), rgba(248,113,113,0.25))'
            : 'linear-gradient(90deg, rgba(56,189,248,0.1), rgba(56,189,248,0.25))',
          borderRadius: 10,
          transition: 'width 0.05s linear',
        }} />

        <div style={{
          position: 'absolute',
          left: 0, top: 0, bottom: 0,
          display: 'flex', alignItems: 'center', justifyContent: 'center',
          width: '100%',
          color: statusColor(),
          fontSize: 12,
          fontWeight: 500,
          letterSpacing: '0.02em',
          pointerEvents: 'none',
          zIndex: 0,
        }}>
          {statusText()}
        </div>

        <div
          onMouseDown={status === 'success' ? undefined : onMouseDown}
          onTouchStart={status === 'success' ? undefined : onTouchStart}
          style={{
            position: 'absolute',
            left: `calc(${fillWidth}% - ${fillWidth > 50 ? 40 : 0}px)`,
            top: 4,
            width: 40,
            height: 32,
            borderRadius: 8,
            background: status === 'success'
              ? 'var(--success)'
              : status === 'fail'
              ? 'var(--danger)'
              : 'linear-gradient(135deg, #38bdf8, #818cf8)',
            cursor: status === 'success' ? 'default' : 'grab',
            display: 'flex', alignItems: 'center', justifyContent: 'center',
            color: '#fff',
            fontSize: 16,
            fontWeight: 700,
            zIndex: 1,
            boxShadow: '0 2px 8px rgba(0,0,0,0.3)',
            transition: status === 'sliding' ? 'none' : 'left 0.3s ease, background 0.3s',
            touchAction: 'none',
          }}
        >
          {verifying ? (
            <span className="spinner" style={{ width: 14, height: 14, borderWidth: 2, borderTopColor: '#fff', borderColor: 'rgba(255,255,255,0.3)' }} />
          ) : status === 'success' ? '✓' : status === 'fail' ? '↻' : '→'}
        </div>
      </div>

      {status === 'fail' && (
        <button
          onClick={initChallenge}
          style={{
            border: 'none', background: 'none', color: 'var(--accent)',
            fontSize: 11, cursor: 'pointer', alignSelf: 'flex-end',
            textDecoration: 'underline',
          }}
        >
          点击刷新验证码
        </button>
      )}
    </div>
  )
}
