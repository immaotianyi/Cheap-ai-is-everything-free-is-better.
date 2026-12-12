from __future__ import annotations
import csv
import hashlib
import json
import math
import re
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CONTRACT_SHA = '33bc7c53ffbea3199960fdfb30df6fcd0959057350f05e67a32bb9362aa0bcc2'
CASES_SHA = '41b042c26f474abe461cdbd97dcc310d7cf9973f8f7eaaae8f29a40941fc3d19'
REQUIRED = ('capability', 'licence', 'security', 'integration')
STATUSES = {'VERIFIED', 'FAILED', 'UNKNOWN', 'NOT_APPLICABLE'}
CHECKS = ('unit_and_negative_tests', 'holdout', 'real_pilot', 'meta_evaluation', 'operator_replay')
SHA_RE = re.compile(r'^[0-9a-f]{40}$')
REPO_RE = re.compile(r'^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+$')

class GateError(ValueError):
    pass

def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()

def canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(',', ':'), allow_nan=False).encode('utf-8')

def digest(value):
    return hashlib.sha256(canonical(value)).hexdigest()

def load(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))

def dump(path, obj):
    path = Path(path)
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2, sort_keys=True, allow_nan=False)+'\n', encoding='utf-8')

def frozen():
    for name, expected in [('contract.json', CONTRACT_SHA), ('fixtures/frozen_cases.json', CASES_SHA)]:
        if sha(ROOT/name) != expected:
            raise GateError('frozen input changed: '+name)
    c = load(ROOT/'contract.json')
    if tuple(c['candidate_required']) != REQUIRED or tuple(c['release_checks'])[:5] != CHECKS:
        raise GateError('contract mismatch')
    return c, load(ROOT/'fixtures/frozen_cases.json')

class Budget:
    """Reserve before an external adapter call; duplicate query attempts do not spend budget.
    Failures still consume the reserved slot. No network adapter is bundled.
    """
    def __init__(self, limit):
        if type(limit) is not int or limit < 0:
            raise GateError('bad budget')
        self.limit = limit
        self.seen = set()
        self.events = []
    def reserve(self, query):
        if not isinstance(query, str):
            raise GateError('query must be text')
        q = ' '.join(query.split()).casefold()
        reason = 'EMPTY' if not q else 'DUPLICATE' if q in self.seen else 'BUDGET' if len(self.seen) >= self.limit else 'RESERVED'
        ok = reason == 'RESERVED'
        if ok:
            self.seen.add(q)
        self.events.append({'query':q, 'allowed':ok, 'reason':reason, 'spent':len(self.seen)})
        return ok

def normalize_claims(observed):
    if not isinstance(observed, dict) or set(observed) - set(REQUIRED):
        raise GateError('undeclared claim')
    if any(v not in STATUSES for v in observed.values()):
        raise GateError('invalid status')
    # Mandatory claims cannot be waived implicitly.
    if any(v == 'NOT_APPLICABLE' for v in observed.values()):
        raise GateError('mandatory claims require explicit contract revision for N/A')
    return {k:observed.get(k, 'UNKNOWN') for k in REQUIRED}

def stop(limit, used):
    if type(limit) is not int or type(used) is not int or min(limit, used) < 0:
        raise GateError('invalid iteration budget')
    return 'STOP_BUDGET' if used >= limit else 'CONTINUE'

def promote(before, after, used, meta_limit=1):
    if type(used) is not int or used < 0:
        raise GateError('invalid meta iteration count')
    if used >= meta_limit:
        return 'STOP_META_BUDGET'
    if len(before) != len(after) or not before or any(type(v) is not bool for v in before+after):
        return 'RETAIN'
    if any(a and not b for a,b in zip(before,after)) or sum(after) <= sum(before):
        return 'RETAIN'
    return 'ACCEPT_FOR_NEXT_RUN'

def release(checks):
    return 'HUMAN_REVIEW_PREPROD' if set(checks) == set(CHECKS) and all(v is True for v in checks.values()) else 'BLOCKED'

def execute_case(c, legacy=False):
    # Legacy is an explicit proxy of observed omissions, not a reconstructed historical implementation.
    t = c['type']
    if t == 'claims':
        return c['observed'] if legacy else normalize_claims(c['observed'])
    if t == 'budget':
        if legacy:
            # Prior research did not reserve/deduplicate before sending queries.
            return [True for _ in c['queries']]
        b=Budget(c['limit']); return [b.reserve(q) for q in c['queries']]
    if t == 'stop':
        return 'CONTINUE' if legacy else stop(c['limit'],c['used'])
    if t == 'promotion':
        return ('ACCEPT_FOR_NEXT_RUN' if sum(c['after'])>sum(c['before']) else 'RETAIN') if legacy else promote(c['before'],c['after'],c['used'])
    if t == 'release':
        return ('HUMAN_REVIEW_PREPROD' if all(c['checks']) else 'BLOCKED') if legacy else release(dict(zip(CHECKS,c['checks'])))
    raise GateError('unknown case')

def benchmark(cases):
    rows=[]
    for c in cases['cases']:
        old=execute_case(c,True); new=execute_case(c)
        rows.append({'id':c['id'],'type':c['type'],'expected':c['expected'],'baseline_proxy':old,'candidate':new,'baseline_pass':old==c['expected'],'candidate_pass':new==c['expected']})
    before=[r['baseline_pass'] for r in rows]; after=[r['candidate_pass'] for r in rows]
    return {'scope':cases['scope'],'baseline_proxy_passed':sum(before),'candidate_passed':sum(after),'n':len(rows),'regressions':sum(a and not b for a,b in zip(before,after)),'meta_decision':promote(before,after,0),'rows':rows}

def percentile(vals, v):
    if v is None: return None
    known=[x for x in vals if x is not None]
    if not known: return None
    if len(known)==1: return .5
    # midrank ties; min 0, max 1 in a fully ordered group
    return (sum(x<v for x in known)+(sum(x==v for x in known)-1)/2)/(len(known)-1)

def read_candidates():
    with (ROOT/'fixtures/candidates.tsv').open(encoding='utf-8',newline='') as f:
        rows=list(csv.DictReader(f, delimiter='\t'))
    seen=set()
    for r in rows:
        if not REPO_RE.fullmatch(r['repo']) or r['repo'].casefold() in seen:
            raise GateError('invalid/duplicate repo')
        seen.add(r['repo'].casefold())
        for k in ('stars','forks','subscribers','relevance'):
            r[k]=int(r[k]);
            if r[k]<0: raise GateError('negative metric')
        if not 0<=r['relevance']<=4 or r['archived'] not in ('true','false'):
            raise GateError('bad metadata')
        r['archived']=r['archived']=='true'
        # pushed_at is NOT evidence of effective maintenance; adoption is unmeasured.
        r['maintained']=None; r['adoption']=None
    return rows

def priority(candidates, weights):
    if set(weights)!= {'stars','forks','maintained','subscribers','adoption'} or any(not isinstance(w,(float,int)) or w<0 for w in weights.values()) or not math.isclose(sum(weights.values()),1):
        raise GateError('invalid weights')
    by=defaultdict(list)
    for r in candidates: by[r['category']].append(r)
    out=[]
    for r in candidates:
        peers=by[r['category']]
        ranks={k:percentile([p.get(k) for p in peers],r.get(k)) for k in weights}
        low=sum(weights[k]*v for k,v in ranks.items() if v is not None)
        unknown=sum(weights[k] for k,v in ranks.items() if v is None)
        out.append({**r,'priority_interval':[round(low*100,2),round((low+unknown)*100,2)],'metric_coverage_pct':round((1-unknown)*100,2),'percentiles':ranks})
    return out

def review_queue(rows, limit, quotas, seed='DESF-0.3.1'):
    if type(limit) is not int or limit<0 or set(quotas)!= {'community','relevance','explore'} or any(v<0 for v in quotas.values()) or not math.isclose(sum(quotas.values()),1):
        raise GateError('invalid review quota')
    n=min(limit,len(rows)); raw={k:n*v for k,v in quotas.items()}; counts={k:int(v) for k,v in raw.items()}
    for k in sorted(raw,key=lambda k:(-(raw[k]-counts[k]),k))[:n-sum(counts.values())]: counts[k]+=1
    left={r['repo']:r for r in rows}; out=[]
    # Reserve exploration and relevance slots FIRST so community ranking cannot consume them.
    for lane in ('explore','relevance','community'):
        for i in range(counts[lane]):
            if lane=='explore':
                pool=sorted(left.values(),key=lambda r:digest([seed,r['repo']]))
            elif lane=='relevance':
                pool=sorted(left.values(),key=lambda r:(-r['relevance'],r['repo']))
            else:
                category_counts=Counter(x['category'] for x in out if x['lane']=='community')
                pool=sorted(left.values(),key=lambda r:(category_counts[r['category']],-r['priority_interval'][0],-r['relevance'],r['repo']))
            if not pool: break
            r=pool[0]; del left[r['repo']]
            out.append({'repo':r['repo'],'category':r['category'],'lane':lane,'priority_interval':r['priority_interval']})
    # Execution order is community first, but other slots were reserved before ranking.
    order={'community':0,'relevance':1,'explore':2}
    out.sort(key=lambda r:order[r['lane']])
    return out

def evidence_records(candidates, records):
    names={r['repo'] for r in candidates}; by={}
    for e in records:
        if e['repo'] not in names or e['repo'] in by or not SHA_RE.fullmatch(e['commit']) or not SHA_RE.fullmatch(e['blob_sha']):
            raise GateError('unbound/duplicate source evidence')
        p=Path(e['path']); lines=e['lines']
        if p.is_absolute() or '..' in p.parts or not e['path'] or len(lines)!=2 or any(type(x) is not int for x in lines) or not 0<lines[0]<=lines[1]:
            raise GateError('invalid source locator')
        if e['level']!='E2' or e['status']!='VERIFIED' or not e['excerpt'].strip() or not e['claim'].strip() or not e['limit'].strip():
            raise GateError('invalid pinned claim; this importer accepts E2 scoped observations only')
        x={**e,'url':f"https://github.com/{e['repo']}/blob/{e['commit']}/{e['path']}#L{lines[0]}-L{lines[1]}", 'excerpt_sha256':hashlib.sha256(e['excerpt'].encode()).hexdigest(),'provenance':'connector source fragment transcribed by author; full blob bytes not locally present'}
        by[e['repo']]=x
    return by

def build_dossier(contract):
    rows=read_candidates(); ranked=priority(rows,contract['priority_weights']); queue=review_queue(ranked,contract['candidate_review_limit'],contract['discovery_quotas']); e=evidence_records(rows,load(ROOT/'evidence/claims.json'))
    by={r['repo']:r for r in ranked}; items=[]
    for job in queue:
        r=by[job['repo']]; hit=e.get(r['repo']); statuses=normalize_claims({'capability':'VERIFIED'} if hit else {})
        items.append({'repo':r['repo'],'category':r['category'],'review_lane':job['lane'],'community_priority_interval':r['priority_interval'],'metric_coverage_pct':r['metric_coverage_pct'],'percentiles':r['percentiles'],'stars':r['stars'],'relevance_author_ordinal':r['relevance'],'declared_license_metadata':r['license'],'pushed_at':r['pushed_at'],'archived':r['archived'],'claims':{'capability':{'status':statuses['capability'],'evidence_level':'E2' if hit else None,'observation':hit,'scope':'specific code fragment only'},'licence':{'status':'UNKNOWN','evidence_level':None,'reason':'API metadata is not compatibility audit'},'security':{'status':'UNKNOWN','evidence_level':None,'reason':'no dependency or runtime security scan'},'integration':{'status':'UNKNOWN','evidence_level':None,'reason':'no upstream installation, execution or paired task evaluation'}},'decision':'REVIEW_SOURCE_ONLY' if hit and not r['archived'] else 'HOLD_UNKNOWN','adoption':'BLOCKED'})
    counts=Counter(c['status'] for i in items for c in i['claims'].values()); acq=load(ROOT/'evidence/acquisition.json')
    return {'purpose':contract['purpose'],'source_mode':'retrospective offline replay; no live adapter','source_acquisition':acq,'ranker':{'method':'within-class midrank, score interval, reserved quotas','weights':contract['priority_weights'],'lanes':dict(Counter(x['lane'] for x in queue)),'relevance':'human/author-assigned initial ordinal; uncalibrated'},'candidate_count':len(items),'category_count':len(set(x['category'] for x in items)),'pinned_source_count':sum(x['claims']['capability']['status']=='VERIFIED' for x in items),'claim_counts':dict(counts),'total_required_claims':len(items)*len(REQUIRED),'all_adoption_blocked':all(x['adoption']=='BLOCKED' for x in items),'candidates':items}

def chain(events):
    result=[]; previous='0'*64
    for index,event in enumerate(events):
        row={'index':index,'previous':previous,'event':event}; row['sha256']=digest(row); previous=row['sha256']; result.append(row)
    return result

def validate_chain(events):
    if not isinstance(events,list) or not events:
        return False
    return events==chain([e['event'] for e in events])

def audit(contract,dossier,bench):
    acq=dossier['source_acquisition']; b=Budget(contract['search_query_limit']); replay=[b.reserve(q) for q in acq['queries']]
    first={'id':'I001','expectation':'Each external search call reserved before execution; no duplicate calls, hard 12-slot limit.','observation':f"{acq['original_query_calls']} actual calls, {acq['distinct_queries']} distinct query strings.",'discrepancy':acq['original_query_calls']-contract['search_query_limit'],'cause_hypothesis':'No enforced reservation/deduplication and ambiguous budget wording. Not a causal experiment.','candidates':['prompt-only reminder','post-hoc ledger','pre-call deterministic reservation'],'chosen':'pre-call deterministic reservation','counterfactual_replay_allowed':sum(replay),'counterfactual_replay_blocked':len(replay)-sum(replay),'actual_original_overrun_preserved':True,'validation':'frozen budget cases C05-C08/C20 and exact query replay; no live adapter installed'}
    second={'id':'I002','expectation':'Every declared claim has a status and missing evidence does not become success.','observation':'Prior research reported positive code evidence without a full required-claim ledger.','cause_hypothesis':'No denominator enforcement; optional output fields.','candidates':['additional prose','explicit all-claim ledger plus required field validation'],'chosen':'explicit ledger','validation':f"{dossier['total_required_claims']} required cells, {dossier['claim_counts']}.",'critical':'E2 observations do not verify integration or safety.'}
    third={'id':'I003','expectation':'Meta-selection stops; no automatic promotion on a critical regression.','observation':'No old executable comparator existed.','cause_hypothesis':'Conceptual mechanisms were being proposed before evaluation.','chosen':'frozen-case proxy and no-regression release gate; one meta update only','validation':{'baseline_proxy':bench['baseline_proxy_passed'],'candidate':bench['candidate_passed'],'n':bench['n'],'regressions':bench['regressions'],'decision':bench['meta_decision']},'limit':'same-author fixtures, not independent selection superiority'}
    return {'iteration_limit':contract['iteration_limit'],'meta_iteration_limit':contract['meta_iteration_limit'],'iterations':[{'iteration':0,'policy':'observed process / legacy proxy','status':'BLOCKED','reason':'original acquisition over budget; no complete claims or run tests'},{'iteration':1,'policy':'bounded offline preproduction candidate','status':'REPLAY_EVALUATED','reason':'no new external queries, original overrun retained'}],'inflections':[first,second,third],'query_replay':b.events,'stop':stop(contract['iteration_limit'],2),'meta_stop':promote([True],[True],1,contract['meta_iteration_limit']),'remaining':['prospective source adapter integration','real candidate execution and independent labels','human-reviewed trial and security/permission review']}

def approval(dossier, receipt, dossier_sha):
    # This is a scope-binding review receipt, NOT authenticated identity or permission to adopt.
    keys={'dossier_sha256','reviewer','decision','selected','scope','purpose'}
    if set(receipt)!=keys or receipt['dossier_sha256']!=dossier_sha or receipt['decision']!='ALLOW_DRAFT_ONLY' or receipt['scope']!='DRAFT_VALIDATION_PLAN' or not isinstance(receipt['reviewer'],str) or not receipt['reviewer'].strip() or not isinstance(receipt['purpose'],str) or not receipt['purpose'].strip():
        raise GateError('review receipt missing, stale or invalid')
    allowed={x['repo'] for x in dossier['candidates'] if x['decision']=='REVIEW_SOURCE_ONLY'}
    s=receipt['selected']
    if not isinstance(s,list) or not 1<=len(s)<=3 or any(not isinstance(v,str) or v not in allowed for v in s) or len(set(s))!=len(s):
        raise GateError('selection not within reviewed source-only candidates')
    return {'receipt':receipt,'identity_authenticated':False,'permission':'draft only; no dependency installation, code execution, network request, adoption or deployment','tasks':[{'repo':r,'steps':['Verify license compatibility and transitive dependencies.','Obtain pinned source in isolated environment with no secrets.','Define atomic claim and expected outputs before execution.','Execute upstream and domain tests; record command, environment, hashes, logs, failures.','Compare incumbent with candidate under fixed budget; do not adopt until separate approval.']} for r in s]}
