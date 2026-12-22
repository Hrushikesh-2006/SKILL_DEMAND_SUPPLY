"""Evidence-based career guidance with explicit filters and deterministic calculations."""
import json
import re
from app.index_careers import BLOCK
from app.evidence_retrieval import retrieve_evidence, terms


def guidance(query, role, compare, location, experience, known, hours):
    from app import main
    result=dict(status='no_match',answer='No matching evidence. Which role or skill would you like to explore?',
                sources=[],profiles=[],method='Local indexed evidence and posting analytics',job_evidence=[])
    if BLOCK.search(query):
        return result
    def search(text,kind=None):
        sources=retrieve_evidence(text,data=main.DATA,source_kind=kind)['sources']
        for s in sources:
            s.update(role_id=str(s['id']),skills=[],source_url=s['url'])
            if s not in result['sources']:
                result['sources'].append(s)
        return sources

    official=main.DATA/'official.json'
    meta=json.loads(official.read_text()) if official.exists() else {}
    parts=[]
    q=query.casefold()
    if re.search(r'\bnco\b|occupation code',q):
        hits=search(query)
        if hits:
            result.update(status='available',answer='NCO 2015 classification excerpt · '+hits[0]['locator']+'\n'+hits[0]['body'])
        return result
    if not role and re.search(r'which career|what career|choose a career|best career|which job should',q):
        result.update(status='clarify',answer='Which tasks do you enjoy, what have you already studied, and how much time can you set aside each week? Enter two roles to compare their evidence.')
        return result
    requested=re.search(r'\b([1-9]\d?)\s*(?:hours?|hrs?)\s*(?:a|per|each|/)\s*week',q)
    if requested and int(requested[1])<=80:
        hours=int(requested[1])
    from app.qualifications import answer_course
    extra=main.DATA/'supplement.json'
    if extra.exists() and answer_course(q,json.loads(extra.read_text(encoding='utf-8')),search,result):
        return result
    catalogue=main.DATA/'trades.json'
    if catalogue.exists() and re.search(r'eligibility|nsqf|trade|cts|syllabus|curriculum',q):
        choices=json.loads(catalogue.read_text())['items']
        for item in sorted(choices,key=lambda x:-len(x['trade'])):
            if len(item['trade'])<3 or item['trade'].casefold() not in q:
                continue
            label='DGT CTS · '+item['trade']
            body=f"{label} · NSQF {item['level'] or 'unlisted'} · {item['duration']} · {item['eligibility']}"
            parts.append(body)
            result['sources'].append(dict(title=label,body=body,kind='DGT CTS',locator='Row '+item['number'],
                id='cts'+item['number'],role_id='cts'+item['number'],skills=[],source='DGT CTS register',
                url=item['url'],source_url=item['url']))
            break
    if not role and not parts:
        options=main.explorer_options()
        location=location or next((x for x in sorted(options['locations'],key=len,reverse=True)
                                   if len(x)>2 and re.search(r'\b'+re.escape(x.casefold())+r'\b',q)),None)
        titles=sorted((x for x in options['roles'] if len(x)>3 and re.search(r'\b'+re.escape(x.casefold())+r'\b',q)),
                      key=lambda x:(q.find(x.casefold()),-len(x)))
        if titles:
            role=titles[0]
            compare=compare or next((x for x in titles[1:] if x.casefold() not in role.casefold() and ('compare' in q or ' vs ' in q)),None)
    for target in dict.fromkeys([role,compare]):
        if not target:continue
        stats=main.skill_recommendations(target,location,experience,known.replace(',','|'),'')
        if not stats['observed_postings']:
            parts.append(f'{target}: no postings for these filters. Try a wider location or experience band.')
            continue
        stats["current_skills"]=known.replace(",","|")
        pay=main.explorer_salary(target,location,experience,exact=False)
        skills=stats['recommendations']
        plan=main.skill_roadmap(skills[0]['skill']) if skills else None
        minutes=hours*60
        schedule={'study':minutes//3,'practice':minutes//2,'review':minutes//6}
        profile=dict(hours=hours,schedule=schedule,role=target,stats=stats,pay=pay,plan=plan)
        result['profiles'].append(profile)
        search(target)
        parts.append(f"Titles containing {target} · {stats['observed_postings']:,} matching posting IDs. "
                     +('Priority skills after excluding yours: '+', '.join(f"{s['skill']} ({s['postings']:,})" for s in skills)
                       if skills else 'No additional tagged skills identified.'))
        n=pay['sample_size']
        if n:
            parts.append(f"Monthly INR · middle 50% ₹{pay['p25']:,.0f}–₹{pay['p75']:,.0f}, median ₹{pay['median']:,.0f} from {n} disclosures."
                         +(' Small sample.' if n<30 else ''))
        else:
            parts.append('No comparable disclosed monthly INR pay for these filters.')
        if plan:
            parts.append(f"Suggested first step for {plan['skill']}: {plan['what_first']} "
                         f"For {hours} hours per week, study for {schedule['study']} minutes, practise for {schedule['practice']} and review for {schedule['review']}. "
                         f"Interview practice: explain how you would use {plan['skill']} as a {target}, what could fail and how you would check the result.")
    if len(result['profiles'])==2:
        parts.append('Suggested choice exercise: try a project from each plan, then compare which tasks you enjoyed and can explain independently.')
    if 'intern' in q:
        text=role or ' '.join(terms(q))
        hits=search('internship '+text) if text else []
        if hits:
            parts.append('Internship readiness suggestion: demonstrate one listed skill from '+hits[0]['title']+' in a small project. Stipends are separate from salaries.')
    if 'future' in q or 'outlook' in q or 'forecast' in q:
        search('outlook India')
        parts.append(main.future_outlook()['message']+' WEF employer expectations are qualitative context only.')
    for key in ('copa','sewing'):
        if key in q and key in meta:
            item=meta[key]
            search(key+' entry qualification')
            parts.append(f"{item['title']} · NSQF {item['level']} · {item['eligibility']} · {item['core_hours']} core hours. Reference NOS: "+(', '.join(item['nos']) or 'not extracted'))
    if not parts:
        hits=search(query)
        if hits:
            first=hits[0]
            parts.append('Closest evidence · '+first['title']+' ['+first['locator']+']\n'+first['body'][:320])
            parts.append('Which target role, location and weekly study time should I use for a plan?')
    if parts:
        result.update(status='available' if result['profiles'] or result['sources'] else 'insufficient_evidence',
                      answer='\n\n'.join(parts))
    return result
