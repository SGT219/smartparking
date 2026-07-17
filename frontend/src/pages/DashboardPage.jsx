import React, { useState, useEffect, useCallback } from 'react'
import { useAuth } from '../context/auth'
import OccupancyTrend3D from '../components/OccupancyTrend3D'

const API = '/api'

function Stepper({ value, onChange, min = 0, max = 999, step = 1 }) {
  return (
    <div className="stepper">
      <button className="stepper-btn" onClick={() => onChange(Math.max(min, value - step))} disabled={value <= min}>−</button>
      <span className="stepper-val">{value}</span>
      <button className="stepper-btn" onClick={() => onChange(Math.min(max, value + step))} disabled={value >= max}>+</button>
    </div>
  )
}

export default function DashboardPage() {
  const { user } = useAuth()
  const isAdmin = user?.role === 'admin'
  const [tab, setTab] = useState('overview')

  // 统计
  const [stats, setStats] = useState(null)
  const [records, setRecords] = useState([])
  const [pStatus, setPStatus] = useState(null)
  const [loading, setLoading] = useState(true)
  const [releasing, setReleasing] = useState(null)

  // 计费规则
  const [billing, setBilling] = useState(null)
  const [billingLoading, setBillingLoading] = useState(false)

  // 黑名单
  const [blacklist, setBlacklist] = useState([])
  const [blInput, setBlInput] = useState('')
  const [blReason, setBlReason] = useState('')
  const [blLoading, setBlLoading] = useState(false)

  const fetchOverview = useCallback(() => {
    Promise.all([
      fetch(`${API}/stats`).then(r => r.json()),
      fetch(`${API}/records`).then(r => r.json()),
      fetch(`${API}/parking-status`).then(r => r.json())
    ]).then(([a, b, c]) => {
      if (a.success) setStats(a)
      if (b.success) setRecords(b.records)
      if (c.success) setPStatus(c)
    }).finally(() => setLoading(false))
  }, [])

  const fetchBilling = useCallback(() => {
    setBillingLoading(true)
    fetch(`${API}/admin/billing`).then(r => r.json()).then(d => {
      if (d.success) setBilling(d.rules)
    }).finally(() => setBillingLoading(false))
  }, [])

  const fetchBlacklist = useCallback(() => {
    fetch(`${API}/admin/blacklist`).then(r => r.json()).then(d => {
      if (d.success) setBlacklist(d.blacklist)
    })
  }, [])

  useEffect(() => { fetchOverview() }, [fetchOverview])
  useEffect(() => { if (tab === 'billing') fetchBilling() }, [tab, fetchBilling])
  useEffect(() => { if (tab === 'blacklist') fetchBlacklist() }, [tab, fetchBlacklist])

  // 放行
  const handleRelease = async (id) => {
    if (!confirm('确定直接放行？')) return
    setReleasing(id)
    try {
      const r = await fetch(`${API}/release`, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ record_id: id }) })
      const d = await r.json()
      if (d.success) fetchOverview(); else alert(d.error || '放行失败')
    } catch { alert('服务器连接失败') } finally { setReleasing(null) }
  }

  // 计费规则调整
  const updateBilling = async (field, value) => {
    try {
      const r = await fetch(`${API}/admin/billing`, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ field, value }) })
      const d = await r.json()
      if (d.success) setBilling(d.rules); else alert(d.error)
    } catch { alert('服务器连接失败') }
  }

  // 黑名单操作
  const addBlacklist = async () => {
    const plate = blInput.trim().toUpperCase()
    if (!plate) return
    setBlLoading(true)
    try {
      const r = await fetch(`${API}/admin/blacklist`, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ plate_number: plate, reason: blReason }) })
      const d = await r.json()
      if (d.success) { fetchBlacklist(); setBlInput(''); setBlReason('') } else alert(d.error)
    } catch { alert('服务器连接失败') } finally { setBlLoading(false) }
  }

  const removeBlacklist = async (plate) => {
    if (!confirm(`确定将 ${plate} 移出黑名单？`)) return
    try {
      const r = await fetch(`${API}/admin/blacklist`, { method: 'DELETE', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ plate_number: plate }) })
      const d = await r.json()
      if (d.success) fetchBlacklist(); else alert(d.error)
    } catch { alert('服务器连接失败') }
  }

  const badge = s => {
    switch (s) {
      case 'parking': return <span className="badge badge-parking">在停</span>
      case 'paid': return <span className="badge badge-paid">已缴费</span>
      default: return <span className="badge badge-done">已出场</span>
    }
  }

  if (loading && tab === 'overview') {
    return <div style={{ display: 'flex', justifyContent: 'center', padding: '60px 0' }}><span className="spinner" style={{ width: 28, height: 28 }} /></div>
  }

  const tabs = [
    { key: 'overview', label: '统计总览' },
    ...(isAdmin ? [
      { key: 'billing', label: '计费规则' },
      { key: 'blacklist', label: '黑名单' },
      { key: 'export', label: '导出记录' },
    ] : []),
  ]

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 20 }}>
      {/* Tabs */}
      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
        <div className="glass-tabs" style={{ marginBottom: 0 }}>
          {tabs.map(t => (
            <button key={t.key} onClick={() => setTab(t.key)} className={`glass-tab${tab === t.key ? ' active' : ''}`}>
              {t.label}
            </button>
          ))}
        </div>
      </div>

      {/* ==================== 统计总览 ==================== */}
      {tab === 'overview' && (
        <div style={{ display: 'flex', flexDirection: 'column', gap: 20 }}>
          {/* 实时状态 */}
          {pStatus && (
            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3,1fr)', gap: 12 }}>
              <div className="stat-glass">
                <div className="stat-label">今日入场</div>
                <div className="stat-value" style={{ color: 'var(--accent)' }}>{pStatus.today_entries}</div>
              </div>
              <div className="stat-glass">
                <div className="stat-label">车位占用</div>
                <div className="stat-value">{pStatus.occupied} <span style={{ fontSize: 14, fontWeight: 400, color: 'var(--text-muted)' }}>/ {pStatus.capacity}</span></div>
                <div className="capacity-bar" style={{ marginTop: 6 }}>
                  <div className="capacity-bar-fill" style={{
                    width: `${Math.min(100, (pStatus.occupied / pStatus.capacity) * 100)}%`,
                    background: (pStatus.occupied / pStatus.capacity) > 0.8 ? 'var(--danger)' : (pStatus.occupied / pStatus.capacity) > 0.5 ? '#fbbf24' : 'var(--success)'
                  }} />
                </div>
              </div>
              <div className="stat-glass">
                <div className="stat-label">空余车位</div>
                <div className="stat-value" style={{ color: 'var(--success)' }}>{pStatus.available}</div>
              </div>
            </div>
          )}

          {/* 营收统计 */}
          {stats && (
            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3,1fr)', gap: 12 }}>
              <div className="stat-glass">
                <div className="stat-label">今日总车次</div>
                <div className="stat-value">{stats.total}</div>
              </div>
              <div className="stat-glass">
                <div className="stat-label">在场车辆</div>
                <div className="stat-value" style={{ color: '#fbbf24' }}>{stats.parking}</div>
              </div>
              <div className="stat-glass">
                <div className="stat-label">今日营收</div>
                <div className="stat-value" style={{ color: 'var(--success)' }}>¥{stats.revenue.toFixed(1)}</div>
              </div>
            </div>
          )}

          {/* 3D 占用率趋势图 */}
          <OccupancyTrend3D />

          {/* 停车记录表 */}
          <div className="glass-card" style={{ padding: 0, overflow: 'hidden' }}>
            <div style={{ padding: '16px 20px', borderBottom: '1px solid rgba(255,255,255,0.06)', display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
              <div style={{ fontWeight: 600, fontSize: '0.95rem' }}>最近停车记录</div>
              <span style={{ fontSize: '0.72rem', color: 'var(--text-muted)' }}>{records.length} 条</span>
            </div>
            {records.length === 0 ? (
              <div style={{ padding: 48, textAlign: 'center', color: 'var(--text-muted)', fontSize: 13 }}>暂无记录</div>
            ) : (
              <div style={{ overflowX: 'auto' }}>
                <table className="glass-table">
                  <thead>
                    <tr>
                      <th>车牌</th>
                      <th>类型</th>
                      <th>入场</th>
                      <th>出场</th>
                      <th>时长</th>
                      <th>费用</th>
                      <th>状态</th>
                      {isAdmin && <th>操作</th>}
                    </tr>
                  </thead>
                  <tbody>
                    {records.map(r => {
                      const can = isAdmin && (r.status === 'parking' || r.status === 'paid')
                      const ing = releasing === r.id
                      return (
                        <tr key={r.id}>
                          <td style={{ fontFamily: 'var(--font-mono)', fontWeight: 600 }}>{r.plate_number}</td>
                          <td style={{ fontSize: 12 }}>{r.is_owner ? '业主' : '临停'}</td>
                          <td style={{ fontSize: 12, color: 'var(--text-secondary)' }}>{r.enter_time?.replace('T', ' ').slice(0, 16)}</td>
                          <td style={{ fontSize: 12, color: 'var(--text-secondary)' }}>{r.exit_time ? r.exit_time.replace('T', ' ').slice(0, 16) : '-'}</td>
                          <td>{r.duration_minutes ? `${r.duration_minutes}分` : '-'}</td>
                          <td>{r.fee ? `¥${r.fee}` : '-'}</td>
                          <td>{badge(r.status)}</td>
                          {isAdmin && (
                            <td>
                              {can && (
                                <button onClick={() => handleRelease(r.id)} disabled={ing} className="glass-btn glass-btn-danger" style={{ padding: '4px 12px', fontSize: 11 }}>
                                  {ing ? '...' : '放行'}
                                </button>
                              )}
                            </td>
                          )}
                        </tr>
                      )
                    })}
                  </tbody>
                </table>
              </div>
            )}
          </div>
        </div>
      )}

      {/* ==================== 计费规则 ==================== */}
      {tab === 'billing' && billing && (
        <div style={{ display: 'flex', flexDirection: 'column', gap: 20 }}>
          {/* 规则说明卡 */}
          <div className="glass-card" style={{ padding: 24 }}>
            <div style={{ fontWeight: 600, fontSize: '0.95rem', marginBottom: 4 }}>当前计费规则</div>
            <div style={{ fontSize: 13, color: 'var(--text-secondary)', fontFamily: 'var(--font-mono)', padding: '10px 14px', background: 'rgba(56,189,248,0.06)', borderRadius: 8, marginTop: 8 }}>
              {billing.description}
            </div>
          </div>

          {/* 调整面板 */}
          <div className="glass-card" style={{ padding: 24 }}>
            <div style={{ fontWeight: 600, fontSize: '0.95rem', marginBottom: 16 }}>调整计费参数</div>

            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill,minmax(220px,1fr))', gap: 16 }}>
              <RuleItem label="免费时长（分钟）" field="free_minutes" value={billing.free_minutes} onUpdate={updateBilling} unit="分钟" min={0} max={60} step={5} />
              <RuleItem label="白天小时费（元）" field="day_rate" value={billing.day_rate} onUpdate={updateBilling} unit="元/小时" min={0} max={50} />
              <RuleItem label="夜间小时费（元）" field="night_rate" value={billing.night_rate} onUpdate={updateBilling} unit="元/小时" min={0} max={50} />
              <RuleItem label="白天开始时刻" field="day_start" value={billing.day_start} onUpdate={updateBilling} unit="点" min={0} max={23} />
              <RuleItem label="白天结束时刻" field="day_end" value={billing.day_end} onUpdate={updateBilling} unit="点" min={1} max={24} />
            </div>
          </div>
        </div>
      )}
      {tab === 'billing' && billingLoading && (
        <div style={{ display: 'flex', justifyContent: 'center', padding: 40 }}><span className="spinner" style={{ width: 28, height: 28 }} /></div>
      )}

      {/* ==================== 黑名单 ==================== */}
      {tab === 'blacklist' && (
        <div style={{ display: 'flex', flexDirection: 'column', gap: 20 }}>
          {/* 添加 */}
          <div className="glass-card" style={{ padding: 24 }}>
            <div style={{ fontWeight: 600, fontSize: '0.95rem', marginBottom: 12 }}>添加黑名单</div>
            <div style={{ display: 'flex', gap: 10, alignItems: 'flex-end', flexWrap: 'wrap' }}>
              <div style={{ flex: '1 1 160px', minWidth: 120 }}>
                <label style={{ display: 'block', fontSize: 11, color: 'var(--text-muted)', marginBottom: 4 }}>车牌号</label>
                <input className="glass-input" style={{ height: 38, fontSize: 14, textTransform: 'uppercase' }} placeholder="京A12345" value={blInput} onChange={e => setBlInput(e.target.value)}
                  onKeyDown={e => e.key === 'Enter' && addBlacklist()} />
              </div>
              <div style={{ flex: '2 1 240px', minWidth: 160 }}>
                <label style={{ display: 'block', fontSize: 11, color: 'var(--text-muted)', marginBottom: 4 }}>拉黑原因（可选）</label>
                <input className="glass-input" style={{ height: 38, fontSize: 13 }} placeholder="违章记录、欠费等" value={blReason} onChange={e => setBlReason(e.target.value)}
                  onKeyDown={e => e.key === 'Enter' && addBlacklist()} />
              </div>
              <button className="glass-btn glass-btn-danger" onClick={addBlacklist} disabled={blLoading || !blInput.trim()} style={{ padding: '8px 20px', height: 38 }}>
                {blLoading ? '...' : '加入黑名单'}
              </button>
            </div>
          </div>

          {/* 列表 */}
          <div className="glass-card" style={{ padding: 0, overflow: 'hidden' }}>
            <div style={{ padding: '16px 20px', borderBottom: '1px solid rgba(255,255,255,0.06)', display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
              <div style={{ fontWeight: 600, fontSize: '0.95rem' }}>黑名单列表</div>
              <span style={{ fontSize: '0.72rem', color: 'var(--text-muted)' }}>{blacklist.length} 辆</span>
            </div>
            {blacklist.length === 0 ? (
              <div style={{ padding: 48, textAlign: 'center', color: 'var(--text-muted)', fontSize: 13 }}>黑名单为空</div>
            ) : (
              <div style={{ overflowX: 'auto' }}>
                <table className="glass-table">
                  <thead>
                    <tr>
                      <th>车牌号</th>
                      <th>原因</th>
                      <th>添加时间</th>
                      <th>操作</th>
                    </tr>
                  </thead>
                  <tbody>
                    {blacklist.map(b => (
                      <tr key={b.id}>
                        <td style={{ fontFamily: 'var(--font-mono)', fontWeight: 600, color: 'var(--danger)' }}>{b.plate_number}</td>
                        <td style={{ fontSize: 13, color: 'var(--text-secondary)' }}>{b.reason || '-'}</td>
                        <td style={{ fontSize: 12, color: 'var(--text-muted)' }}>{b.created_at?.replace('T', ' ').slice(0, 16)}</td>
                        <td>
                          <button className="glass-btn glass-btn-secondary" style={{ padding: '4px 12px', fontSize: 11 }} onClick={() => removeBlacklist(b.plate_number)}>
                            移除
                          </button>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>
        </div>
      )}

      {/* ==================== 导出记录 ==================== */}
      {tab === 'export' && <ExportPanel />}
    </div>
  )
}

/* ---- Rule Item (Stepper Card) ---- */
function RuleItem({ label, field, value, onUpdate, unit, min = 0, max = 999, step = 1 }) {
  return (
    <div className="stat-glass" style={{ padding: '14px 16px' }}>
      <div style={{ fontSize: 11, textTransform: 'uppercase', letterSpacing: '0.05em', color: 'var(--text-muted)', fontWeight: 600, marginBottom: 8 }}>{label}</div>
      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
        <Stepper value={value} onChange={v => onUpdate(field, v)} min={min} max={max} step={step} />
        <span style={{ fontSize: 12, color: 'var(--text-muted)', fontWeight: 500, marginLeft: 8 }}>{unit}</span>
      </div>
    </div>
  )
}

/* ---- Export Panel ---- */
function ExportPanel() {
  const [exporting, setExporting] = useState(null)

  const handleExport = async (kind) => {
    setExporting(kind)
    try {
      const res = await fetch(`${API}/admin/export/${kind}`)
      if (!res.ok) {
        const err = await res.json().catch(() => ({ error: '导出失败' }))
        alert(err.error || '导出失败')
        return
      }
      const blob = await res.blob()
      const url = window.URL.createObjectURL(blob)
      const a = document.createElement('a')
      a.href = url
      a.download = `${kind}_records.csv`
      document.body.appendChild(a)
      a.click()
      document.body.removeChild(a)
      window.URL.revokeObjectURL(url)
    } catch (e) {
      alert('导出失败：' + (e.message || '服务器连接失败'))
    } finally {
      setExporting(null)
    }
  }

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 20 }}>
      <div className="glass-card" style={{ padding: 24 }}>
        <div style={{ fontWeight: 600, fontSize: '0.95rem', marginBottom: 16 }}>导出数据</div>
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill,minmax(200px,1fr))', gap: 12 }}>
          <button
            onClick={() => handleExport('parking')}
            disabled={exporting === 'parking'}
            className="glass-btn glass-btn-primary"
            style={{ padding: '16px 24px', display: 'flex', flexDirection: 'column', gap: 6, alignItems: 'center', cursor: 'pointer' }}
          >
            <span style={{ fontSize: 22 }}>{exporting === 'parking' ? '⏳' : '↓'}</span>
            <span style={{ fontSize: 14 }}>导出停车记录</span>
            <span style={{ fontSize: 11, color: 'var(--text-muted)', fontWeight: 400 }}>.csv 格式</span>
          </button>
          <button
            onClick={() => handleExport('payment')}
            disabled={exporting === 'payment'}
            className="glass-btn glass-btn-primary"
            style={{ padding: '16px 24px', display: 'flex', flexDirection: 'column', gap: 6, alignItems: 'center', cursor: 'pointer' }}
          >
            <span style={{ fontSize: 22 }}>{exporting === 'payment' ? '⏳' : '↓'}</span>
            <span style={{ fontSize: 14 }}>导出缴费记录</span>
            <span style={{ fontSize: 11, color: 'var(--text-muted)', fontWeight: 400 }}>.csv 格式</span>
          </button>
        </div>
      </div>
    </div>
  )
}
