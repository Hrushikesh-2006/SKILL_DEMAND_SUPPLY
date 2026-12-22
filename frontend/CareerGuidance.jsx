import React,{useState} from 'react'

export default function CareerGuidance({get,options,api}){
 const [answer,show]=useState(null),[error,fail]=useState(''),[busy,wait]=useState(false)
 async function ask(e){
   e.preventDefault()
   const params=new URLSearchParams(new FormData(e.currentTarget))
   wait(true);fail('');show(null)
   try{show(await get('/career-guide?'+params))}catch(e){fail(e.message)}finally{wait(false)}
 }
 return <section className="panel career">
 <span className="eyebrow">SKILLBRIDGE · LOCAL EVIDENCE</span>
 <h2>AI Career Guidance</h2>
 <p>Ask about a role, an internship, a qualification or the outlook in India. Add your goals for a personal study plan.</p>
 <form onSubmit={ask}>
 <label>Your question<input name="query" aria-label="Career question" required minLength={3} maxLength={500} placeholder="What skills should I learn for a data analyst role?"/></label>
 <div className="context">
 <label>Target role<input list="titles" name="role" placeholder="e.g. Data Analyst"/></label>
 <label>Compare with<input list="titles" name="compare" placeholder="e.g. Sales Manager"/></label>
 <datalist id="titles">{options.roles.map(r=><option key={r}>{r}</option>)}</datalist>
 <label>Location<input list="cities" name="location" placeholder="All locations"/></label>
 <datalist id="cities">{options.locations.map(r=><option key={r}>{r}</option>)}</datalist>
 <label>Experience<select name="experience"><option value="">All levels</option>{options.experience.map(r=><option key={r}>{r}</option>)}</select></label>
 <label>Skills you know<input name="known" placeholder="Excel, SQL"/></label>
 <label>Hours per week<input type="number" name="hours" min="1" max="80" required defaultValue={5}/></label>
 </div><button disabled={busy}>{busy?'Checking evidence…':'Ask assistant'}</button></form>
 {error&&<p role="alert">{error}</p>}
 {answer&&<div aria-live="polite"><h3>Guidance</h3>
 <div style={{whiteSpace:'pre-wrap'}}>{answer.answer}</div>
 {answer.profiles.map(({role,stats,plan,pay,hours})=>{
 const query=new URLSearchParams({role,location:stats.location||'',experience:stats.experience||'',exact:false,current_skills:stats.current_skills})
 return <article className="evidence-card" key={role}><h3>{role} · {stats.location||'All locations'} · {stats.experience||'All levels'}</h3>
 <p>{stats.skill_tag_postings} matching postings have skill tags. These are observations across mixed periods. {pay.note}</p>
 <a href={api+'/skills/recommendations?'+query} target="_blank" rel="noreferrer">Posting evidence ↗</a> · <a href={api+'/explorer/salary?'+query} target="_blank" rel="noreferrer">Pay evidence ↗</a>
 {plan&&<><h3>Suggested study plan · {plan.skill}</h3><p>Spend up to {hours} hours per week. Repeat a week until you meet its check.</p>
 {plan.steps.map((s,i)=><details key={i}><summary>Week {i+1} · {s.step}</summary><p>{s.what_to_learn}</p><b>{s.exercise}</b><p>Check · {s.pass_criterion}</p></details>)}</>}
 </article>})}
 <h3>Source excerpts</h3><p>Examples from the index can cover different locations and experience levels. The metrics above use your filters.</p>
 {answer.sources.map(s=><details key={s.id}><summary>{s.title} · {s.locator}</summary>
 <blockquote>{s.body}</blockquote><small>{s.source} · {s.kind} </small>
 {/^https?:\/\//i.test(s.url)&&<a href={s.url} target="_blank" rel="noreferrer">Source ↗</a>}</details>)}
 <small>{answer.method}</small></div>}
 </section>
}
