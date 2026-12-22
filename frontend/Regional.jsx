import React,{useState,useEffect} from 'react'
export default function Regional({get}){
 const [state,choose]=useState(''),[year,period]=useState('2024-25'),[data,load]=useState(null),[region,select]=useState('all India')
 useEffect(()=>{let active=true
   get('/regional?'+new URLSearchParams({state,year})).then(d=>active&&load(d)).catch(()=>active&&load(null))
   return()=>{active=false}
 },[state,year])
 if(!data?.states?.length)return <p>Run the official data import to view regional indicators.</p>
 const {plfs,pm,copa,sewing}=data.sources
 return <section className="panel career">
 <span className="eyebrow">PUBLIC DATA · REGIONAL CONTEXT</span>
 <h2>PMKVY training by district</h2>
 <div className="context"><label>Training state<select value={state||data.state} onChange={e=>choose(e.target.value)}>{data.states.map(x=><option key={x}>{x}</option>)}</select></label>
 <label>Financial year<select value={year} onChange={e=>period(e.target.value)}>{['2024-25','2023-24','2022-23','2021-22','2020-21'].map(x=><option key={x}>{x}</option>)}</select></label></div>
 <p>Candidates trained or oriented. Dashes are omitted. Counts do not establish certification, placement or available workforce.</p>
 <div className="districts">{data.items.map(r=><div key={r.district}>{r.district} · <b>{r.trained_or_oriented.toLocaleString('en-IN')}</b><meter min="0" max={Math.max(...data.items.map(x=>x.trained_or_oriented))} value={r.trained_or_oriented}/></div>)}</div>
 {!data.items.length&&<p>No reported counts for this selection.</p>}
 <a href={pm.url}>{pm.title}</a>
 {plfs&&<><h2>Worker population ratio · {plfs.wpr_percent[region]}%</h2>
 <label>PLFS area<select value={region} onChange={e=>select(e.target.value)}>{Object.keys(plfs.wpr_percent).map(x=><option key={x}>{x}</option>)}</select></label>
 <p>Employed share of people aged 15+, rural and urban combined. This percentage cannot measure a role-level skill shortage.</p><a href={plfs.url+'#page='+plfs.page}>{plfs.title}</a></>}
 <h2>Training routes</h2>{[copa,sewing].filter(Boolean).map(r=><article key={r.url}><a href={r.url}>{r.title}</a><p>NSQF {r.level} · {r.eligibility} · {r.core_hours} core hours</p></article>)}
 </section>
}
