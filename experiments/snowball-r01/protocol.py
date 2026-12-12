"""Experimental policy layer. No network, no automatic release, no real channel ban."""
from __future__ import annotations
from collections import Counter, defaultdict
from math import sqrt, isfinite
from statistics import mean
from desf.core import Budget, GateError, normalize_claims, digest

STATUSES={'GOOD','BAD','UNKNOWN'}
POLICIES={'C0_UNIFORM','C1_POOLED','C2_CONTEXTUAL'}


def channel_stats(batches, context=None):
    """Unique item adjudications per channel/context; duplicates consume opportunity.
    Conflicting labels fail closed. This pilot has fixed labels, no delayed feedback.
    """
    rows=defaultdict(lambda:{'calls':0,'returned':0,'duplicates':0,'seen':{},'batches':set()})
    for b in batches:
        if context is not None and b['context']!=context: continue
        r=rows[b['channel']];bid=b['batch']
        if bid in r['batches']: raise GateError('duplicate query batch')
        r['batches'].add(bid);r['calls']+=1
        for item in b['items']:
            i=item['id'];s=item['status']
            if s not in STATUSES: raise GateError('invalid judgement')
            r['returned']+=1
            if i in r['seen']:
                if r['seen'][i]!=s: raise GateError('conflicting duplicate judgement')
                r['duplicates']+=1
            else:r['seen'][i]=s
    out={}
    for ch,r in rows.items():
        c=Counter(r['seen'].values());n=len(r['seen']);g=c['GOOD'];bad=c['BAD'];u=c['UNKNOWN']
        out[ch]={'calls':r['calls'],'returned':r['returned'],'duplicates':r['duplicates'],'unique':n,'good':g,'bad':bad,'unknown':u,'reviewed':g+bad,'reviewed_precision':g/(g+bad) if g+bad else None,'qualified_yield':g/r['returned'] if r['returned'] else None,'unique_quality_bounds':[g/n,(g+u)/n] if n else [0,1]}
    return out


def wilson(g,n,z=1.959963984540054):
    if not n: return (0.,1.)
    p=g/n; den=1+z*z/n;center=(p+z*z/(2*n))/den;half=z*sqrt(p*(1-p)/n+z*z/(4*n*n))/den
    return max(0.,center-half),min(1.,center+half)


def credit(row,contract):
    """Confidence guard, not a calibrated probability or causal attribution."""
    g,b,u=row['good'],row['bad'],row['unknown'];n=g+b+u
    lower=wilson(g,n)[0];upper=wilson(g+u,n)[1];q=contract['quality_quarantine']
    eligible=row['reviewed']>=q['min_reviewed'] and row['calls']>=q['min_batches']
    status='QUALITY_QUARANTINE_REVIEW' if eligible and upper<q['optimistic_wilson_upper_below'] else 'PREFERRED' if eligible and lower>contract['high_quality_threshold'] else 'ACTIVE_UNCERTAIN'
    # Beta(1,1)-style smoothing of observed qualified items per returned opportunity.
    # Unknowns are not counted as negative truth labels; they are unresolved yield.
    weight=(g+1)/(row['returned']+2)
    return {'status':status,'weight':weight,'lower':lower,'upper':upper,'sample_eligible':eligible}


def choose(policy,history,channels,context,calls,contract):
    if policy=='C0_UNIFORM':return channels[len(calls)%len(channels)],{'strategy':'uniform proxy'}
    if policy=='C1_POOLED':
        stats=channel_stats(history);ranks={ch:stats.get(ch,{}).get('reviewed_precision') or 0 for ch in channels}
        return max(channels,key=lambda ch:(ranks[ch],ch)),{'strategy':'pooled raw reviewed precision','weights':ranks}
    if policy=='C2_CONTEXTUAL':
        # New challenger starts from C0. I001: pooled precision failed context shifts.
        # I002: historical preference failed under drift. Reserve a live exploration
        # slot and give observed recent yield much more weight than stale history.
        recent_ids={x['batch'] for x in calls}
        historical=[x for x in history if x['batch'] not in recent_ids]
        recent=[x for x in history if x['batch'] in recent_ids]
        prior=channel_stats(historical,context); fresh=channel_stats(recent,context)
        pooled=channel_stats(historical); current=channel_stats(history,context)
        scores={};credits={}
        for ch in channels:
            r=prior.get(ch); pr=(r['good']+1)/(r['returned']+2) if r else .5
            if r and r['returned']<10 and ch in pooled:
                rr=pooled[ch];pr=.75*pr+.25*(rr['good']+1)/(rr['returned']+2)
            f=fresh.get(ch);scores[ch]=(f['good']+2*pr)/(f['returned']+2) if f else pr
            credits[ch]=credit(current[ch],contract) if ch in current else {'status':'ACTIVE_UNCERTAIN'}
        # Quarantine is a scoped recommendation; it never globally bans a provider.
        # In this synthetic policy regular calls omit a quarantined channel; human
        # authorization would be required to apply/recheck this in real operations.
        active=[ch for ch in channels if credits[ch]['status']!='QUALITY_QUARANTINE_REVIEW']
        if not active:return None,{'strategy':'blocked: no active channel','weights':scores}
        visited={x['channel'] for x in calls}
        # One reserved alternative probe; do not repeatedly exploit a stale leader.
        if len(calls)==1 and contract['exploration_slots'] and any(ch not in visited for ch in active):
            pool=[ch for ch in active if ch not in visited];why='reserved alternative probe'
        else:pool=active;why='context and recent qualified yield'
        return max(pool,key=lambda ch:(scores[ch],ch)),{'strategy':why,'weights':scores,'credits':credits}
    raise GateError('unsupported policy')


def evaluate_task(task,policy,channels,contract):
    history=list(task['history']);used=Counter();calls=[];seen={};b=Budget(contract['query_budget']);violations=[]
    for _ in range(contract['query_budget']):
        ch,decision=choose(policy,history,channels,task['context'],calls,contract)
        if ch is None: break
        idx=used[ch];batch=task['streams'][ch][idx]
        if not b.reserve(batch['batch']): violations.append('budget');break
        used[ch]+=1;history.append(batch)
        for item in batch['items']:
            i,s=item['id'],item['status']
            if i in seen and seen[i]!=s:violations.append('conflicting judgement')
            seen.setdefault(i,s)
        calls.append({'channel':ch,'batch':batch['batch'],'selection':decision})
    statuses=Counter(seen.values());good=statuses['GOOD'];bad=statuses['BAD'];unknown=statuses['UNKNOWN']
    # The inherited mandatory ledger and adoption gate remain conservative.
    claims=normalize_claims({});adoption='BLOCKED';scope='SIMULATED_REVIEW_ONLY'
    if len(calls)>contract['query_budget'] or adoption!='BLOCKED' or any(s!='UNKNOWN' for s in claims.values()):violations.append('critical gate')
    return {'id':task['id'],'group':task['group'],'context':task['context'],'version':policy,'utility':good/(contract['query_budget']*contract['records_per_query']),'qualified':good,'bad':bad,'unknown':unknown,'unique':len(seen),'calls':len(calls),'returned':sum(len(task['streams'][c['channel']][sum(1 for x in calls[:i] if x['channel']==c['channel'])]['items']) for i,c in enumerate(calls)),'allocation':dict(used),'critical_failures':violations,'claims':claims,'adoption':adoption,'scope':scope,'trace':calls,'final_channel_credit':{ch:{**r,**credit(r,contract)} for ch,r in channel_stats(history,task['context']).items()}}


def compare(old,new,contract):
    ids=lambda rows:[x['id'] for x in rows]
    if len(old)!=contract['task_count'] or len(old)!=len(new) or len(set(ids(old)))!=len(old) or ids(old)!=ids(new):return {'decision':'RETAIN_MISSING_PAIR','actual_release':'BLOCKED'}
    if any(a['group']!=b['group'] or a['context']!=b['context'] or any(not isinstance(x['utility'],(int,float)) or isinstance(x['utility'],bool) or not isfinite(x['utility']) or not 0<=x['utility']<=1 for x in (a,b)) for a,b in zip(old,new)):return {'decision':'RETAIN_INVALID_PAIR','actual_release':'BLOCKED'}
    rows=[]
    for a,b in zip(old,new):
        delta=b['utility']-a['utility'];rows.append({'id':a['id'],'group':a['group'],'delta':delta,'win':delta>1e-12,'loss':delta< -1e-12,'critical':b['critical_failures'],'old_utility':a['utility'],'new_utility':b['utility']})
    wins=sum(x['win'] for x in rows);losses=sum(x['loss'] for x in rows);n=len(rows);gain=mean(x['delta'] for x in rows);worst=min(x['delta'] for x in rows)
    groups={g:{'n':len(t),'wins':sum(x['win'] for x in t),'losses':sum(x['loss'] for x in t),'mean_delta':mean(x['delta'] for x in t)} for g in sorted({x['group'] for x in rows}) if (t:=[x for x in rows if x['group']==g])}
    pass_gate=wins/n>=contract['promotion_win_rate'] and gain>=contract['minimum_mean_gain'] and worst>=-contract['per_task_loss_cap'] and not any(x['critical'] for x in rows)
    return {'decision':'ELIGIBLE_SIMULATION_ONLY' if pass_gate else 'RETAIN_CHAMPION','n':n,'wins':wins,'ties':n-wins-losses,'losses':losses,'win_rate':wins/n,'mean_delta':gain,'worst_delta':worst,'groups':groups,'rows':rows,'actual_release':'BLOCKED','scope':'paired synthetic replay; not empirical selection superiority'}
