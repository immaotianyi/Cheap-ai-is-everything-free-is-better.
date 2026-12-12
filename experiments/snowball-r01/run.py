"""Bounded offline replay of two human-authored challengers; no autonomous learning."""
import argparse
import hashlib
import json
from pathlib import Path
from protocol import evaluate_task, compare

ROOT = Path(__file__).resolve().parent


def load(name):
    return json.loads((ROOT / name).read_text())


def write(path, data):
    with path.open('x', encoding='utf-8') as f:
        f.write(json.dumps(data, indent=2, sort_keys=True) + '\n')


def verify_frozen():
    for line in (ROOT / 'frozen.sha256').read_text().splitlines():
        expected, name = line.split()
        if hashlib.sha256((ROOT / name).read_bytes()).hexdigest() != expected:
            raise ValueError('frozen file mismatch: ' + name)


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--out', required=True, type=Path)
    args = p.parse_args()
    verify_frozen()
    c = load('contract.json')
    f = load('fixtures.json')
    policies = ['C1_POOLED', 'C2_CONTEXTUAL']
    if c['max_rounds'] != len(policies) or c['max_meta_updates'] != 1:
        raise ValueError('unexpected round contract')
    out = args.out.resolve()
    if out.exists():
        raise ValueError('use a fresh output directory')
    out.mkdir(parents=True)
    baseline = 'C0_UNIFORM'
    old = [evaluate_task(t, baseline, f['channels'], c) for t in f['tasks']]
    decisions = []
    for candidate in policies:
        new = [evaluate_task(t, candidate, f['channels'], c) for t in f['tasks']]
        r = compare(old, new, c)
        result = {'contract':c['id'], 'baseline':baseline+' (simulation proxy)',
                  'candidate':candidate, 'comparison':r, 'old':old, 'new':new,
                  'fixture_scope':f['scope']}
        path = out / (candidate.lower()+'-result.json')
        write(path, result)
        compact = {k:v for k,v in r.items() if k!='rows'}
        compact.update(candidate=candidate, compared_with=baseline,
                       old_qualified=sum(x['qualified'] for x in old),
                       new_qualified=sum(x['qualified'] for x in new),
                       old_calls=sum(x['calls'] for x in old),
                       new_calls=sum(x['calls'] for x in new),
                       trace_sha256=hashlib.sha256(path.read_bytes()).hexdigest())
        compact['paired_tasks'] = [dict(row, old_allocation=a['allocation'],
                                        new_allocation=b['allocation'],
                                        old_qualified=a['qualified'], new_qualified=b['qualified'])
                                   for row,a,b in zip(r['rows'],old,new)]
        decisions.append(compact)
        if r['decision']=='ELIGIBLE_SIMULATION_ONLY':
            # Not a release promotion: no independent task or operational evidence.
            break
    report={'contract':c['id'], 'decisions':decisions,
            'stop':'STOP_ROUND_BUDGET' if len(decisions)==c['max_rounds'] else 'STOP_SIMULATION_ELIGIBILITY',
            'actual_champion':'0.3.1-preprod', 'actual_promotion':'BLOCKED',
            'simulation_only':True, 'real_preproduction':'NOT_DEMONSTRATED',
            'real_falsification':'NOT_TESTED',
            'note':'Both candidates were designed by the author; C2 uses observed C1 failures on the same development fixtures. No autonomous candidate generation or independent live research.'}
    write(out/'cycle-report.json',report)
    print(json.dumps({'stop':report['stop'],'actual_promotion':report['actual_promotion'],
                      'rounds':[{k:d[k] for k in ('candidate','decision','wins','ties','losses','win_rate','old_qualified','new_qualified','old_calls','new_calls')} for d in decisions]},indent=2))

if __name__=='__main__':
    main()
