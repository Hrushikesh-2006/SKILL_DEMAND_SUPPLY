"""Ground course answers in the official register and indexed curriculum pages."""
import re
from app.evidence_retrieval import terms


def citation(key,title,body,kind,locator,url,source):
    return dict(id=key,role_id=key,title=title,body=body,kind=kind,locator=locator,
                source=source,url=url,source_url=url,skills=[])


def answer_course(query, supplement, search, result):
    if not supplement:
        return False
    if re.search(r'(?:artificial intelligence|ai) application developer|qg-4[.]5-it-05318',query):
        ai=supplement['ai']
        if search(ai['title'],'ncvet'):
            modules=', '.join(f'{name} ({duration} h)' for name,duration in ai['modules'].items())
            result.update(status='available',answer=(
                f"{ai['title']} · {ai['code']} · NSQF {ai['level']} · {ai['hours']} hours. "
                f"{ai['eligibility']} Modules: {modules}."))
        return True
    if not re.search(r'course|qualification|nsqf|syllabus|curriculum|eligibility|modules|training|learn|\bnos\b',query):
        return False
    parts=[]
    for key,course in supplement['courses'].items():
        title=course['title']
        if title.lower() not in query:
            continue
        if not (search('learning outcomes',key) or search(title,key)):
            continue
        codes=', '.join(course['nos'][:6]) or 'not extracted'
        overview=f"{title} · NSQF {course['level']} · {course['duration']} · {course['eligibility']}. NOS references: {codes}."
        parts.append(overview)
        result['sources'].insert(0,citation(key,title,overview,'DGT CTS','Row '+course['number'],
                                            course['register'],'DGT CTS register'))
        if course['outcomes']:
            focus=set(terms(query))
            example=max(reversed(course['outcomes']),key=lambda x:len(focus & set(terms(x['text']))))
            body=example['text']+' ('+', '.join(example['codes'])+')'
            parts.append('Example learning outcome: '+body)
            result['sources'].insert(0,citation(key+'-outcome',title,body,key,
                f"PDF p. {example['page']} §5.1",course['url'],'DGT CTS syllabus'))
    if parts:
        result.update(status='available',answer='\n\n'.join(parts))
    return bool(parts)
