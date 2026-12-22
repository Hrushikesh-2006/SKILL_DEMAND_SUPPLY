import React,{useEffect,useState} from 'react'

export default function Account({api}){
 const [user,setUser]=useState(null),[accounts,setAccounts]=useState([]),[register,setRegister]=useState(false)
 const [error,setError]=useState(''),[busy,setBusy]=useState(false)
 async function request(path,method='GET',body){
   const token=sessionStorage.getItem('session')
   const res=await fetch(api+'/auth'+path,{method,headers:{'Content-Type':'application/json',...(token?{Authorization:'Bearer '+token}:{})},body:JSON.stringify(body)})
   const data=await res.json()
   if(!res.ok){
     if(res.status===401) clear()
     throw Error(typeof data.detail==='string'?data.detail:'Check your email and password.')
   }
   return data
 }
 function clear(){
   sessionStorage.removeItem('session')
   setUser(null)
   setAccounts([])
 }
 async function perform(action){
   setError('')
   setBusy(true)
   try{await action()}catch(e){setError(e.message)}finally{setBusy(false)}
 }
 async function refresh(){
   const me=await request('/me')
   setUser(me)
   setAccounts(me.role==='admin'?await request('/accounts'):[])
 }
 useEffect(()=>{if(sessionStorage.getItem('session'))perform(refresh)},[])
 function submit(e){
   e.preventDefault()
   const body=Object.fromEntries(new FormData(e.currentTarget))
   perform(async()=>{
     if(register)await request('/register','POST',body)
     const result=await request('/login','POST',body)
     sessionStorage.setItem('session',result.token)
     setRegister(false)
     await refresh()
   })
 }
 return <section className="panel access">
 <span className="eyebrow">SKILLBRIDGE · ACCOUNT</span>
 {error&&<p role="alert">{error}</p>}
 {user?<><h2>{user.email}</h2><p>Access level · {user.role}</p>
 <button disabled={busy} onClick={()=>perform(async()=>{await request('/logout','POST');clear()})}>Sign out</button>
 {user.role==='admin'&&<><h3>Manage accounts</h3><p>Changing access signs the account out on every device.</p>
 {accounts.map(row=><form key={row.id+row.role} onSubmit={e=>{
   e.preventDefault()
   const role=e.currentTarget.elements.role.value
   perform(async()=>{await request('/accounts/'+row.id,'PATCH',{role});await refresh()})
 }}><label>{row.email}<select name="role" disabled={row.id===user.id} defaultValue={row.role}>
 {['student','government','institution','admin'].map(x=><option key={x}>{x}</option>)}</select></label>
 {row.id!==user.id&&<button disabled={busy}>Save role</button>}</form>)}</>}
 </>:<><h2>{register?'Create a student account':'Sign in'}</h2>
 <p>Explore public analytics freely. Administrators assign additional access.</p>
 <form onSubmit={submit}><label>Email<input required type="email" autoComplete="email" name="email"/></label>
 <label>Password · 12 characters minimum<input required type="password" minLength={12} maxLength={128} name="password" autoComplete={register?'new-password':'current-password'}/></label>
 <button disabled={busy}>{register?'Register':'Sign in'}</button></form>
 <button className="secondary" onClick={()=>{setRegister(!register);setError('')}}>{register?'Back to sign in':'Create an account'}</button></>}
 </section>
}
