#!/usr/bin/env python3
"""v3 regression of deterministic contracts; synthetic images are not AI-generated.
Review records here are test fixtures for state-machine acceptance, not real QA.
"""
import argparse, copy, json, subprocess, sys, tempfile
from pathlib import Path
from PIL import Image, ImageDraw
import asset_gate as ag
import visual_review as vr

SCRIPT=Path(__file__).with_name('infra.py')

def run_suite(work):
    work=Path(work).resolve(); work.mkdir(parents=True,exist_ok=True); tests=[]
    def call(label, cmd, expected=0):
        r=subprocess.run([sys.executable,'-B',str(SCRIPT),*map(str,cmd)],capture_output=True,text=True)
        tests.append({'test':label,'expected_exit':expected,'actual_exit':r.returncode,'pass':r.returncode==expected,'detail':(r.stderr if r.returncode else r.stdout).strip()[-600:]})
        if r.returncode!=expected: raise AssertionError(f'{label}: expected {expected} got {r.returncode}\n{r.stdout}\n{r.stderr}')
        return json.loads(r.stdout) if r.returncode==0 else None
    def check(label,fn,negative=False):
        try: fn(); ok=not negative; detail='completed'
        except (ValueError,AssertionError,KeyError,OSError) as exc: ok=negative; detail=str(exc)
        tests.append({'test':label,'pass':ok,'detail':detail})
        if not ok:raise AssertionError(label+': '+detail)
    def dump(path,data): path.write_text(json.dumps(data,indent=2)+'\n'); return path
    def vis(vid,typ,route,score=(0,0,0,0),asset_id=None):
        v={'id':vid,'type':typ,'route':route,'reason':'Synthetic route contract fixture','complexity':dict(zip(ag.AXES,score))}
        if asset_id:v['asset_id']=asset_id
        return v
    def edslide(i,source=False): return {'beat':'opening' if i==1 else 'closing','message':1,'job':'Check deterministic test fixture','takeaway':'Illustrative test only','onscreen':'Fixture','transition':'Next test','source_ids':['fixture'] if source else [],'claim_status':'illustrative'}
    ed={'audience':'Test runner','goal':'Validate deterministic contracts','before':'Not run','after':'Run','opening':'Fixture','ending':'Fixture result','stance':'No production claims','setting':'async','messages':['Fixture only'],'sources':{'fixture':{'kind':'observation','locator':'Synthetic local fixture'}},'notes_policy':'not-required','review':{'verdict':'ready','reviewer':'host-editorial','summary':'Synthetic review record for testing','spine':'Fixture','copy':'Fixture','evidence':'No external claims','delivery':'Fixture'}}
    raw=work/'raw.png'; im=Image.new('RGBA',(320,200),(0,0,0,0)); ImageDraw.Draw(im).ellipse((55,25,265,175),fill=(42,125,170,255)); im.save(raw)
    opaque=work/'opaque.png'; Image.new('RGBA',(100,100),(255,255,255,255)).save(opaque)
    chroma=work/'chroma.png'; im=Image.new('RGB',(220,160),'#00FF00');ImageDraw.Draw(im).ellipse((40,20,180,140),fill='#B44265');im.save(chroma)
    art=work/'art.png'; ar=work/'art-alpha.json'
    check('transparent foreground prepared',lambda:ag.prepare(raw,art,ar,'native-alpha'))
    check('opaque RGBA cannot pass by adding transparent padding',lambda:ag.prepare(opaque,work/'bad.png',work/'bad.json','native-alpha'),True)
    check('actual chroma key extraction',lambda:ag.prepare(chroma,work/'key-art.png',work/'key-art.json','chroma-key','#00FF00'))
    check('absent chroma key rejected',lambda:ag.prepare(opaque,work/'bad2.png',work/'bad2.json','chroma-key','#00FF00'),True)
    check('opaque alpha metric rejected',lambda:ag.alpha_metrics(opaque),True)
    art_asset={'id':'art','kind':'generated','path':str(art),'alpha_required':True}
    high=vis('hero','sticker','generated',(2,2,0,1),'art'); simple=vis('arrow','simple_geometry','native'); semantic=vis('chart','data','native',(2,2,2,2))
    check('simple geometry stays native',lambda:ag.validate_roster({'visuals':[simple],'assets':[]},'native',None))
    check('complex quantitative chart stays native',lambda:ag.validate_roster({'visuals':[semantic],'assets':[]},'native',None))
    check('complex sticker uses generated art',lambda:ag.validate_roster({'visuals':[high],'assets':[art_asset]},'hybrid','fixture-backend'))
    check('complex sticker drawn in SVG is rejected',lambda:ag.validate_roster({'visuals':[vis('hero','sticker','native',(2,2,0,0))],'assets':[]},'native',None),True)
    check('complex decoration disguised as simple geometry rejected',lambda:ag.validate_roster({'visuals':[vis('hero','simple_geometry','native',(2,1,0,0))],'assets':[]},'native',None),True)
    check('complex sticker requires alpha',lambda:ag.validate_roster({'visuals':[high],'assets':[dict(art_asset,alpha_required=False)]},'hybrid','fixture-backend'),True)
    check('source-only backend cannot synthesize art',lambda:ag.validate_roster({'visuals':[high],'assets':[art_asset]},'hybrid','source-only'),True)
    check('factual photo cannot be synthesized',lambda:ag.validate_roster({'visuals':[vis('photo','factual_asset','generated',(2,2,1,0),'art')],'assets':[art_asset]},'hybrid','fixture-backend'),True)
    check('unmapped asset rejected',lambda:ag.validate_roster({'visuals':[simple],'assets':[art_asset]},'hybrid','fixture-backend'),True)
    report=json.loads(ar.read_text()); receipt={'visible_checked':True,'backend':'fixture-backend','provenance':'Synthetic fixture for contract regression; no AI call','alpha_report':str(ar),'alpha_viewed':True,'alpha_observation':'Synthetic attestation fixture; not real QA','alpha_preview_sha256':report['preview']['sha256']}
    check('alpha receipt hash binds exact asset and preview',lambda:ag.validate_alpha_receipt(ag.ev(art),receipt))
    check('alpha review missing rejected',lambda:ag.validate_alpha_receipt(ag.ev(art),dict(receipt,alpha_viewed=False)),True)
    check('alpha review stale digest rejected',lambda:ag.validate_alpha_receipt(ag.ev(art),dict(receipt,alpha_preview_sha256='wrong')),True)
    s1=work/'slide1.svg';s2=work/'slide2.svg'
    def source(path,image=None):
        path.write_text('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1280 720"><rect width="1280" height="720" fill="#F1F4F6"/><text x="60" y="100" font-size="44" fill="#142535">Contract fixture</text>'+ (f'<image href="{image.name}" x="100" y="180" width="400" height="300"/>' if image else '')+'</svg>')
    source(s1,art);source(s2)
    assert ag.svg_has_asset(s1,ag.ev(art)) and not ag.svg_has_asset(s2,ag.ev(art))
    plan={'mode':'hybrid','approval':'delegated','approval_note':'Synthetic test only','style':'test style','backend':'ppt-master-native','asset_backend':'fixture-backend','sample_slide':1,'editorial':ed,'slides':[{'id':1,'title':'Alpha fixture','output':str(s1),'editorial':edslide(1),'visuals':[high],'assets':[art_asset]},{'id':2,'title':'Second fixture','output':str(s2),'editorial':edslide(2),'visuals':[simple],'assets':[]}]}
    pf=dump(work/'plan.json',plan); rc=dump(work/'receipt.json',{'art':receipt}); st=work/'state'
    def base(cmd,n=None):return [cmd,'--project',st]+(['--slide',n] if n else [])
    def record_args(cmd,n,path,rcfile=None,backend='ppt-master-native'):return base(cmd,n)+['--output',path,'--backend',backend,'--qa','Synthetic test record','--provenance','Synthetic contract fixture']+(['--review','delegated'] if cmd=='sample' else [])+(['--receipts',rcfile] if rcfile else [])
    def review(n,r,verdict='pass',bad=False):
        checks={k:{'verdict':'pass','observation':'Synthetic contract-test review, not real QA'} for k in vr.CHECKS}
        if bad:checks['asset_routing']['verdict']='fail'
        return {'render_id':r['id'],'page':{'slide':n,'image_sha256':r['image']['sha256'],'viewed':True,'verdict':verdict,'summary':'Synthetic review contract fixture','checks':checks,'issues':[]}}
    call('init v3 hybrid',base('init')+['--plan',pf]);call('sample cannot bypass rendering',record_args('sample',1,s1,rc),2)
    call('dispatch cannot precede sample acceptance',base('dispatch',2)+['--worker','serial-agent'],2)
    r=call('render source with transparent asset',base('render-source',1)); f=dump(work/'r1.json',review(1,r,bad=True));call('pass contradicting failed asset routing rejected',base('review-source',1)+['--review-file',f],2)
    f=dump(f,review(1,r,verdict='fail',bad=True));call('record failed source review',base('review-source',1)+['--review-file',f]);call('failed review blocks sample',record_args('sample',1,s1,rc),2)
    # Re-render actual modified bytes after a failed review.
    original=s1.read_text();s1.write_text(original.replace('Contract fixture','Repaired fixture'))
    call('stale review blocked after source edit',base('review-source',1)+['--review-file',f],2)
    r=call('rerender repaired source',base('render-source',1));f=dump(f,review(1,r));call('record current fixture review',base('review-source',1)+['--review-file',f])
    call('missing asset receipt blocked',record_args('sample',1,s1),2);call('wrong backend blocked',record_args('sample',1,s1,rc,'wrong'),2)
    call('accept fixture sample with alpha evidence',record_args('sample',1,s1,rc));call('incomplete roster blocked',base('verify'),2)
    call('dispatch second slide',base('dispatch',2)+['--worker','serial-agent']);r2=call('render second slide',base('render-source',2));f2=dump(work/'r2.json',review(2,r2));call('review second slide',base('review-source',2)+['--review-file',f2]);call('record second slide',record_args('record',2,s2));call('complete roster verified',base('verify'))
    orig=art.read_bytes();art.write_bytes(orig+b'tamper');call('changed generated asset invalidates evidence',base('verify'),2);art.write_bytes(orig)
    preview=Path(report['preview']['path']); orig=preview.read_bytes();preview.write_bytes(orig+b'tamper');call('changed alpha preview invalidates evidence',base('verify'),2);preview.write_bytes(orig)
    call('restored fixture evidence passes',base('verify'));call('hybrid cannot silently flatten',base('assemble-image')+['--output',work/'bad.pptx'],2)
    call('reopen invalidates accepted source',base('reopen',2)+['--reason','Fixture repair']);call('reopened roster blocked',base('verify'),2)
    return {'status':'PASS','scope':'Deterministic synthetic contract regressions; no image generation, independent reviewer or production aesthetic quality claimed','passed':sum(t['pass'] for t in tests),'total':len(tests),'tests':tests}

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--work',required=True);a=p.parse_args();print(json.dumps(run_suite(a.work),indent=2))
