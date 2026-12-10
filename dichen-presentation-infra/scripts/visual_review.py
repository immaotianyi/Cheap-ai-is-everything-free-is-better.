"""Render actual sources and final PPTX; bind review attestations to image hashes.
No model calls. A real host must open the emitted images before recording review.
"""
from __future__ import annotations
import hashlib, json, os, re, shutil, subprocess, tempfile, uuid
from pathlib import Path
from urllib.parse import urlparse, unquote
from PIL import Image, ImageOps, ImageDraw

class ReviewError(ValueError): pass

def check(ok,msg):
    if not ok: raise ReviewError(msg)

def ev(path):
    p=Path(path).resolve(strict=True); check(p.is_file(),f'Not a file: {p}')
    h=hashlib.sha256()
    with p.open('rb') as f:
        for block in iter(lambda:f.read(1024*1024),b''):h.update(block)
    return {'path':str(p),'sha256':h.hexdigest(),'bytes':p.stat().st_size}

def same(x):
    try:return ev(x['path'])==x
    except (OSError,KeyError,ValueError,TypeError):return False

def record_id():return uuid.uuid4().hex

def source_render(source, root, mode, assets):
    src=ev(source); rid=record_id(); d=Path(root)/rid; d.mkdir(parents=True); out=d/'source.png'; deps={}
    if mode=='image':
        with Image.open(src['path']) as im: im.load(); ImageOps.exif_transpose(im).convert('RGBA').save(out)
        renderer='Pillow decode (not image generation)'
    else:
        from cairosvg.surface import PNGSurface
        import cairosvg
        from cairosvg.url import fetch
        source_path=Path(src['path']); project=source_path.parent.parent.resolve()
        allowed={str(Path(a).resolve()) for a in assets}; allowed.add(src['path'])
        def local_fetch(url, resource_type):
            p=urlparse(url)
            if p.scheme=='data':return fetch(url,resource_type)
            check(p.scheme in ('','file') and not p.netloc,'External render resource blocked; download/authorize locally first')
            q=Path(unquote(p.path)); q=(source_path.parent/q).resolve() if not q.is_absolute() else q.resolve()
            check(str(q) in allowed or q.is_relative_to(project),f'Unapproved resource outside project: {q}')
            f=ev(q); deps[f['path']]=f
            return q.read_bytes()
        PNGSurface.convert(url=source_path.as_uri(),unsafe=False,url_fetcher=local_fetch,output_width=1280,write_to=str(out))
        renderer=f'CairoSVG {cairosvg.__version__} (SVG preview, not PowerPoint rendering)'
    check(same(src),'Source changed during render'); check(all(map(same,deps.values())),'Resource changed during render')
    with Image.open(out) as im: im.verify()
    return {'id':rid,'source':src,'image':ev(out),'dependencies':list(deps.values()),'renderer':renderer}

def source_current(r, output):
    return bool(r and r.get('source',{}).get('path')==output and same(r['source']) and same(r['image']) and all(map(same,r.get('dependencies',[]))))

CHECKS=('readability','hierarchy','alignment','contrast','fidelity','style','density','asset_routing')

def validate_page_review(x, image, slide):
    check(isinstance(x,dict) and x.get('slide')==slide,f'Wrong page review: {slide}')
    check(x.get('image_sha256')==image['sha256'],f'Slide {slide}: review does not bind the current image')
    check(x.get('verdict') in ('pass','fail','unjudgeable'),f'Slide {slide}: invalid verdict')
    check(isinstance(x.get('summary'),str) and x['summary'].strip(),f'Slide {slide}: specific visual observation required')
    check(x.get('viewed') is True,f'Slide {slide}: host must attest viewing actual pixels')
    c=x.get('checks',{});check(isinstance(c,dict) and set(c)==set(CHECKS),f'Slide {slide}: missing visual check dimension')
    for k,v in c.items():check(isinstance(v,dict) and v.get('verdict') in ('pass','fail','not-applicable') and isinstance(v.get('observation'),str) and v['observation'].strip(),f'Slide {slide}: observation required for {k}')
    check(isinstance(x.get('issues'),list),f'Slide {slide}: issues array required')
    for issue in x['issues']:
        check(isinstance(issue,dict) and issue.get('severity') in ('blocker','major','minor') and all(isinstance(issue.get(k),str) and issue[k].strip() for k in ('location','description','fix')),f'Slide {slide}: issue needs severity, location, description and fix')
    if x['verdict']=='pass':
        check(all(v['verdict']!='fail' for v in c.values()),f'Slide {slide}: pass contradicts a failed dimension')
        check(not any(i['severity'] in ('blocker','major') for i in x['issues']),f'Slide {slide}: pass contradicts blocking issue')
    return x

def source_pass(job):
    r=job.get('render'); v=job.get('visual_review',{})
    return source_current(r,job['expected_output']) and v.get('render_id')==r['id'] and v.get('page',{}).get('verdict')=='pass' and v['page'].get('image_sha256')==r['image']['sha256']

def source_signature(slides):
    return hashlib.sha256(json.dumps([{'output':j['result']['output'],'render':j['render']['id'],'review':j['visual_review']['page'],'assets':j['result']['assets']} for j in slides],sort_keys=True,ensure_ascii=False).encode()).hexdigest()

def render_deck(path, root, source_sig, expected):
    import fitz
    source=ev(path); check(Path(source['path']).suffix.lower()=='.pptx','Expected PPTX')
    lo=shutil.which('soffice') or shutil.which('libreoffice'); check(lo,'LibreOffice missing; final rendering blocked')
    rid=record_id(); d=Path(root)/rid; d.mkdir(parents=True)
    with tempfile.TemporaryDirectory(prefix='lo-profile-') as tmp:
        proc=subprocess.run([lo,f'-env:UserInstallation={Path(tmp).as_uri()}','--headless','--convert-to','pdf','--outdir',str(d),source['path']],capture_output=True,text=True,timeout=180)
        check(proc.returncode==0,'LibreOffice export failed: '+proc.stderr[-500:])
    pdf=d/(Path(path).stem+'.pdf'); check(pdf.is_file(),'No PDF generated by LibreOffice')
    pages=[]
    with fitz.open(pdf) as doc:
        check(len(doc)==expected,f'Rendered page count {len(doc)} differs from expected {expected}')
        for i,p in enumerate(doc,1):
            f=d/f'slide-{i:03d}.png'; p.get_pixmap(matrix=fitz.Matrix(1280/p.rect.width,1280/p.rect.width),alpha=False).save(f); pages.append(ev(f))
    contacts=[]
    for offset in range(0,len(pages),4):
        sheet=Image.new('RGB',(1320,820),'#E5E7EB'); draw=ImageDraw.Draw(sheet)
        for k,page in enumerate(pages[offset:offset+4]):
            with Image.open(page['path']) as im: im.thumbnail((640,380)); x=10+(k%2)*650+(640-im.width)//2; y=10+(k//2)*405; sheet.paste(im,(x,y)); draw.text((10+(k%2)*650,y+382),f'Slide {offset+k+1}',fill='black')
        f=d/f'contact-{offset//4+1:03d}.png'; sheet.save(f); contacts.append(ev(f))
    check(same(source),'PPTX changed during render')
    version=subprocess.run([lo,'--version'],capture_output=True,text=True,timeout=10).stdout.strip()
    return {'id':rid,'pptx':source,'source_signature':source_sig,'pdf':ev(pdf),'pages':pages,'contacts':contacts,'renderer':version+' + PyMuPDF '+fitz.VersionBind}

def deck_current(r, path, sig):
    return bool(r and r['pptx']['path']==str(Path(path).resolve()) and r['source_signature']==sig and same(r['pptx']) and same(r['pdf']) and all(map(same,r['pages']+r['contacts'])))

def validate_deck_review(x,r):
    check(isinstance(x,dict) and x.get('render_id')==r['id'],'Review references a different final render')
    check(x.get('contact_sha256')==[i['sha256'] for i in r['contacts']],'Inspect and bind every contact sheet')
    check(x.get('contact_viewed') is True,'Host must attest viewing contact sheets')
    check(isinstance(x.get('rhythm_observation'),str) and x['rhythm_observation'].strip(),'Deck-level visual rhythm observation required')
    check(x.get('verdict') in ('pass','fail','unjudgeable'),'Invalid deck verdict')
    rows=x.get('pages'); check(isinstance(rows,list) and len(rows)==len(r['pages']),'Review every actual exported page at full size')
    for i,(row,img) in enumerate(zip(rows,r['pages']),1):validate_page_review(row,img,i)
    if x['verdict']=='pass':check(all(row['verdict']=='pass' for row in rows),'Deck cannot pass with failing/unjudgeable pages')
    return x
