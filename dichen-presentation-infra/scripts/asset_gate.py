#!/usr/bin/env python3
"""Visual routing and transparent asset validation; never generates artwork."""
from __future__ import annotations
import argparse, hashlib, io, json, math, re, sys
from pathlib import Path
from urllib.parse import unquote, urlparse
import base64
import xml.etree.ElementTree as ET
from PIL import Image, ImageOps, ImageDraw

class AssetError(ValueError): pass

def require(ok, message):
    if not ok: raise AssetError(message)

def ev(path):
    p=Path(path).resolve(strict=True)
    require(p.is_file(), 'Expected asset file')
    return {'path':str(p),'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'bytes':p.stat().st_size}

def current(x):
    try: return ev(x['path'])==x
    except (OSError, KeyError, ValueError, TypeError): return False

AXES=('contour','texture_lighting','organic_detail','depth')
TYPES={'text','data','diagram','simple_geometry','factual_asset','illustration','sticker','background'}

def validate_roster(row, mode, asset_backend):
    """Classification is a host judgment; the resulting route is a deterministic contract."""
    visuals=row.get('visuals')
    require(isinstance(visuals,list),f"Slide {row.get('id')}: explicit visual inventory required (empty only for text-only pages)")
    assets={a['id']:a for a in row.get('assets',[])}
    seen=set(); used=set(); result=[]
    for v in visuals:
        require(isinstance(v,dict),'Invalid visual entry')
        vid=v.get('id'); typ=v.get('type'); route=v.get('route')
        require(isinstance(vid,str) and vid.strip() and vid not in seen,'Visual IDs must be unique'); seen.add(vid)
        require(typ in TYPES,'Unknown visual type')
        require(isinstance(v.get('reason'),str) and v['reason'].strip(),'Specific visual routing reason required')
        axes=v.get('complexity'); require(isinstance(axes,dict) and set(axes)==set(AXES) and all(type(x) is int and 0<=x<=2 for x in axes.values()),'Complexity requires four integer scores, 0-2')
        # Any strong complexity signal, or several moderate ones, requires image route for decorative art.
        high=max(axes.values())==2 or sum(axes.values())>=3
        route_expected='native' if typ in {'text','data','diagram','simple_geometry'} else ('original' if typ=='factual_asset' else ('generated' if high else route))
        if mode=='image' and typ!='factual_asset': route_expected='full-slide-image'
        require(route in {'native','original','generated','full-slide-image'},'Unknown visual route')
        require(route==route_expected,f'Visual {vid}: {typ} / high={high} requires {route_expected}, not {route}')
        require(mode=='image' or route!='full-slide-image','Flattened whole slide requires explicit image-only mode')
        if route=='original' or route=='generated':
            aid=v.get('asset_id'); require(aid in assets,f'Visual {vid}: missing planned asset')
            a=assets[aid]; require(a['kind']==('source' if route=='original' else 'generated'),f'Visual {vid}: asset kind differs from selected route'); used.add(aid)
            if route=='generated':
                require(mode in {'hybrid','image'} and asset_backend!='source-only',f'Visual {vid}: generated art requires an available locked image backend')
                if typ in {'sticker','illustration'}:
                    require(a.get('alpha_required') is True,f'Visual {vid}: generated foreground artwork requires real transparent alpha')
        else:
            require(not v.get('asset_id'),f'Visual {vid}: native object cannot claim a raster asset')
        # High-complexity illustrations cannot be classified as simple geometry to evade the gate.
        if mode!='image' and typ=='simple_geometry': require(not high,f'Visual {vid}: complex decorative geometry must be classified as illustration/sticker and routed to image generation')
        result.append(dict(v,high_complexity=high))
    require(used==set(assets),'Every planned asset must map to an explicit visual inventory entry')
    return result

def alpha_metrics(path):
    with Image.open(path) as src:
        src.load(); require(src.format=='PNG','Transparent foreground must be PNG')
        require('A' in src.getbands() or 'transparency' in src.info,'No alpha channel; opaque white is not transparency')
        im=src.convert('RGBA'); a=im.getchannel('A'); h=a.histogram(); n=im.width*im.height
        box=a.point(lambda x:255 if x>8 else 0).getbbox()
        require(box is not None,'Transparent asset has no visible content')
        require(h[0]/n>=0.01,'Transparent area below 1%; likely an opaque image')
        require(sum(h[32:])/n>=0.01,'Asset has insufficient visible subject')
        require(im.width>=32 and im.height>=32,'Asset too small')
        return {'width':im.width,'height':im.height,'transparent_fraction':round(h[0]/n,6),'visible_fraction':round(sum(h[32:])/n,6),'soft_edge_fraction':round(sum(h[1:255])/n,6),'alpha_bbox':list(box)}

def prepare(input_path,output,report,method,key=None,pad=8):
    """Crop actual alpha or remove a chosen chroma key, never synthesize subject pixels."""
    original=ev(input_path); out=Path(output).resolve(); rep=Path(report).resolve()
    require(out.suffix.lower()=='.png' and out!=Path(original['path']),'Choose a separate PNG output')
    require(not out.exists() and not rep.exists(),'Choose fresh output and report paths')
    require(type(pad) is int and 2<=pad<=64,'Padding 2-64px')
    with Image.open(original['path']) as src:
        src.load(); src=ImageOps.exif_transpose(src); require(src.width*src.height<=30_000_000,'Input image exceeds 30MP safety limit')
        has_alpha='A' in src.getbands() or 'transparency' in src.info; im=src.convert('RGBA')
    if method=='native-alpha': require(has_alpha,'Original image has no alpha; use true-alpha output or approved chroma-key extraction')
    elif method=='chroma-key':
        require(isinstance(key,str) and re.fullmatch(r'#[0-9a-fA-F]{6}',key),'Chroma key must be #RRGGBB')
        rgb=tuple(int(key[i:i+2],16) for i in (1,3,5)); require(max(rgb)-min(rgb)>=100,'Choose a strongly saturated key absent from subject')
        # Fixed conservative key thresholds. Visual review must catch holes, fringe and spill.
        px=im.load()
        for y in range(im.height):
            for x in range(im.width):
                r,g,b,a=px[x,y]; d=math.sqrt(sum((c-k)**2 for c,k in zip((r,g,b),rgb)))
                factor=max(0,min(1,(d-38)/72)); alpha=round(a*factor)
                px[x,y]=(r,g,b,alpha) if alpha else (0,0,0,0)
    else: raise AssetError('Unknown extraction method')
    h=im.getchannel('A').histogram(); n=im.width*im.height
    require(h[0]/n>=0.01,'No meaningful transparency before crop; adding a transparent border cannot pass')
    require(sum(h[32:])/n>=0.01,'No meaningful visible subject before crop')
    box=im.getchannel('A').point(lambda a:255 if a>8 else 0).getbbox(); require(box is not None,'No subject remains after extraction')
    crop=im.crop(box); result=Image.new('RGBA',(crop.width+2*pad,crop.height+2*pad),(0,0,0,0)); result.paste(crop,(pad,pad))
    out.parent.mkdir(parents=True,exist_ok=True); result.save(out); metrics=alpha_metrics(out)
    # Separate inspection sheet: subject against contrasting backgrounds, no visual-generation claim.
    prev=out.with_name(out.stem+'-alpha-review.png'); require(not prev.exists(),'Choose fresh review image path');
    thumb=result.copy(); thumb.thumbnail((600,480)); sheet=Image.new('RGB',(1240,540),'#E0E2E5'); draw=ImageDraw.Draw(sheet)
    for i,(bg,label) in enumerate([('#F7F7F7','LIGHT'),('#151A24','DARK')]):
        x=10+i*620; draw.rectangle((x,10,x+599,529),fill=bg); draw.text((x+10,20),label,fill='#303030' if i==0 else '#FFFFFF'); sheet.paste(thumb,(x+(600-thumb.width)//2,40+(480-thumb.height)//2),thumb)
    sheet.save(prev); require(current(original),'Original changed during processing')
    data={'schema':'dichen.alpha-review.v1','method':method,'key':key,'original':original,'asset':ev(out),'preview':ev(prev),'alpha':metrics,'warning':'Inspect against both light and dark backgrounds. This is extraction, not image generation or an automated visual pass.'}
    rep.parent.mkdir(parents=True,exist_ok=True); rep.write_text(json.dumps(data,indent=2)+'\n'); return data

def validate_alpha_receipt(asset_file,receipt):
    require(receipt.get('alpha_viewed') is True and isinstance(receipt.get('alpha_observation'),str) and receipt['alpha_observation'].strip(),'Inspect the actual light/dark alpha preview for halos, holes, clipped edges and color spill')
    r=receipt.get('alpha_report'); require(isinstance(r,str),'Alpha extraction report path required')
    report_ev=ev(r); report=json.loads(Path(r).read_text()); require(report.get('schema')=='dichen.alpha-review.v1','Wrong alpha report schema')
    require(report['asset']==asset_file and current(report['original']) and current(report['preview']),'Alpha evidence is stale or refers to another asset')
    require(receipt.get('alpha_preview_sha256')==report['preview']['sha256'],'Alpha review must bind the actual inspected preview')
    require(report['alpha']==alpha_metrics(asset_file['path']),'Alpha metrics changed')
    return {'report':report_ev,'original':report['original'],'preview':report['preview']}

def svg_has_asset(svg,asset):
    """Verify a picture is linked or byte-embedded, not merely declared in a roster."""
    path=Path(svg).resolve(); tree=ET.parse(path); expected=asset['sha256']
    for node in tree.iter('{http://www.w3.org/2000/svg}image'):
        href=node.get('{http://www.w3.org/1999/xlink}href') or node.get('href') or ''
        if href.startswith('data:'):
            head,sep,content=href.partition(',')
            if sep and ';base64' in head:
                try:
                    if hashlib.sha256(base64.b64decode(content)).hexdigest()==expected:return True
                except ValueError: pass
        else:
            u=urlparse(href)
            if u.scheme in ('','file') and not u.netloc:
                f=Path(unquote(u.path)); f=(path.parent/f).resolve() if not f.is_absolute() else f.resolve()
                if f.is_file() and hashlib.sha256(f.read_bytes()).hexdigest()==expected:return True
    return False

def main():
    p=argparse.ArgumentParser(description=__doc__); sub=p.add_subparsers(dest='cmd',required=True)
    a=sub.add_parser('prepare'); a.add_argument('--input',required=True); a.add_argument('--output',required=True); a.add_argument('--report',required=True); a.add_argument('--method',choices=['native-alpha','chroma-key'],required=True); a.add_argument('--key'); a.add_argument('--pad',type=int,default=8)
    a=sub.add_parser('inspect'); a.add_argument('--input',required=True)
    x=p.parse_args()
    try: print(json.dumps(prepare(x.input,x.output,x.report,x.method,x.key,x.pad) if x.cmd=='prepare' else alpha_metrics(x.input),indent=2));return 0
    except (OSError, ValueError, KeyError, TypeError) as exc: print(json.dumps({'status':'BLOCKED','reason':str(exc)}),file=sys.stderr);return 2
if __name__=='__main__':raise SystemExit(main())
