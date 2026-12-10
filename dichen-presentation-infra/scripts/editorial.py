"""Structural editorial contract; human/host editorial judgments are attestations."""
from __future__ import annotations

class EditorialError(ValueError): pass

def check(ok, msg):
    if not ok: raise EditorialError(msg)

def text(x): return isinstance(x,str) and bool(x.strip())

def validate(plan):
    e=plan.get('editorial'); check(isinstance(e,dict),'Editorial contract required')
    for k in ('audience','goal','before','after','opening','ending','stance'):
        check(text(e.get(k)),f'Editorial field required: {k}')
    check(e.get('setting') in ('live','async','hybrid','faithful-reconstruction'),'Choose an actual presentation setting')
    messages=e.get('messages'); check(isinstance(messages,list) and 1<=len(messages)<=3 and all(map(text,messages)),'One to three audience messages required')
    sources=e.get('sources',{}); check(isinstance(sources,dict) and all(text(k) and isinstance(v,dict) and text(v.get('locator')) and v.get('kind') in ('user','external','calculation','observation') for k,v in sources.items()),'Source ledger requires unique IDs, kind and actual locator')
    check(e.get('notes_policy') in ('required','not-required','preserve'),'Declare speaker-notes policy')
    if e['setting'] in ('live','hybrid') and e['notes_policy']=='not-required': check(text(e.get('notes_waiver')),'Live talk needs notes or a recorded reason for omission')
    r=e.get('review'); check(isinstance(r,dict) and r.get('verdict')=='ready' and r.get('reviewer') in ('host-editorial','user','independent-reader') and text(r.get('summary')),'Editorial review must be ready; no invented audience validation')
    for k in ('spine','copy','evidence','delivery'):
        check(text(r.get(k)),f'Editorial review needs observed finding: {k}')
    covered=set(); rows=plan.get('slides',[])
    for n,row in enumerate(rows,1):
        x=row.get('editorial'); check(isinstance(x,dict),f'Slide {n}: editorial record required')
        for k in ('job','takeaway','onscreen','transition'):
            check(text(x.get(k)),f'Slide {n}: editorial field required: {k}')
        check(x.get('beat') in ('opening','context','tension','evidence','implication','decision','closing','appendix','transition'),f'Slide {n}: missing narrative beat')
        m=x.get('message'); check(type(m) is int and 1<=m<=len(messages),f'Slide {n}: map to an audience message'); covered.add(m)
        refs=x.get('source_ids'); check(isinstance(refs,list) and all(isinstance(v,str) and v in sources for v in refs),f'Slide {n}: unknown source ID')
        status=x.get('claim_status'); check(status in ('sourced','analysis','illustrative','none'),f'Slide {n}: label claim status')
        if status=='sourced': check(bool(refs),f'Slide {n}: sourced claim has no source')
        if e['notes_policy']=='required':
            check(text(row.get('note')),f'Slide {n}: speaker notes missing')
            if refs: check('[Sources]' in row['note'],f'Slide {n}: notes need [Sources] block for cited material')
    check(covered==set(range(1,len(messages)+1)),'Some core messages have no slide')
    return e

def verify_notes(path, slides, policy):
    from pptx import Presentation
    if policy!='required': return
    r=Presentation(str(path)); check(len(r.slides)==len(slides),'Notes deck count mismatch')
    for i,(slide,j) in enumerate(zip(r.slides,slides),1):
        expect=' '.join(j['note'].split())
        actual=' '.join(slide.notes_slide.notes_text_frame.text.split()) if slide.has_notes_slide else ''
        check(expect in actual,f'Slide {i}: expected speaker notes absent or changed in exported PPTX')
