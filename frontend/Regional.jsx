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
 {data.supplement&&<RecentIndicators data={data.supplement}/>}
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
 {data.catalogue&&<Trades catalogue={data.catalogue}/>}
 <h2>Training routes</h2>{[copa,sewing].filter(Boolean).map(r=><article key={r.url}><a href={r.url}>{r.title}</a><p>NSQF {r.level} · {r.eligibility} · {r.core_hours} core hours</p></article>)}
 </section>
}

function Trades({catalogue}){
 const [filter,change]=useState(''),[number,choose]=useState('')
 const matches=catalogue.items.filter(r=>(r.trade+' '+r.sector).toLowerCase().includes(filter.toLowerCase()))
 const current=matches.find(x=>x.number===number)||matches[0]
 return <><h2>Explore {catalogue.items.length} CTS trade entries</h2>
 <div className="context"><label>Trade or sector<input value={filter} onChange={e=>change(e.target.value)} placeholder="Try electrician"/></label>
 <label>Training route<select value={current?.number||''} onChange={e=>choose(e.target.value)}>
 {matches.map(r=><option key={r.number} value={r.number}>{r.trade} · {r.number}</option>)}</select></label></div>
 {current?<article><b>{current.sector} · NSQF {current.level||'unlisted'} · {current.duration}</b><p>{current.eligibility}</p>
 <a href={current.url}>DGT syllabus or register ↗</a></article>:<p>No matching trade. Try a broader sector.</p>}</>
}

export function PlanningNote({api,portal}){
 const [note,set]=useState(null),[status,report]=useState('')
 const path=api+'/auth/plans/'+portal
 const token=sessionStorage.getItem('session')
 const headers={Authorization:'Bearer '+token,'Content-Type':'application/json'}
 useEffect(()=>{
   let active=true
   if(token)fetch(path,{headers}).then(async res=>{
      if(res.ok){const data=await res.json();if(active)set(data.note)}
   }).catch(()=>report('Workspace unavailable.'))
   return()=>{active=false}
 },[path,token])
 async function save(e){
   e.preventDefault()
   report('Saving…')
   try{
     const res=await fetch(path,{method:'PUT',headers,body:JSON.stringify({note})})
     report(res.ok?'Saved to your account.':'Unable to save. Check your account access.')
   }catch{report('Unable to reach the workspace.')}
 }
 return <section className="panel career"><h2>Private planning notes</h2>
 {note===null?<p>Public indicators are available above. Sign in with {portal} access to keep your own planning notes.</p>:
 <form onSubmit={save}><label>{portal==='government'?'District priorities and evidence still needed':'Course decisions and employer feedback'}
 <textarea value={note} maxLength={2000} rows={5} onChange={e=>{set(e.target.value);report('')}}/></label><button>Save notes</button></form>}
 <p role="status">{status}</p></section>
}

function RecentIndicators({data}){
 const [period,setPeriod]=useState('annual'),[area,setArea]=useState('all India')
 const [scope,setScope]=useState('State'),[choice,setChoice]=useState('Telangana')
 const report=data[period],group=data.training[scope]
 const selected=group.items[choice]?choice:Object.keys(group.items)[0]
 return <section>
 <h2>Employment share · {report.wpr_percent[area]}%</h2>
 <div className="context">
 <label>Survey period<select value={period} onChange={e=>{setArea('all India');setPeriod(e.target.value)}}>
 {['annual','quarter'].map(k=><option value={k} key={k}>{data[k].label}</option>)}</select></label>
 <label>Survey area<select value={area} onChange={e=>setArea(e.target.value)}>{Object.keys(report.wpr_percent).map(x=><option key={x}>{x}</option>)}</select></label></div>
 <p>People aged 15 and above, rural and urban combined. Annual and current-week measures use different reference periods. Avoid direct trend comparisons.</p>
 <a href={report.url+'#page='+report.page}>MoSPI PLFS · Table {report.table} · page {report.page}</a>
 <h2>PMKVY training and certification</h2>
 <div className="context"><label>Breakdown<select value={scope} onChange={e=>setScope(e.target.value)}><option>State</option><option>Sector</option></select></label>
 <label>Reporting group<select value={selected} onChange={e=>setChoice(e.target.value)}>{Object.keys(group.items).map(k=><option key={k}>{k}</option>)}</select></label></div>
 <div className="training-grid"><b>Year</b><b>Trained</b><b>Certified</b>
 {Object.entries(group.items[selected]).map(([year,pair])=><React.Fragment key={year}><span>{year}{year==='2026-27'?'*':''}</span><span>{pair[0].toLocaleString('en-IN')}</span><span>{pair[1].toLocaleString('en-IN')}</span></React.Fragment>)}</div>
 <p>* Through 30 June 2026. Certifications may relate to earlier training. These are separate totals and cannot establish placement or shortage.</p>
 {scope==='State'&&<p>In 2024–25 the published trained total exceeds the listed state sum by 120. Missing state entries are left unknown.</p>}
 <a href={data.training.url}>MSDE · 10 August 2026 · Annexure {scope==='State'?'I':'II'}</a></section>
}
