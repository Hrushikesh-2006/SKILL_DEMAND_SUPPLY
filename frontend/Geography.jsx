import React,{useEffect,useState} from 'react'

// Approximate city centres, projected to a local latitude/longitude grid.
const centres={Bengaluru:[77.6,13],Hyderabad:[78.5,17.4],Pune:[73.9,18.5],Mumbai:[72.9,19.1],Chennai:[80.3,13.1],Kolkata:[88.4,22.6],Ahmedabad:[72.6,23],Gurugram:[77,28.46],Noida:[77.4,28.54],'New Delhi':[77.2,28.61],Kochi:[76.3,10],Jaipur:[75.8,26.9],Lucknow:[81,26.85],Bhopal:[77.4,23.3],Indore:[75.9,22.7],Surat:[72.8,21.2],Thiruvananthapuram:[76.95,8.5],Vadodara:[73.2,22.3],Chandigarh:[76.8,30.7],Coimbatore:[77,11],Guwahati:[91.7,26.1],Patna:[85.1,25.6],Bhubaneswar:[85.8,20.3],Nagpur:[79.1,21.1],Visakhapatnam:[83.2,17.7]}
export default function Geography({get,open}){
 const [states,setStates]=useState([]),[mode,change]=useState("city")
 useEffect(()=>{get("/geography?level=state").then(x=>setStates(x.items)).catch(e=>fail(e.message))},[])
 const [rows,setRows]=useState(null),[selected,select]=useState(''),[error,fail]=useState('')
 useEffect(()=>{get('/geography?level=city').then(({items})=>{const mapped=items.filter(x=>Object.hasOwn(centres,x.city));setRows(mapped);select(mapped[0]?.city)}).catch(e=>fail(e.message))},[])
 if(!rows?.length)return <p>{error||(rows?'No city-level evidence available.':'Loading cities…')}</p>
 const current=rows.find(x=>x.city===selected)
 const points=rows.filter(x=>Object.hasOwn(centres,x.city))
 return <section className="panel"><span className="eyebrow">INDIA · CITY COVERAGE</span><h2>Where postings are recorded</h2>
 <label>Coverage<select aria-label="Coverage" value={mode} onChange={e=>change(e.target.value)}><option value="city">City map</option><option value="state">State totals</option></select></label>
 {mode==="state"?<div className="states"><p>{states.reduce((n,r)=>n+r.postings,0).toLocaleString("en-IN")} records with state labels. Select a state to explore roles.</p>
 {states.map(s=><button key={s.state} onClick={()=>open(s.state)}>{s.state} · {s.postings.toLocaleString("en-IN")}<meter value={s.postings} max={states[0].postings}/></button>)}</div>:<div className="geo"><svg viewBox="0 0 500 450" aria-label="India city locations by posting count">
 {/* Public domain · Natural Earth 1:110m land, clipped to the city grid. */}
 <path fill="#204662" stroke="#56819b" d="M492.8,459.0 491.3,450.8 502.9,451.5 522.0,453.8 522.0,459.0ZM237.9,438.6 222.3,442.5 213.7,429.0 210.5,404.6 218.7,377.0 231.1,386.4 239.5,398.4 248.2,416.1 245.5,433.8 237.9,438.6ZM522.0,258.3 513.1,264.7 492.6,276.9 482.6,275.3 471.4,271.4 477.6,250.3 473.8,234.4 459.7,214.8 461.9,208.6 451.4,206.5 438.6,192.6 433.5,183.7 432.5,175.1 429.0,166.9 421.5,157.0 404.9,156.3 406.6,163.3 400.9,172.8 393.3,169.3 390.6,172.4 385.5,170.6 378.6,169.1 376.0,175.3 363.8,175.0 341.6,178.6 342.6,191.4 333.0,201.4 307.1,212.9 286.9,232.9 273.4,243.6 255.5,254.7 255.4,262.5 246.5,266.7 230.3,272.8 221.8,273.7 216.5,286.7 220.2,308.8 221.2,322.9 213.5,339.0 213.4,367.9 204.1,368.7 195.9,381.7 201.4,387.3 185.0,392.1 178.9,403.7 171.7,408.6 154.7,392.7 146.3,368.9 139.4,351.8 133.1,343.7 123.6,327.4 119.1,306.1 116.0,295.5 99.6,272.2 92.2,239.2 86.8,217.5 86.8,196.9 83.4,180.9 57.2,191.1 44.5,189.1 21.0,168.5 29.6,162.3 24.3,155.7 3.2,141.2 -10.0,136.9 -15.4,124.7 -18.0,122.3 -18.0,-17.0 522.0,-17.0Z"/>
 {Array.from({length:8},(_,i)=><path key={i} d={'M0 '+i*60+'h500 M'+(30+i*60)+' 0v450'} stroke="#749eb9" opacity=".17"/>)}
 {points.map(({city,postings},i)=>{
 const [lon,lat]=centres[city],x=(lon-68)*18,y=(32-lat)*17
 return <g key={city} transform={'translate('+x+' '+y+')'} onClick={()=>select(city)} style={{cursor:'pointer'}}>
 <title>{city} · {postings}</title><circle r={4+16*Math.sqrt(postings/rows[0].postings)} fill={selected===city?'#ffcc66':'#30d5be'} opacity=".8"/>
 {(selected===city||i<6&& !['Noida','Gurugram','New Delhi'].includes(city))&&<text fill="white" x={['Mumbai','Bengaluru'].includes(city)?-16:14} textAnchor={['Mumbai','Bengaluru'].includes(city)?'end':'start'} y={city==='Pune'?16:-8} fontSize="14">{city}</text>}</g>})}
 </svg><div><label>City<select value={selected} onChange={e=>select(e.target.value)}>{rows.map(r=><option key={r.city}>{r.city}</option>)}</select></label>
 <h2>{current.postings.toLocaleString('en-IN')}</h2><p>Postings coded to {selected}</p>
 <button onClick={()=>open(selected)}>Explore roles including multi-city listings →</button>
 <p>Circle size reflects records at {points.length} mapped city centres. Other city labels and missing tags are excluded. Coastline · Natural Earth.</p></div></div>}</section>
}
