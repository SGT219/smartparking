import React, { useState } from 'react'

const API = '/api'
const P = ['京','津','沪','渝','冀','豫','云','辽','黑','湘','皖','鲁','新','苏','浙','赣','鄂','桂','甘','晋','蒙','陕','吉','闽','贵','粤','青','藏','川','宁','琼']
const L = ['A','B','C','D','E','F','G','H','J','K','L','M','N','P','Q','R','S','T','U','V','W','X','Y','Z']
const N = ['1','2','3','4','5','6','7','8','9','0']

export default function PaymentPage() {
  const [plate, setPlate] = useState('')
  const [loading, setLoading] = useState(false)
  const [query, setQuery] = useState(null)
  const [payLoading, setPayLoading] = useState(false)
  const [paid, setPaid] = useState(null)
  const [error, setError] = useState('')

  const k = c => { if(plate.length<8) setPlate(plate+c); setError(''); setQuery(null); setPaid(null) }
  const del = () => { setPlate(plate.slice(0,-1)); setError(''); setQuery(null); setPaid(null) }

  const handleQuery = async () => {
    if(plate.length<5) { setError('请输入完整车牌号'); return }
    setLoading(true); setError(''); setQuery(null); setPaid(null)
    try {
      const r = await fetch(`${API}/payment/query?plate=${encodeURIComponent(plate)}`); const d = await r.json()
      if(d.success) setQuery(d); else setError(d.error||'查询失败')
    } catch { setError('服务器连接失败') } finally { setLoading(false) }
  }

  const handlePay = async () => {
    setPayLoading(true)
    try {
      const r = await fetch(`${API}/payment/pay`, { method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify({plate_number:plate, amount:query.fee}) })
      const d = await r.json()
      if(d.success) setPaid(d); else setError(d.error||'缴费失败')
    } catch { setError('服务器连接失败') } finally { setPayLoading(false) }
  }

  return (
    <div style={{display:'flex',flexDirection:'column',gap:20}}>
      {/* Keyboard Input Card */}
      <div className="glass-card" style={{padding:0,overflow:'hidden'}}>
        <div style={{padding:'16px 20px',borderBottom:'1px solid rgba(255,255,255,0.06)',fontWeight:600,fontSize:'0.95rem'}}>停车缴费</div>
        <div style={{padding:20}}>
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
              <button className="vk-key submit" onClick={handleQuery} disabled={loading||plate.length<5}>
                {loading?'查询中...':'查询费用'}
              </button>
            </div>
          </div>
        </div>
      </div>

      {error && <div className="msg-error">{error}</div>}

      {query && (
        <div className="glass-card" style={{padding:24}}>
          <div style={{fontWeight:600,fontSize:'0.95rem',marginBottom:16}}>费用明细</div>
          <div className="plate-display" style={{fontSize:28}}>{query.plate_number}</div>

          <div style={{display:'grid',gridTemplateColumns:'1fr 1fr',gap:'8px 20px',marginTop:20,fontSize:13}}>
            <div style={{display:'flex',justifyContent:'space-between',padding:'8px 0',borderBottom:'1px solid rgba(255,255,255,0.05)'}}>
              <span style={{color:'var(--text-muted)'}}>类型</span>
              <span style={{fontWeight:500}}>{query.is_owner?'业主':'临时'}</span>
            </div>
            <div style={{display:'flex',justifyContent:'space-between',padding:'8px 0',borderBottom:'1px solid rgba(255,255,255,0.05)'}}>
              <span style={{color:'var(--text-muted)'}}>入场</span>
              <span style={{fontWeight:500}}>{query.enter_time}</span>
            </div>
            <div style={{display:'flex',justifyContent:'space-between',padding:'8px 0',borderBottom:'1px solid rgba(255,255,255,0.05)'}}>
              <span style={{color:'var(--text-muted)'}}>时长</span>
              <span style={{fontWeight:500}}>{query.total_minutes} 分钟</span>
            </div>
            {query.chargeable_minutes!==undefined && (
              <div style={{display:'flex',justifyContent:'space-between',padding:'8px 0',borderBottom:'1px solid rgba(255,255,255,0.05)'}}>
                <span style={{color:'var(--text-muted)'}}>计费</span>
                <span style={{fontWeight:500}}>{query.chargeable_minutes} 分钟</span>
              </div>
            )}
          </div>

          <div style={{textAlign:'center',padding:'24px 0'}}>
            <div className={`fee-number${query.fee===0?' free':''}`}>
              {query.fee===0?'免费':'¥'+query.fee}
            </div>
            <div style={{marginTop:8,fontSize:13,color:'var(--text-muted)'}}>{query.message||query.rate_info?.description}</div>
          </div>

          {query.need_pay && !paid && (
            <button className="glass-btn glass-btn-primary glass-btn-large" onClick={handlePay} disabled={payLoading}>
              {payLoading?'处理中...':`确认缴费 ¥${query.fee}`}
            </button>
          )}
        </div>
      )}

      {paid && (
        <div className="msg-success" style={{textAlign:'center',padding:'20px 24px'}}>
          <div style={{fontSize:17,fontWeight:600,marginBottom:4}}>✅ {paid.message}</div>
          <div style={{fontSize:13,marginTop:4}}>缴费金额：¥{paid.amount}</div>
        </div>
      )}
    </div>
  )
}
