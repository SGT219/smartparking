import React, { useState, useEffect, useRef } from 'react'

const API = '/api'
const P = ['京','津','沪','渝','冀','豫','云','辽','黑','湘','皖','鲁','新','苏','浙','赣','鄂','桂','甘','晋','蒙','陕','吉','闽','贵','粤','青','藏','川','宁','琼']
const L = ['A','B','C','D','E','F','G','H','J','K','L','M','N','P','Q','R','S','T','U','V','W','X','Y','Z']
const N = ['1','2','3','4','5','6','7','8','9','0']

export default function EntryPage() {
  const [tab, setTab] = useState('image')
  const [image, setImage] = useState(null)
  const [plate, setPlate] = useState('')
  const [loading, setLoading] = useState(false)
  const [result, setResult] = useState(null)
  const [error, setError] = useState('')
  const [status, setStatus] = useState(null)
  const fileRef = useRef(null)

  const refreshStatus = () => {
    fetch(`${API}/parking-status`).then(r=>r.json()).then(d=>{ if(d.success) setStatus(d) })
  }
  useEffect(refreshStatus, [])

  const reset = () => { setResult(null); setError(''); setImage(null); setPlate(''); if(fileRef.current) fileRef.current.value=''; refreshStatus() }
  const k = c => { if(plate.length<8) setPlate(plate+c); setError(''); setResult(null) }
  const del = () => { setPlate(plate.slice(0,-1)); setError(''); setResult(null) }

  const handleFile = e => {
    const f = e.target.files?.[0]
    if(f) { setImage(URL.createObjectURL(f)); setResult(null); setError('') }
  }

  const handleUpload = async () => {
    const f = fileRef.current?.files?.[0]; if(!f) return
    setLoading(true); setError('')
    const fd = new FormData(); fd.append('image', f)
    try {
      const r = await fetch(`${API}/recognize`, { method:'POST', body:fd }); const d = await r.json()
      if(d.success && d.plate_found) setResult(d); else setError(d.message||d.error||'识别失败')
    } catch { setError('服务器连接失败') } finally { setLoading(false) }
  }

  const manual = async () => {
    if(plate.length<5) { setError('请输入完整车牌号'); return }
    setLoading(true); setError('')
    try {
      const r = await fetch(`${API}/manual-enter`, { method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify({plate_number:plate}) })
      const d = await r.json()
      if(d.success) setResult(d); else setError(d.error||'入场失败')
    } catch { setError('服务器连接失败') } finally { setLoading(false) }
  }

  const capPct = status ? Math.min(100, (status.occupied/status.capacity)*100) : 0
  const capColor = capPct > 80 ? '#f87171' : capPct > 50 ? '#fbbf24' : '#34d399'

  return (
    <div style={{display:'flex',flexDirection:'column',gap:20}}>
      {/* Status Bar */}
      {status && (
        <div style={{display:'grid',gridTemplateColumns:'repeat(3,1fr)',gap:12}}>
          <div className="stat-glass">
            <div style={{fontSize:11,textTransform:'uppercase',letterSpacing:'0.05em',color:'var(--text-muted)',fontWeight:600,marginBottom:4}}>今日入场</div>
            <div style={{fontSize:28,fontWeight:700,color:'var(--accent)'}}>{status.today_entries}</div>
          </div>
          <div className="stat-glass">
            <div style={{fontSize:11,textTransform:'uppercase',letterSpacing:'0.05em',color:'var(--text-muted)',fontWeight:600,marginBottom:4}}>车位占用</div>
            <div style={{fontSize:28,fontWeight:700}}>
              {status.occupied} <span style={{fontSize:14,fontWeight:400,color:'var(--text-muted)'}}>/ {status.capacity}</span>
            </div>
            <div className="capacity-bar" style={{marginTop:6}}>
              <div className="capacity-bar-fill" style={{width:`${capPct}%`,background:capColor}} />
            </div>
          </div>
          <div className="stat-glass">
            <div style={{fontSize:11,textTransform:'uppercase',letterSpacing:'0.05em',color:'var(--text-muted)',fontWeight:600,marginBottom:4}}>空余车位</div>
            <div style={{fontSize:28,fontWeight:700,color:'var(--success)'}}>{status.available}</div>
          </div>
        </div>
      )}

      {/* Entry Card */}
      <div className="glass-card" style={{padding:0,overflow:'hidden'}}>
        <div style={{padding:'16px 20px',borderBottom:'1px solid rgba(255,255,255,0.06)',fontWeight:600,fontSize:'0.95rem'}}>车辆入场登记</div>

        <div style={{padding:20}}>
          {/* Tabs */}
          <div className="glass-tabs" style={{marginBottom:20}}>
            {['image','keyboard'].map(k => (
              <button key={k} onClick={()=>setTab(k)} className={`glass-tab${tab===k?' active':''}`}>
                {k==='image'?'📷 图像识别':'⌨️ 键盘输入'}
              </button>
            ))}
          </div>

          {tab === 'image' && (
            <>
              <div className="upload-zone" onClick={()=>fileRef.current?.click()}>
                <input ref={fileRef} type="file" accept="image/*" onChange={handleFile} style={{display:'none'}} />
                {image ? <img src={image} alt="" style={{maxWidth:'100%',maxHeight:240,borderRadius:12,objectFit:'contain'}} />
                : <><div style={{fontSize:40,marginBottom:8,opacity:0.25}}>📷</div><div style={{fontSize:13,color:'var(--text-muted)'}}>点击上传车辆照片</div></>}
              </div>
              {image && (
                <button className="glass-btn glass-btn-primary glass-btn-large" style={{marginTop:16}} onClick={handleUpload} disabled={loading}>
                  {loading ? <><span className="spinner" /> 识别中...</> : '开始识别'}
                </button>
              )}
            </>
          )}

          {tab === 'keyboard' && (
            <>
              <div className="plate-display" style={{marginBottom:16}}>
                {plate || <span style={{opacity:0.15,fontSize:16,letterSpacing:0}}>请输入车牌号</span>}
                {plate && plate.length<8 && <span style={{animation:'pulse 1s step-end infinite',color:'var(--accent)'}}>|</span>}
              </div>
              <div style={{display:'flex',flexDirection:'column',gap:7}}>
                <div style={{display:'flex',gap:6,justifyContent:'center'}}>{P.map(p=><button key={p} className="vk-key province" onClick={()=>k(p)}>{p}</button>)}</div>
                <div style={{display:'flex',gap:6,justifyContent:'center'}}>{L.slice(0,13).map(l=><button key={l} className="vk-key" onClick={()=>k(l)}>{l}</button>)}</div>
                <div style={{display:'flex',gap:6,justifyContent:'center'}}>{L.slice(13).map(l=><button key={l} className="vk-key" onClick={()=>k(l)}>{l}</button>)}</div>
                <div style={{display:'flex',gap:6,justifyContent:'center'}}>{N.map(n=><button key={n} className="vk-key" onClick={()=>k(n)}>{n}</button>)}</div>
                <div style={{display:'flex',gap:6,justifyContent:'center'}}>
                  <button className="vk-key del" onClick={del}>删除</button>
                  <button className="vk-key submit" onClick={manual} disabled={loading||plate.length<5}>{loading?'...':'确认入场'}</button>
                </div>
              </div>
            </>
          )}
        </div>
      </div>

      {error && <div className="msg-error">{error}</div>}

      {result && (
        result.blocked ? (
          <div className="glass-card" style={{padding:24,textAlign:'center',borderColor:'rgba(248,113,113,0.3)'}}>
            <div style={{fontSize:18,fontWeight:600,color:'var(--danger)',marginBottom:12}}>禁止入场</div>
            <div className="plate-display" style={{borderColor:'rgba(248,113,113,0.2)',color:'var(--danger)'}}>{result.plate_number}</div>
            <div style={{marginTop:12,fontSize:13,color:'var(--text-secondary)'}}>{result.message}</div>
            <button className="glass-btn glass-btn-secondary" style={{marginTop:16}} onClick={reset}>确认</button>
          </div>
        ) : result.duplicate ? (
          <div className="glass-card" style={{padding:24,textAlign:'center',borderColor:'rgba(251,191,36,0.3)'}}>
            <div style={{fontSize:18,fontWeight:600,color:'#fbbf24',marginBottom:12}}>⚠ 重复入场</div>
            <div className="plate-display" style={{borderColor:'rgba(251,191,36,0.2)',color:'#fbbf24'}}>{result.plate_number}</div>
            <div style={{marginTop:12,fontSize:13,color:'var(--text-secondary)'}}>已于 {result.enter_time} 入场 · {result.message}</div>
            <button className="glass-btn glass-btn-secondary" style={{marginTop:16}} onClick={reset}>确认</button>
          </div>
        ) : (
          <div className="glass-card" style={{padding:24}}>
            <div style={{fontSize:18,fontWeight:600,color:'var(--success)',marginBottom:16}}>✅ 入场成功</div>
            <div className="plate-display">{result.plate_number}</div>
            <div style={{display:'grid',gridTemplateColumns:'1fr 1fr',gap:'8px 20px',marginTop:20,fontSize:13}}>
              <div style={{display:'flex',justifyContent:'space-between',padding:'8px 0',borderBottom:'1px solid rgba(255,255,255,0.05)'}}>
                <span style={{color:'var(--text-muted)'}}>类型</span>
                <span style={{fontWeight:500}}>{result.is_owner?'业主车辆':'临时车辆'}</span>
              </div>
              {result.owner_info && (
                <div style={{display:'flex',justifyContent:'space-between',padding:'8px 0',borderBottom:'1px solid rgba(255,255,255,0.05)'}}>
                  <span style={{color:'var(--text-muted)'}}>车主</span>
                  <span style={{fontWeight:500}}>{result.owner_info.owner_name}</span>
                </div>
              )}
              {result.confidence && (
                <div style={{display:'flex',justifyContent:'space-between',padding:'8px 0',borderBottom:'1px solid rgba(255,255,255,0.05)'}}>
                  <span style={{color:'var(--text-muted)'}}>置信度</span>
                  <span style={{fontWeight:500}}>{(result.confidence*100).toFixed(1)}%</span>
                </div>
              )}
              <div style={{display:'flex',justifyContent:'space-between',padding:'8px 0',borderBottom:'1px solid rgba(255,255,255,0.05)'}}>
                <span style={{color:'var(--text-muted)'}}>入场时间</span>
                <span style={{fontWeight:500}}>{result.timestamp}</span>
              </div>
            </div>
            <button className="glass-btn glass-btn-secondary glass-btn-large" style={{marginTop:20}} onClick={reset}>登记下一辆</button>
          </div>
        )
      )}
    </div>
  )
}
