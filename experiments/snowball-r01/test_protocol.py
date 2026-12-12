import json,unittest
from pathlib import Path
from protocol import channel_stats, credit, compare, evaluate_task, GateError, wilson
ROOT=Path(__file__).resolve().parent
C=json.loads((ROOT/'contract.json').read_text())
F=json.loads((ROOT/'fixtures.json').read_text())

def history(status,n=50,context='code',ch='test:search'):
    return [{'channel':ch,'context':context,'batch':str(b),'items':[{'id':f'{b}:{i}','status':status} for i in range(5)]} for b in range(n//5)]

def pair(wins,losses=0,critical=False):
    a=[];b=[]
    for i in range(60):
        x={'id':str(i),'group':'g','context':'x','utility':.4,'critical_failures':[]}
        y={**x,'utility':.6 if i<wins else .3 if i<wins+losses else .4,'critical_failures':['veto'] if critical and i==0 else []}
        a.append(x);b.append(y)
    return a,b

class PolicyTests(unittest.TestCase):
    def test_70_percent(self):
        a,b=pair(42);self.assertEqual(compare(a,b,C)['decision'],'ELIGIBLE_SIMULATION_ONLY')
        a,b=pair(41);self.assertEqual(compare(a,b,C)['decision'],'RETAIN_CHAMPION')
    def test_ties_in_denominator(self):
        a,b=pair(1);r=compare(a,b,C);self.assertEqual(r['ties'],59);self.assertAlmostEqual(r['win_rate'],1/60)
    def test_old_wins(self):
        a,b=pair(20,40);self.assertEqual(compare(a,b,C)['decision'],'RETAIN_CHAMPION')
    def test_critical_veto(self):
        a,b=pair(60,critical=True);self.assertEqual(compare(a,b,C)['decision'],'RETAIN_CHAMPION')
    def test_large_loss_veto(self):
        a,b=pair(59);a[-1]['utility']=1;b[-1]['utility']=0;self.assertEqual(compare(a,b,C)['decision'],'RETAIN_CHAMPION')
    def test_minimum_mean_gain(self):
        a,b=pair(60)
        for x in b:x['utility']=.401
        self.assertEqual(compare(a,b,C)['decision'],'RETAIN_CHAMPION')
    def test_missing_pairs(self):
        a,b=pair(60);self.assertEqual(compare(a[:-1],b[:-1],C)['decision'],'RETAIN_MISSING_PAIR')
    def test_invalid_pairs(self):
        a,b=pair(60);b[0]['utility']=float('nan');self.assertEqual(compare(a,b,C)['decision'],'RETAIN_INVALID_PAIR')
    def test_context_mismatch(self):
        a,b=pair(60);b[0]['context']='other';self.assertEqual(compare(a,b,C)['decision'],'RETAIN_INVALID_PAIR')
    def test_all_bad_quarantine(self):
        r=channel_stats(history('BAD'))['test:search'];self.assertEqual(credit(r,C)['status'],'QUALITY_QUARANTINE_REVIEW')
    def test_good_preferred(self):
        r=channel_stats(history('GOOD'))['test:search'];self.assertEqual(credit(r,C)['status'],'PREFERRED')
    def test_unknown_not_bad(self):
        r=channel_stats(history('UNKNOWN'))['test:search'];self.assertEqual(r['bad'],0);self.assertEqual(credit(r,C)['status'],'ACTIVE_UNCERTAIN');self.assertIsNone(r['reviewed_precision'])
    def test_small_sample_no_ban(self):
        r=channel_stats(history('BAD',5))['test:search'];self.assertEqual(credit(r,C)['status'],'ACTIVE_UNCERTAIN')
    def test_duplicate_no_reward(self):
        h=history('GOOD',5);h[0]['items']=[h[0]['items'][0]]*5;r=channel_stats(h)['test:search'];self.assertEqual((r['good'],r['duplicates'],r['returned']),(1,4,5))
    def test_conflicting_duplicate_rejected(self):
        h=history('GOOD',5);h[0]['items'].append({'id':'0:0','status':'BAD'});self.assertRaises(GateError,channel_stats,h)
    def test_duplicate_batch_rejected(self):
        h=history('GOOD',5);self.assertRaises(GateError,channel_stats,h+h)
    def test_scoped_channel(self):
        h=history('BAD',50,'code')+[{**r,'batch':'paper'+r['batch'],'items':[{'id':'paper'+x['id'],'status':x['status']} for x in r['items']]} for r in history('GOOD',50,'paper')];self.assertEqual(credit(channel_stats(h,'code')['test:search'],C)['status'],'QUALITY_QUARANTINE_REVIEW');self.assertEqual(credit(channel_stats(h,'paper')['test:search'],C)['status'],'PREFERRED')
    def test_wilson_empty(self):self.assertEqual(wilson(0,0),(0.,1.))
    def test_end_to_end_inherited_gate(self):
        for p in ('C0_UNIFORM','C1_POOLED','C2_CONTEXTUAL'):
            r=evaluate_task(F['tasks'][0],p,F['channels'],C);self.assertLessEqual(r['calls'],C['query_budget']);self.assertEqual(r['adoption'],'BLOCKED');self.assertTrue(all(x=='UNKNOWN' for x in r['claims'].values()));self.assertFalse(r['critical_failures'])
    def test_exploration_slot(self):
        r=evaluate_task(F['tasks'][0],'C2_CONTEXTUAL',F['channels'],C);self.assertNotEqual(r['trace'][0]['channel'],r['trace'][1]['channel'])

if __name__=='__main__':unittest.main()
