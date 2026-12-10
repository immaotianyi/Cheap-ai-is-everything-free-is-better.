#!/usr/bin/env python3
"""Dichen Presentation Infra: independent operational layer, not Codex PPT runtime."""
from __future__ import annotations
import argparse, contextlib, datetime, hashlib, importlib.util, json, os, re, shutil, stat, subprocess, sys, tempfile, time, zipfile
from pathlib import Path, PurePosixPath
import xml.etree.ElementTree as ET
import editorial
import visual_review as visual
import asset_gate

ROOT = Path(__file__).resolve().parent.parent
NATIVE = 'ppt-master-native'
STATE = 'slide-state.json'
SCHEMA = 'dichen.presentation.state.v3'
NS = {'p':'http://schemas.openxmlformats.org/presentationml/2006/main','a':'http://schemas.openxmlformats.org/drawingml/2006/main'}

class GateError(Exception): pass

def require(condition, message):
    if not condition: raise GateError(message)

def now(): return datetime.datetime.now(datetime.timezone.utc).isoformat()
def read(path): return json.loads(Path(path).read_text(encoding='utf-8'))
def digest(path):
    h=hashlib.sha256()
    with Path(path).open('rb') as f:
        for b in iter(lambda:f.read(1024*1024), b''): h.update(b)
    return h.hexdigest()
def evidence(path):
    p=Path(path).resolve(strict=True); require(p.is_file(),f'Not a file: {p}')
    return {'path':str(p),'sha256':digest(p),'bytes':p.stat().st_size}
def unchanged(ev):
    try: return evidence(ev['path'])==ev
    except (OSError, GateError, KeyError): return False

def write(path, obj):
    path=Path(path); path.parent.mkdir(parents=True,exist_ok=True)
    fd,tmp=tempfile.mkstemp(prefix='.state-',dir=path.parent)
    try:
        with os.fdopen(fd,'w',encoding='utf-8') as f:
            json.dump(obj,f,indent=2,ensure_ascii=False); f.write('\n'); f.flush(); os.fsync(f.fileno())
        os.replace(tmp,path)
    finally:
        if os.path.exists(tmp): os.unlink(tmp)

@contextlib.contextmanager
def lock(project):
    p=Path(project).resolve(); p.mkdir(parents=True,exist_ok=True); l=p/'.infra.lock'
    start=time.monotonic()
    while True:
        try: fd=os.open(l,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600); break
        except FileExistsError:
            if time.monotonic()-start>10: raise GateError('State lock busy or stale; inspect owning process before manual recovery')
            time.sleep(.05)
    try:
        os.write(fd,str(os.getpid()).encode()); os.close(fd); yield p
    finally: l.unlink(missing_ok=True)

@contextlib.contextmanager
def state(project):
    with lock(project) as p:
        s=read(p/STATE); require(s.get('schema')==SCHEMA,'Wrong state schema')
        yield s,p
        write(p/STATE,s)

def event(s, kind, slide=None, note=None): s['history'].append({'at':now(),'event':kind,'slide':slide,'note':note})
def job(s,n):
    require(type(n) is int and 1<=n<=len(s['slides']),f'Unknown slide: {n}'); return s['slides'][n-1]

def bootstrap(a):
    meta=read(ROOT/'assets/upstreams.json')['ppt_master']; zpath=ROOT/'assets'/meta['archive']
    require(digest(zpath)==meta['sha256'],'Bundled archive digest mismatch')
    runtime=Path(a.runtime).resolve(); runtime.mkdir(parents=True,exist_ok=True); target=runtime/'ppt-master-6.11.0'
    with zipfile.ZipFile(zpath) as z:
        infos=z.infolist(); require(len(infos)<50000 and sum(i.file_size for i in infos)<250*1024**2,'Unexpected archive size')
        require(len({i.filename for i in infos})==len(infos),'Duplicate archive entries')
        for i in infos:
            p=PurePosixPath(i.filename); mode=i.external_attr>>16
            require(not p.is_absolute() and '..' not in p.parts and '\\' not in i.filename and not stat.S_ISLNK(mode),f'Unsafe archive path {i.filename}')
        if not target.exists():
            tmp=Path(tempfile.mkdtemp(prefix='vendor-',dir=runtime))
            try:
                z.extractall(tmp); tmp.rename(target)
            finally:
                if tmp.exists(): shutil.rmtree(tmp)
        else:
            for i in infos:
                if not i.is_dir():
                    f=target/i.filename; require(f.is_file() and not f.is_symlink() and digest(f)==hashlib.sha256(z.read(i)).hexdigest(),f'Extracted vendor mismatch: {i.filename}')
    subprocess.run([sys.executable,'-B',str(target/'scripts/attribution_guard.py')],check=True)
    require((target/'SKILL.md').is_file() and (target/'workflows/routing.md').is_file(),'Incomplete vendor')
    deps={m:importlib.util.find_spec(m) is not None for m in ['pptx','fitz','PIL','numpy','lxml','filelock','openai','cairosvg']}
    return {'skill_dir':str(target),'version':meta['version'],'archive_sha256':meta['sha256'],'guard':'PASS','dependency_presence_only':deps,'core_present':all(deps[m] for m in ['pptx','fitz','PIL','lxml','cairosvg']),'final_renderer':shutil.which('soffice') or shutil.which('libreoffice')}

def init(a):
    plan_ev=evidence(a.plan); p=read(a.plan)
    require(p.get('mode') in ['native','hybrid','image'],'mode must be native/hybrid/image')
    require(p.get('approval') in ['user','delegated'],'Explicit user approval or delegated decisions required')
    require(isinstance(p.get('approval_note'),str) and p['approval_note'].strip(),'Record approval source')
    require(isinstance(p.get('style'),str) and p['style'].strip(),'Style identity is required')
    mode=p['mode']; backend=p.get('backend')
    if mode=='image': require(p.get('accept_image_only') is True and isinstance(backend,str) and backend.strip() and backend!=NATIVE,'Image route needs explicit editability waiver and named image backend')
    else: require(backend==NATIVE,'Native/hybrid route must use PPT Master native export')
    if mode=='hybrid': require(isinstance(p.get('asset_backend'),str) and p['asset_backend'].strip(),'Hybrid requires selected asset backend (or source-only)')
    slides=p.get('slides'); require(isinstance(slides,list) and 1<=len(slides)<=300,'Invalid roster size')
    ed=editorial.validate(p)
    shared=[evidence(x) for x in p.get('shared_resources',[])]
    require(len({x['path'] for x in shared})==len(shared),'Duplicate shared resource')
    seen=set(); jobs=[]
    for n,row in enumerate(slides,1):
        require(row.get('id')==n and isinstance(row.get('title'),str) and row['title'].strip(),'Slides must use contiguous IDs and titles')
        out=Path(row['output']).expanduser().resolve(); require(out.is_absolute() and out.suffix.lower() in (['.png','.jpg','.jpeg','.webp'] if mode=='image' else ['.svg']),'Wrong output format')
        require(str(out) not in seen,'Duplicate slide output'); seen.add(str(out))
        visuals=asset_gate.validate_roster(row,mode,p.get('asset_backend'))
        assets=[]; ids=set()
        for asset in row.get('assets',[]):
            aid=asset['id']; require(isinstance(aid,str) and aid and aid not in ids,'Asset IDs must be unique within slide'); ids.add(aid)
            kind=asset.get('kind'); require(kind in ['source','generated'],'Asset kind must be source/generated')
            if kind=='source': assets.append({'id':aid,'kind':kind,'file':evidence(asset['path'])})
            else:
                require(mode in ['hybrid','image'],'Generated assets require hybrid/image mode')
                require(mode=='image' or p['asset_backend']!='source-only','source-only hybrid cannot generate assets')
                assets.append({'id':aid,'kind':kind,'path':str(Path(asset['path']).resolve()),'alpha_required':asset.get('alpha_required') is True})
        jobs.append({'id':n,'title':row['title'],'expected_output':str(out),'assets':assets,'status':'pending','attempt':0,'note':row.get('note',''),'editorial':row['editorial'],'visuals':visuals,'visual_history':[]})
    sample=p.get('sample_slide',1); require(type(sample) is int and 1<=sample<=len(jobs),'Invalid sample slide')
    with lock(a.project) as pr:
        require(not (pr/STATE).exists(),'State already exists; use a fresh project')
        s={'schema':SCHEMA,'version':'3.0.0','plan':plan_ev,'mode':mode,'approval':p['approval'],'approval_note':p['approval_note'],'style':p['style'],'backend':backend,'asset_backend':p.get('asset_backend'),'sample_slide':sample,'slides':jobs,'history':[],'editorial':ed,'shared_resources':shared}
        event(s,'initialized'); write(pr/STATE,s)
    return {'status':'initialized','slides':len(jobs),'sample_slide':sample,'mode':mode}

def validate_image(path):
    from PIL import Image
    with Image.open(path) as im:
        require(im.width>0 and im.height>0,'Invalid image dimensions')
        im.verify()

def accept(s,j,a,is_sample=False):
    require(a.backend==s['backend'],'Backend mismatch; no silent fallback')
    require(a.qa.strip(),'Visible QA note required')
    output=evidence(a.output); require(output['path']==j['expected_output'],'Output differs from pinned roster')
    require(visual.source_pass(j),'Current source render and passing pixel review required before recording')
    preview=j['render']['image']
    if a.preview: require(evidence(a.preview)==preview,'Preview must be the recorded source render')
    if s['mode']=='image': validate_image(output['path'])
    else: require(ET.parse(output['path']).getroot().tag=='{http://www.w3.org/2000/svg}svg','Expected valid SVG document')
    receipts=read(a.receipts) if a.receipts else {}; require(isinstance(receipts,dict),'Receipts must be keyed by asset ID')
    used=[]
    for asset in j['assets']:
        rec=receipts.get(asset['id']); require(isinstance(rec,dict) and rec.get('visible_checked') is True,'Missing visual receipt for required asset '+asset['id'])
        if asset['kind']=='source':
            require(unchanged(asset['file']),'Pinned original source asset changed: '+asset['id']); f=asset['file']
        else:
            expected=s['backend'] if s['mode']=='image' else s['asset_backend']; require(rec.get('backend')==expected,'Generated asset backend mismatch: '+asset['id'])
            require(isinstance(rec.get('provenance'),str) and rec['provenance'].strip(),'Generated asset provenance note required')
            f=evidence(asset['path']); validate_image(f['path'])
        alpha=asset_gate.validate_alpha_receipt(f,rec) if asset.get('alpha_required') else None
        if s['mode']!='image': require(asset_gate.svg_has_asset(output['path'],f),'Planned image is not linked or byte-embedded in SVG: '+asset['id'])
        used.append({'id':asset['id'],'file':f,'attestation':rec,'alpha_evidence':alpha})
    require(set(receipts)=={x['id'] for x in j['assets']},'Unplanned asset receipt')
    require(isinstance(a.provenance,str) and a.provenance.strip(),'Backend provenance note required')
    j.update(status='accepted' if is_sample else 'recorded',result={'output':output,'preview':preview,'backend':a.backend,'provenance':a.provenance,'qa_note':a.qa,'assets':used,'recorded_at':now()})

def sample(a):
    with state(a.project) as (s,p):
        j=job(s,a.slide); require(a.slide==s['sample_slide'] and j['status']=='pending','Only the designated pending sample can be accepted')
        require(a.review in ['user','delegated'],'Review must be user or delegated')
        require(a.review=='user' or s['approval']=='delegated','Delegated sample review not authorized')
        accept(s,j,a,True); j['sample_review']=a.review; j['attempt']+=1; event(s,'sample_accepted',j['id'],a.review)
    return {'status':'accepted','slide':a.slide}

def dispatch(a):
    with state(a.project) as (s,p):
        require(job(s,s['sample_slide'])['status']=='accepted' and visual.source_pass(job(s,s['sample_slide'])),'Current sample must be accepted first')
        j=job(s,a.slide); require(j['status']=='pending' and a.slide!=s['sample_slide'],'Only a pending non-sample can dispatch')
        require(a.worker.strip(),'Actual worker label required; use serial-agent if no subagent')
        j.update(status='dispatched',attempt=j['attempt']+1,worker=a.worker); event(s,'dispatched',a.slide,a.worker)
    return {'status':'dispatched','slide':a.slide}

def record(a):
    with state(a.project) as (s,p):
        j=job(s,a.slide); require(j['status']=='dispatched','Slide must be dispatched first')
        accept(s,j,a); event(s,'recorded',a.slide)
    return {'status':'recorded','slide':a.slide}

def block(a):
    with state(a.project) as (s,p):
        j=job(s,a.slide); require(j['status'] in ['pending','dispatched','recorded'],'Cannot block accepted sample; restart with new plan if sample changes')
        require(a.reason.strip(),'Blocker reason required'); j.update(status='blocked',blocker=a.reason); event(s,'blocked',a.slide,a.reason)
    return {'status':'blocked','slide':a.slide}

def retry(a):
    with state(a.project) as (s,p):
        j=job(s,a.slide); require(j['status']=='blocked','Only blocked slides can retry'); j['status']='pending'; j.pop('result',None); j.pop('render',None); j.pop('visual_review',None); event(s,'retry',a.slide,a.reason)
    return {'status':'pending','slide':a.slide}

def verify_state(s):
    issues=[]
    if s.get('schema')!=SCHEMA: return ['Wrong state schema; create a new v3 approved plan']
    if not unchanged(s['plan']): issues.append('Approved roster changed or missing')
    if not all(map(unchanged,s.get('shared_resources',[]))): issues.append('Shared resource changed: start a fresh approved plan and rerender all pages')
    for j in s['slides']:
        n=j['id']; expected='accepted' if n==s['sample_slide'] else 'recorded'
        if j['status']!=expected: issues.append(f'Slide {n}: {j["status"]}; expected {expected}'); continue
        r=j.get('result',{})
        if r.get('backend')!=s['backend']: issues.append(f'Slide {n}: backend mismatch')
        if not visual.source_pass(j): issues.append(f'Slide {n}: source visual evidence is missing, failed, or stale')
        for kind in ['output','preview']:
            if not unchanged(r.get(kind,{})): issues.append(f'Slide {n}: {kind} changed or missing')
        for asset in r.get('assets',[]):
            if not unchanged(asset['file']): issues.append(f'Slide {n}: asset {asset["id"]} changed or missing')
            if asset.get('alpha_evidence') and not all(map(unchanged,asset['alpha_evidence'].values())): issues.append(f'Slide {n}: alpha review evidence changed or missing')
    return issues

def verify(a):
    with lock(a.project) as p: s=read(p/STATE); issues=verify_state(s)
    require(not issues,'; '.join(issues)); return {'status':'PASS','slides':len(s['slides']),'scope':'operational evidence integrity, not visual or factual quality'}

def assemble_image(a):
    from pptx import Presentation
    from pptx.util import Inches
    from PIL import Image
    with lock(a.project) as p:
        s=read(p/STATE); require(s['mode']=='image','Image-only assembly forbidden for native/hybrid'); require(not verify_state(s),'Slide evidence not ready')
        r=Presentation(); r.slide_width=Inches(13.333333 if a.ratio=='16:9' else 10); r.slide_height=Inches(7.5)
        for j in s['slides']:
            f=j['result']['output']['path']
            with Image.open(f) as im: w,h=im.size; im.verify()
            require(w>0 and h>0,'Invalid image dimensions')
            slide=r.slides.add_slide(r.slide_layouts[6]); scale=min(r.slide_width/w,r.slide_height/h); sw,sh=int(w*scale),int(h*scale)
            slide.shapes.add_picture(f,int((r.slide_width-sw)/2),int((r.slide_height-sh)/2),width=sw,height=sh)
            if j['note']: slide.notes_slide.notes_text_frame.text=j['note']
        out=Path(a.output).resolve(); require(out.suffix.lower()=='.pptx' and not out.exists(),'Choose a new .pptx output'); out.parent.mkdir(parents=True,exist_ok=True); r.save(out)
        assembly={'status':'assembled','file':evidence(out),'slides':len(s['slides']),'editability':'picture-only','inputs':[j['result']['output'] for j in s['slides']]}
        write(p/'assembly.json',assembly)
    return assembly

def pptx_audit(path):
    with zipfile.ZipFile(path) as z:
        require(z.testzip() is None,'Corrupt PPTX ZIP'); files=sorted([n for n in z.namelist() if re.fullmatch(r'ppt/slides/slide\d+\.xml',n)],key=lambda n:int(re.search(r'(\d+)\.xml$',n)[1]))
        counts=[]
        for f in files:
            root=ET.fromstring(z.read(f)); counts.append({'native_shapes':len(root.findall('.//p:sp',NS)),'connectors':len(root.findall('.//p:cxnSp',NS)),'text_runs':len(root.findall('.//a:t',NS)),'graphic_frames':len(root.findall('.//p:graphicFrame',NS)),'pictures':len(root.findall('.//p:pic',NS))})
        return counts

def delivery(a):
    with state(a.project) as (s,p):
        issues=verify_state(s); require(not issues,'; '.join(issues)); out=evidence(a.pptx); counts=pptx_audit(out['path']); require(len(counts)==len(s['slides']),'PPTX slide count mismatch')
        if s['mode']=='image':
            require(all(c['pictures']==1 and c['native_shapes']==0 and c['text_runs']==0 and c['graphic_frames']==0 for c in counts),'Unexpected non-picture content for image-only route')
            assembly=read(p/'assembly.json'); require(assembly['file']==out and assembly['inputs']==[j['result']['output'] for j in s['slides']],'Assembly receipt does not bind this PPTX and input images'); post=None
        else:
            require(a.postflight,'Actual official postflight report required'); post=evidence(a.postflight); report=read(post['path'])
            require(report.get('schema')=='ppt-master.pptx-postflight-report.v1' and report.get('status')=='passed' and report.get('checks',{}).get('quality_gate')=='passed','Official postflight not passed')
            require(Path(report['output']['path']).resolve()==Path(out['path']) and report['output']['bytes']==out['bytes'],'Postflight references a different PPTX')
            expected={Path(j['result']['output']['path']).name:j['result']['output']['sha256'] for j in s['slides']}
            actual={x['file']:x['sha256'] for x in report['source']['fingerprint']['files']}
            require(len(expected)==len(s['slides']) and expected==actual,'Postflight SVG fingerprints differ from accepted roster')
            require(report['package']['slides']==len(counts),'Postflight count mismatch')
            require(all(c['text_runs']+c['connectors']+c['graphic_frames']>0 or c['native_shapes']>1 for c in counts),'Native/hybrid deck lacks independent native objects on a slide')
        editorial.verify_notes(out['path'],s['slides'],s['editorial']['notes_policy'])
        dr=s.get('deck_render'); dv=s.get('deck_review')
        require(visual.deck_current(dr,out['path'],visual.source_signature(s['slides'])),'Current final PPTX render required')
        require(isinstance(dv,dict) and dv.get('verdict')=='pass','Passing final exported page and contact-sheet review required')
        visual.validate_deck_review(dv,dr)
        result={'status':'PASS','scope':'file, structural and review-evidence gates; content, aesthetics and backend provenance are host attestations, not automated truth','mode':s['mode'],'pptx':out,'postflight':post,'slides':counts,'deck_render_id':dr['id'],'final_review':dv,'at':now()}
        s['delivery']=result; event(s,'delivery_verified'); write(p/'delivery.json',result)
    return result

def render_source(a):
    with state(a.project) as (s,p):
        j=job(s,a.slide)
        require(j['status']=='dispatched' or (j['id']==s['sample_slide'] and j['status']=='pending'),'Render only dispatched pages or pending sample; reopen accepted pages before revision')
        require(unchanged(s['plan']) and all(map(unchanged,s['shared_resources'])),'Plan or shared resources changed')
        require(all(x['kind']!='source' or unchanged(x['file']) for x in j['assets']),'Original asset changed')
        paths=[x['file']['path'] if x['kind']=='source' else x['path'] for x in j['assets']]+[x['path'] for x in s['shared_resources']]
        r=visual.source_render(j['expected_output'],p/'source-renders'/str(j['id']),s['mode'],paths)
        j['render']=r; j.pop('visual_review',None); j['visual_history'].append({'event':'render','render':r,'at':now()}); event(s,'source_rendered',j['id'],r['id'])
        return r

def review_source(a):
    with state(a.project) as (s,p):
        j=job(s,a.slide); r=j.get('render'); x=read(a.review_file)
        require(j['status']=='dispatched' or (j['id']==s['sample_slide'] and j['status']=='pending'),'Review only in active authoring state')
        require(visual.source_current(r,j['expected_output']),'Source render is missing or stale; render again')
        require(x.get('render_id')==r['id'],'Review references a different render')
        visual.validate_page_review(x.get('page'),r['image'],a.slide)
        j['visual_review']=x; j['visual_history'].append({'event':'review','review':x,'at':now()}); event(s,'source_reviewed',j['id'],x['page']['verdict'])
        return {'slide':a.slide,'verdict':x['page']['verdict'],'render_id':r['id'],'next':'record' if x['page']['verdict']=='pass' else 'repair source, rerender, inspect and review'}

def reopen(a):
    with state(a.project) as (s,p):
        j=job(s,a.slide); require(j['status'] in ('accepted','recorded'),'Only accepted or recorded slides may reopen')
        require(a.reason.strip(),'Specific revision reason required')
        j['visual_history'].append({'event':'reopen','previous_result':j.get('result'),'reason':a.reason,'at':now()})
        j['status']='pending'; j.pop('result',None); j.pop('render',None); j.pop('visual_review',None)
        s.pop('delivery',None); s.pop('deck_review',None); s.pop('deck_render',None); (p/'delivery.json').unlink(missing_ok=True)
        event(s,'reopened',a.slide,a.reason)
        return {'status':'pending','slide':a.slide,'note':'Reaccept sample under same style; dispatch other pages again'}

def render_final(a):
    with state(a.project) as (s,p):
        issues=verify_state(s); require(not issues,'; '.join(issues))
        r=visual.render_deck(a.pptx,p/'deck-renders',visual.source_signature(s['slides']),len(s['slides']))
        s['deck_render']=r; s.pop('deck_review',None); s.pop('delivery',None); (p/'delivery.json').unlink(missing_ok=True)
        s.setdefault('deck_visual_history',[]).append({'event':'render','render':r,'at':now()}); event(s,'deck_rendered',note=r['id'])
        return r

def review_final(a):
    with state(a.project) as (s,p):
        issues=verify_state(s); require(not issues,'; '.join(issues)); r=s.get('deck_render')
        require(r and visual.deck_current(r,r['pptx']['path'],visual.source_signature(s['slides'])),'Final render is missing or stale')
        x=visual.validate_deck_review(read(a.review_file),r); s['deck_review']=x; s.pop('delivery',None); (p/'delivery.json').unlink(missing_ok=True)
        s.setdefault('deck_visual_history',[]).append({'event':'review','review':x,'at':now()}); event(s,'deck_reviewed',note=x['verdict'])
        return {'verdict':x['verdict'],'render_id':r['id'],'next':'delivery' if x['verdict']=='pass' else 'reopen affected source pages, repair, rerender, rebuild and review'}

def main():
    parser=argparse.ArgumentParser(description=__doc__); sub=parser.add_subparsers(dest='cmd',required=True)
    def cmd(name,func,project=True,slide=False):
        p=sub.add_parser(name); p.set_defaults(func=func)
        if project:p.add_argument('--project',required=True)
        if slide:p.add_argument('--slide',type=int,required=True)
        return p
    b=cmd('bootstrap',bootstrap,False); b.add_argument('--runtime',required=True)
    b=cmd('init',init); b.add_argument('--plan',required=True)
    for name,fn in [('sample',sample),('record',record)]:
        b=cmd(name,fn,slide=True)
        for key in ['output','backend','qa','provenance']:b.add_argument('--'+key,required=True)
        b.add_argument('--preview'); b.add_argument('--receipts')
        if name=='sample':b.add_argument('--review',required=True,choices=['user','delegated'])
    b=cmd('dispatch',dispatch,slide=True); b.add_argument('--worker',required=True)
    for name,fn in [('block',block),('retry',retry)]:b=cmd(name,fn,slide=True);b.add_argument('--reason',required=True)
    b=cmd('render-source',render_source,slide=True)
    b=cmd('review-source',review_source,slide=True); b.add_argument('--review-file',required=True)
    b=cmd('reopen',reopen,slide=True); b.add_argument('--reason',required=True)
    b=cmd('render-deck',render_final); b.add_argument('--pptx',required=True)
    b=cmd('review-deck',review_final); b.add_argument('--review-file',required=True)
    cmd('verify',verify)
    b=cmd('assemble-image',assemble_image);b.add_argument('--output',required=True);b.add_argument('--ratio',choices=['16:9','4:3'],default='16:9')
    b=cmd('delivery',delivery);b.add_argument('--pptx',required=True);b.add_argument('--postflight')
    a=parser.parse_args()
    try: print(json.dumps(a.func(a),indent=2,ensure_ascii=False));return 0
    except (GateError,OSError,ValueError,KeyError,TypeError,zipfile.BadZipFile,ET.ParseError,subprocess.CalledProcessError,subprocess.TimeoutExpired,ImportError) as e: print(json.dumps({'status':'BLOCKED','reason':str(e)},ensure_ascii=False),file=sys.stderr);return 2
if __name__=='__main__':raise SystemExit(main())
