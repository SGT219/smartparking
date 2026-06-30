import React, { useState, useRef } from 'react'

const API = '/api'

export default function ExitPage() {
  const [image, setImage] = useState(null)
  const [loading, setLoading] = useState(false)
  const [result, setResult] = useState(null)
  const [error, setError] = useState('')
  const fileRef = useRef(null)

  const handleFile = e => {
    const f = e.target.files?.[0]
    if(f) { setImage(URL.createObjectURL(f)); setResult(null); setError('') }
  }

  const handleExit = async () => {
    const f = fileRef.current?.files?.[0]; if(!f) return
    setLoading(true); setError('')
    const fd = new FormData(); fd.append('image', f)
    try {
      const r = await fetch(`${API}/exit`, { method:'POST', body:fd }); const d = await r.json()
      if(d.success) setResult(d); else setError(d.error||'出场失败')
    } catch { setError('服务器连接失败') } finally { setLoading(false) }
  }

  return (
    <div style={{display:'flex',flexDirection:'column',gap:20}}>
      <div className="glass-card" style={{padding:0,overflow:'hidden'}}>
        <div style={{padding:'16px 20px',borderBottom:'1px solid rgba(255,255,255,0.06)',fontWeight:600,fontSize:'0.95rem'}}>车辆出场</div>
        <div style={{padding:20}}>
          <div className="upload-zone" onClick={()=>fileRef.current?.click()}>
            <input ref={fileRef} type="file" accept="image/*" onChange={handleFile} style={{display:'none'}} />
            {image ? <img src={image} alt="" style={{maxWidth:'100%',maxHeight:240,borderRadius:12,objectFit:'contain'}} />
            : <><div style={{fontSize:40,marginBottom:8,opacity:0.25}}>🚗</div><div style={{fontSize:13,color:'var(--text-muted)'}}>点击上传出场车辆照片</div></>}
          </div>
          {image && (
            <button className="glass-btn glass-btn-primary glass-btn-large" style={{marginTop:16}} onClick={handleExit} disabled={loading}>
              {loading ? <><span className="spinner" /> 校验中...</> : '开始校验'}
            </button>
          )}
        </div>
      </div>

      {error && <div className="msg-error">{error}</div>}

      {result && (
        result.need_pay ? (
          <div className="glass-card" style={{padding:24,textAlign:'center',borderColor:'rgba(251,191,36,0.3)'}}>
            <div style={{fontSize:18,fontWeight:600,color:'#fbbf24',marginBottom:12}}>⚠ 需先缴费</div>
            <div className="plate-display" style={{borderColor:'rgba(251,191,36,0.2)',color:'#fbbf24'}}>{result.plate_number}</div>
            <div style={{marginTop:12}}>
              <div style={{fontSize:13,color:'var(--text-secondary)'}}>待缴费用：<span style={{fontSize:18,fontWeight:700}}>¥{result.fee}</span></div>
              <div style={{fontSize:13,color:'var(--text-muted)',marginTop:4}}>{result.message}</div>
            </div>
            <a href="/payment" style={{display:'inline-block',marginTop:16,color:'var(--accent)',fontSize:14,fontWeight:500,textDecoration:'none'}}>前往缴费 →</a>
          </div>
        ) : (
          <div className="glass-card" style={{padding:24}}>
            <div style={{fontSize:18,fontWeight:600,color:'var(--success)',marginBottom:16}}>✅ 出场成功</div>
            <div className="plate-display">{result.plate_number}</div>
            <div style={{display:'grid',gridTemplateColumns:'1fr 1fr',gap:'8px 20px',marginTop:20,fontSize:13}}>
              <div style={{display:'flex',justifyContent:'space-between',padding:'8px 0',borderBottom:'1px solid rgba(255,255,255,0.05)'}}>
                <span style={{color:'var(--text-muted)'}}>入场</span><span style={{fontWeight:500}}>{result.enter_time}</span></div>
              <div style={{display:'flex',justifyContent:'space-between',padding:'8px 0',borderBottom:'1px solid rgba(255,255,255,0.05)'}}>
                <span style={{color:'var(--text-muted)'}}>出场</span><span style={{fontWeight:500}}>{result.exit_time}</span></div>
              <div style={{display:'flex',justifyContent:'space-between',padding:'8px 0',borderBottom:'1px solid rgba(255,255,255,0.05)'}}>
                <span style={{color:'var(--text-muted)'}}>时长</span><span style={{fontWeight:500}}>{result.duration_minutes} 分钟</span></div>
              <div style={{display:'flex',justifyContent:'space-between',padding:'8px 0',borderBottom:'1px solid rgba(255,255,255,0.05)'}}>
                <span style={{color:'var(--text-muted)'}}>费用</span><span style={{fontWeight:500}}>{result.fee===0?'免费':`¥${result.fee}`}</span></div>
            </div>
            <div className="msg-success" style={{marginTop:16,textAlign:'center'}}>{result.message}</div>
          </div>
        )
      )}
    </div>
  )
}
