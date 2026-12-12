import copy
import unittest
from desf import core as c

class FrozenCases(unittest.TestCase):
    def test_all_frozen_cases(self):
        contract,cases=c.frozen()
        for case in cases['cases']:
            with self.subTest(case=case['id']):
                self.assertEqual(c.execute_case(case),case['expected'])
    def test_no_regression_in_proxy(self):
        _,cases=c.frozen(); b=c.benchmark(cases)
        self.assertEqual(b['regressions'],0)
        self.assertEqual(b['candidate_passed'],b['n'])
        self.assertEqual(b['meta_decision'],'ACCEPT_FOR_NEXT_RUN')

class NegativeCases(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.contract,_=c.frozen(); cls.dossier=c.build_dossier(cls.contract)
        cls.records=c.load(c.ROOT/'evidence/claims.json'); cls.candidates=c.read_candidates()
    def test_budget_prevents_duplicate_case_whitespace(self):
        b=c.Budget(2)
        self.assertTrue(b.reserve(' Query   A '))
        self.assertFalse(b.reserve('query a'))
        self.assertTrue(b.reserve('query b'))
        self.assertFalse(b.reserve('query c'))
        self.assertEqual(len(b.seen),2)
    def test_budget_rejects_invalid(self):
        for v in (-1,True,1.5):
            with self.subTest(v=v), self.assertRaises(c.GateError): c.Budget(v)
    def test_unknown_explicit(self):
        self.assertEqual(set(c.normalize_claims({}).values()),{'UNKNOWN'})
    def test_mandatory_na_not_accepted(self):
        with self.assertRaises(c.GateError): c.normalize_claims({'security':'NOT_APPLICABLE'})
    def test_unknown_status_not_pass(self):
        with self.assertRaises(c.GateError): c.normalize_claims({'capability':'PASS'})
    def test_undeclared_claim(self):
        with self.assertRaises(c.GateError): c.normalize_claims({'marketing':'VERIFIED'})
    def test_no_regression_even_if_net_improves(self):
        self.assertEqual(c.promote([True,False,False],[False,True,True],0),'RETAIN')
    def test_promotion_missing_results(self):
        self.assertEqual(c.promote([True,False],[True,None],0),'RETAIN')
    def test_meta_limit(self):
        self.assertEqual(c.promote([False],[True],1),'STOP_META_BUDGET')
    def test_release_requires_exact_checks(self):
        self.assertEqual(c.release({k:True for k in c.CHECKS}),'HUMAN_REVIEW_PREPROD')
        self.assertEqual(c.release({k:True for k in c.CHECKS[:-1]}),'BLOCKED')
        self.assertEqual(c.release({k:1 for k in c.CHECKS}),'BLOCKED')
        self.assertEqual(c.release({**{k:True for k in c.CHECKS},'extra':True}),'BLOCKED')
    def test_percentile_ties(self):
        self.assertEqual(c.percentile([1,1,2],1),.25)
        self.assertEqual(c.percentile([1],1),.5)
        self.assertIsNone(c.percentile([1,None],None))
    def test_priority_interval(self):
        for x in c.priority(self.candidates,self.contract['priority_weights']):
            self.assertEqual(x['metric_coverage_pct'],75)
            self.assertAlmostEqual(x['priority_interval'][1]-x['priority_interval'][0],25)
    def test_quota_under_budget(self):
        ranked=c.priority(self.candidates,self.contract['priority_weights'])
        q=c.review_queue(ranked,10,self.contract['discovery_quotas'])
        self.assertEqual(len(q),10); self.assertEqual(len({x['repo'] for x in q}),10)
        self.assertEqual(dict(c.Counter(x['lane'] for x in q)),{'community':7,'relevance':2,'explore':1})
        self.assertEqual(q,c.review_queue(ranked,10,self.contract['discovery_quotas']))
    def test_evidence_invalid_commit(self):
        e=copy.deepcopy(self.records);e[0]['commit']='main'
        with self.assertRaises(c.GateError): c.evidence_records(self.candidates,e)
    def test_evidence_traversal(self):
        e=copy.deepcopy(self.records);e[0]['path']='../../passwd'
        with self.assertRaises(c.GateError): c.evidence_records(self.candidates,e)
    def test_evidence_duplicate(self):
        with self.assertRaises(c.GateError): c.evidence_records(self.candidates,self.records+[self.records[0]])
    def test_evidence_runtime_escalation(self):
        e=copy.deepcopy(self.records);e[0]['level']='E4'
        with self.assertRaises(c.GateError): c.evidence_records(self.candidates,e)
    def test_real_dossier_coverage(self):
        d=self.dossier
        self.assertEqual(d['candidate_count'],17)
        self.assertEqual(d['pinned_source_count'],8)
        self.assertEqual(d['claim_counts'],{'VERIFIED':8,'UNKNOWN':60})
        self.assertEqual(d['total_required_claims'],68)
        self.assertTrue(d['all_adoption_blocked'])
        for i in d['candidates']:
            self.assertEqual(set(i['claims']),set(c.REQUIRED)); self.assertEqual(i['adoption'],'BLOCKED')
            for key in ('licence','security','integration'): self.assertEqual(i['claims'][key]['status'],'UNKNOWN')
    def test_real_replay_retains_overrun(self):
        _,cases=c.frozen();a=c.audit(self.contract,self.dossier,c.benchmark(cases))
        self.assertEqual(a['inflections'][0]['discrepancy'],1)
        self.assertEqual(a['inflections'][0]['counterfactual_replay_allowed'],12)
        self.assertEqual(a['inflections'][0]['counterfactual_replay_blocked'],1)
        self.assertTrue(a['inflections'][0]['actual_original_overrun_preserved'])
        self.assertEqual(a['stop'],'STOP_BUDGET')
        self.assertEqual(a['meta_stop'],'STOP_META_BUDGET')
    def test_chain_mutation(self):
        chain=c.chain([{'a':1},{'b':2}]);self.assertTrue(c.validate_chain(chain));chain[0]['event']['a']=4
        self.assertFalse(c.validate_chain(chain))
    def receipt(self):
        return {'dossier_sha256':'digest','reviewer':'SYNTHETIC TEST OPERATOR','decision':'ALLOW_DRAFT_ONLY','selected':['asreview/asreview'],'scope':'DRAFT_VALIDATION_PLAN','purpose':'test only'}
    def test_draft_receipt(self):
        p=c.approval(self.dossier,self.receipt(),'digest');self.assertFalse(p['identity_authenticated']);self.assertEqual(len(p['tasks']),1)
    def test_stale_receipt(self):
        with self.assertRaises(c.GateError):c.approval(self.dossier,self.receipt(),'changed')
    def test_no_adopt_permission(self):
        r=self.receipt();r['decision']='ADOPT'
        with self.assertRaises(c.GateError):c.approval(self.dossier,r,'digest')
    def test_no_unknown_candidate_approval(self):
        r=self.receipt();r['selected']=['harbor-framework/harbor']
        with self.assertRaises(c.GateError):c.approval(self.dossier,r,'digest')
    def test_no_implicit_approval(self):
        with self.assertRaises(c.GateError):c.approval(self.dossier,{},'digest')
    def test_no_duplicate_selection(self):
        r=self.receipt();r['selected']=['asreview/asreview']*2
        with self.assertRaises(c.GateError):c.approval(self.dossier,r,'digest')

if __name__=='__main__':unittest.main()
