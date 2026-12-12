from __future__ import annotations
import argparse
import json
import os
import re
import subprocess
import sys
from pathlib import Path
from . import core as c

INPUTS=['contract.json','fixtures/frozen_cases.json','fixtures/candidates.tsv','evidence/acquisition.json','evidence/claims.json','desf/__init__.py','desf/core.py','desf/__main__.py','tests/test_core.py']
OUTPUTS=['dossier.json','benchmark.json','audit.json','events.json','test.log','readiness.json','review_packet.md','review_receipt_template.json']

def render_packet(d, b, a, ready):
    lines=['# DESF 0.3.1 - Human review packet','',f"**Readiness:** `{ready['status']}` (offline review only)", '', 'No candidate is approved for integration, installation, or deployment. Source observations are E2, not runtime tests. The original search overrun is retained.', '', f"Candidates: {d['candidate_count']} / categories: {d['category_count']} / pinned code observations: {d['pinned_source_count']} / required claims: {d['total_required_claims']}; statuses: {d['claim_counts']}.", '', '## Source-only review candidates','', '| Repository | Lane | Star | Priority interval | Scoped source observation |', '|---|---|---:|---:|---|']
    for x in d['candidates']:
        e=x['claims']['capability']['observation']
        if e:
            lines.append(f"| [{x['repo']}]({e['url']}) | {x['review_lane']} | {x['stars']} | {x['community_priority_interval'][0]}-{x['community_priority_interval'][1]} | {e['claim'].replace('|','/')} |")
    lines+=['','## Unknown / hold candidates','',', '.join(x['repo'] for x in d['candidates'] if x['decision']=='HOLD_UNKNOWN'), '', '## Human handoff', '', '1. Read the actual pinned source and limitations for any selected candidate in `dossier.json`.', '2. Confirm the scope of the next validation task. Use `review_receipt_template.json` as a template; choose 1-3 source-only candidates and enter the actual reviewer and purpose.', '3. Run `python -m desf draft --run <run-dir> --receipt <receipt.json> --out <new-file.json>` to generate a validation PLAN only.', '4. Actual third-party tests, licence checks, independent evaluation and adoption need a separate approved environment. No candidate is automatically installed.', '', '## Inflection and stop', '', f"Frozen contract cases: {b['candidate_passed']}/{b['n']} (baseline proxy {b['baseline_proxy_passed']}/{b['n']}; regressions {b['regressions']}). This is an author-defined contract test, not a real-world accuracy experiment.", f"Bounded replay stop: `{a['stop']}`, meta stop: `{a['meta_stop']}`. No further recursive optimization in this run.", '', '## Scope exclusions', '', *['- '+x for x in ready['scope_exclusions']]]
    return '\n'.join(lines)+'\n'

def run(out):
    contract,cases=c.frozen();out=Path(out).resolve()
    if out.exists() and (not out.is_dir() or any(out.iterdir())):raise c.GateError('output must be a new or empty directory')
    out.mkdir(parents=True,exist_ok=True)
    b=c.benchmark(cases);d=c.build_dossier(contract);a=c.audit(contract,d,b)
    # A new local Python process independently recomputes the serialized deterministic artifacts.
    probe=subprocess.run([sys.executable,'-m','desf','probe'],cwd=c.ROOT,capture_output=True,text=True,timeout=20)
    actual_probe=json.loads(probe.stdout) if probe.returncode==0 else {}
    expected_probe={'dossier':c.digest(d),'benchmark':c.digest(b),'audit':c.digest(a)}
    replay_ok=actual_probe==expected_probe
    tests=subprocess.run([sys.executable,'-m','unittest','discover','-s','tests','-v'],cwd=c.ROOT,capture_output=True,text=True,timeout=60)
    testlog=tests.stdout+tests.stderr;(out/'test.log').write_text(testlog,encoding='utf-8')
    match=re.search(r'Ran (\d+) tests?',testlog); ntests=int(match.group(1)) if match else 0
    checks={
        'unit_and_negative_tests':tests.returncode==0 and ntests>=20,
        'holdout':b['candidate_passed']==b['n'] and b['n']==20,
        'real_pilot':d['category_count']>=3 and d['candidate_count']>=6 and d['pinned_source_count']>=6 and sum(d['claim_counts'].values())==d['total_required_claims'] and d['all_adoption_blocked'],
        'meta_evaluation':b['regressions']==0 and b['meta_decision']=='ACCEPT_FOR_NEXT_RUN' and a['stop']=='STOP_BUDGET' and a['meta_stop']=='STOP_META_BUDGET' and a['inflections'][0]['actual_original_overrun_preserved'],
        'operator_replay':replay_ok,
    }
    ready={'status':c.release(checks),'checks':checks,'test_count':ntests,'test_exit_code':tests.returncode,'fresh_process_replay':{'expected':expected_probe,'actual':actual_probe,'exit_code':probe.returncode},'scope_exclusions':contract['scope_exclusions'],'scope':'OFFLINE HUMAN-REVIEW DOSSIER AND DRAFT PLAN ONLY','upstream_runtime_evidence':0,'human_approval':'NOT_GIVEN','original_online_acquisition':'BLOCKED_BUDGET_OVERRUN','meta_promotion_scope':'author-defined frozen contract tests only; not empirical discovery quality'}
    c.dump(out/'dossier.json',d);c.dump(out/'benchmark.json',b);c.dump(out/'audit.json',a);c.dump(out/'readiness.json',ready)
    c.dump(out/'events.json',c.chain([{'type':'frozen_contract','sha256':c.CONTRACT_SHA,'case_sha256':c.CASES_SHA},{'type':'original_acquisition','status':'BLOCKED_BUDGET_OVERRUN','calls':d['source_acquisition']['original_query_calls']},{'type':'replay','dossier_sha256':c.sha(out/'dossier.json')},{'type':'meta','result':b['meta_decision'],'scope':'contract tests','audit_sha256':c.sha(out/'audit.json')},{'type':'stop','reason':a['stop'],'meta':a['meta_stop']},{'type':'readiness','status':ready['status'],'human_approval':'NOT_GIVEN','scope':ready['scope']}]))
    (out/'review_packet.md').write_text(render_packet(d,b,a,ready),encoding='utf-8')
    c.dump(out/'review_receipt_template.json',{'dossier_sha256':c.sha(out/'dossier.json'),'reviewer':'','decision':'PENDING','selected':[],'scope':'DRAFT_VALIDATION_PLAN','purpose':''})
    c.dump(out/'manifest.json',{'inputs':{p:c.sha(c.ROOT/p) for p in INPUTS},'outputs':{p:c.sha(out/p) for p in OUTPUTS},'status':ready['status'],'integrity_note':'SHA-256 binds local files; not a signed provenance or authenticated reviewer.'})
    print(json.dumps({'readiness':ready['status'],'checks':checks,'tests':ntests,'case_passed':b['candidate_passed'],'baseline_proxy':b['baseline_proxy_passed'],'candidates':d['candidate_count'],'source_observations':d['pinned_source_count'],'claim_counts':d['claim_counts'],'path':str(out)},ensure_ascii=False))
    return 0 if ready['status']=='HUMAN_REVIEW_PREPROD' else 1

def verify(out):
    out=Path(out).resolve();contract,cases=c.frozen();m=c.load(out/'manifest.json')
    if set(m['inputs'])!=set(INPUTS) or set(m['outputs'])!=set(OUTPUTS):raise c.GateError('manifest file set mismatch')
    for file,sha in m['inputs'].items():
        if c.sha(c.ROOT/file)!=sha:raise c.GateError('input changed: '+file)
    for file,sha in m['outputs'].items():
        if c.sha(out/file)!=sha:raise c.GateError('output changed: '+file)
    d=c.build_dossier(contract);b=c.benchmark(cases);a=c.audit(contract,d,b)
    for name,expected in [('dossier',d),('benchmark',b),('audit',a)]:
        if c.load(out/(name+'.json'))!=expected:raise c.GateError('deterministic replay mismatch: '+name)
    ready=c.load(out/'readiness.json');events=c.load(out/'events.json')
    if not c.validate_chain(events) or ready['status']!=c.release(ready['checks']) or ready['status']!=m['status'] or events[-1]['event']['status']!=ready['status'] or not d['all_adoption_blocked'] or ready['human_approval']!='NOT_GIVEN':raise c.GateError('state inconsistency')
    # Do not rely only on the self-reported result of a prior run: validate original evidence binding.
    if events[2]['event']['dossier_sha256']!=c.sha(out/'dossier.json') or events[3]['event']['audit_sha256']!=c.sha(out/'audit.json'):raise c.GateError('event evidence digest mismatch')
    return ready,d

def main():
    p=argparse.ArgumentParser();sp=p.add_subparsers(dest='cmd',required=True)
    q=sp.add_parser('run');q.add_argument('--out',required=True)
    q=sp.add_parser('verify');q.add_argument('--run',required=True)
    sp.add_parser('probe')
    q=sp.add_parser('draft');q.add_argument('--run',required=True);q.add_argument('--receipt',required=True);q.add_argument('--out',required=True)
    args=p.parse_args()
    try:
        if args.cmd=='run':return run(args.out)
        if args.cmd=='probe':
            contract,cases=c.frozen();d=c.build_dossier(contract);b=c.benchmark(cases);a=c.audit(contract,d,b);print(json.dumps({'dossier':c.digest(d),'benchmark':c.digest(b),'audit':c.digest(a)}));return 0
        ready,d=verify(args.run)
        if args.cmd=='verify':print(json.dumps({'verified':True,'status':ready['status'],'scope':ready['scope'],'human_approval':ready['human_approval']}));return 0
        if ready['status']!='HUMAN_REVIEW_PREPROD':raise c.GateError('preproduction gate not passed')
        result=c.approval(d,c.load(args.receipt),c.sha(Path(args.run)/'dossier.json'))
        with Path(args.out).open('x',encoding='utf-8') as f:json.dump(result,f,ensure_ascii=False,indent=2)
        print('DRAFT_PLAN_ONLY; no external execution');return 0
    except (c.GateError,OSError,KeyError,TypeError,ValueError,subprocess.SubprocessError) as e:
        print('BLOCKED:',str(e),file=sys.stderr);return 2
if __name__=='__main__':sys.exit(main())
