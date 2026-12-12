"""Frozen synthetic replay fixture. All labels are simulated, not research findings."""
import json, random
from pathlib import Path
ROOT=Path(__file__).resolve().parent
C=json.loads((ROOT/'contract.json').read_text())
R=random.Random(C['seed'])
CHANNELS=['github:repository-search','scholar:paper-search','directory:discovery']

def batch(p,u,dup,key):
    out=[]
    for i in range(C['records_per_query']):
        x=R.random(); status='UNKNOWN' if x<u else 'GOOD' if x<u+(1-u)*p else 'BAD'
        ident=key+':'+str(i)
        if i and R.random()<dup: ident=out[-1]['id'];status=out[-1]['status']
        out.append({'id':ident,'status':status})
    return out

def build():
    tasks=[]
    for n in range(C['task_count']):
        group=C['task_groups'][n%len(C['task_groups'])]; target=['code','paper'][n%2]; other='paper' if target=='code' else 'code'
        preferred=0 if target=='code' else 1
        normal=[.28,.28,.12]; normal[preferred]=.82
        history={target:normal[:],other:normal[::-1]}
        future=normal[:]; counts={target:8,other:8}; u=.07;dup=.05
        if group=='stable': history[other]=normal[:]
        if group=='context_shift': history[other]=[.92,.08,.1] if preferred==1 else [.08,.92,.1];counts[other]=24
        if group=='sparse': counts[target]=1; history[other]=normal[:]
        if group=='unknown_heavy':u=.65
        if group=='duplicates':dup=.65
        if group=='drift':future=normal[:]; future[preferred]=.12;future[1-preferred]=.85
        past=[]; streams={}
        for context in (target,other):
            for ci,ch in enumerate(CHANNELS):
                for b in range(counts[context]):
                    k=f'{n}:h:{context}:{ci}:{b}'
                    past.append({'channel':ch,'context':context,'batch':k,'items':batch(history[context][ci],u,dup,k)})
        for ci,ch in enumerate(CHANNELS):
            streams[ch]=[{'channel':ch,'context':target,'batch':f'{n}:f:{ci}:{b}','items':batch(future[ci],u,dup,f'{n}:f:{ci}:{b}')} for b in range(C['query_budget'])]
        tasks.append({'id':f'T{n:03}','group':group,'context':target,'history':past,'streams':streams})
    return {'scope':'synthetic author-defined tasks; all labels known by simulator only; not a held-out real-world benchmark','channels':CHANNELS,'tasks':tasks}
if __name__=='__main__':
    (ROOT/'fixtures.json').write_text(json.dumps(build(),sort_keys=True,separators=(',',':'))+'\n')
