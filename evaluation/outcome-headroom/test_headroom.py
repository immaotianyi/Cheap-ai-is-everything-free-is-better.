import itertools
import unittest
from sieve_live.outcome_headroom import outcome_headroom

class TestHeadroom(unittest.TestCase):
    def test_all_ties(self):
        self.assertEqual(outcome_headroom(["PASS"]*7),{"state":"BLOCKED_PROMOTION_UNREACHABLE","n":7,"required_wins":5,"max_wins":0})
    def test_boundary(self):
        self.assertEqual(outcome_headroom(["PASS"]*2+["FAIL"]*5)["state"],"REACHABLE_NOT_PROVEN")
        self.assertEqual(outcome_headroom(["PASS"]*3+["UNKNOWN"]*4)["state"],"BLOCKED_PROMOTION_UNREACHABLE")
    def test_missing_not_unknown(self):
        self.assertEqual(outcome_headroom(["FAIL",None])["state"],"BLOCKED_INCOMPLETE_BASELINE")
        self.assertEqual(outcome_headroom(["UNKNOWN"])["max_wins"],1)
    def test_cost_based_out_of_scope(self):
        self.assertEqual(outcome_headroom(["PASS"]*7,cost_wins=True)["state"],"NOT_APPLICABLE_COST_BASED_WIN")
    def test_invalid(self):
        for b in ([],["FAKE"],[True],[[]]):
            with self.assertRaises(ValueError):outcome_headroom(b)
        for a,b in ((0,10),(11,10),(7,0),(True,10),(7,10.0)):
            with self.assertRaises(ValueError):outcome_headroom(["PASS"],a,b)
    def test_exhaustive_small_population(self):
        values=("FAIL","UNKNOWN","PASS");rank={x:i for i,x in enumerate(values)}
        for n in range(1,6):
            vectors=list(itertools.product(values,repeat=n))
            for baseline in vectors:
                actual=max(sum(rank[c]>rank[b] for b,c in zip(baseline,challenger)) for challenger in vectors)
                self.assertEqual(outcome_headroom(baseline)["max_wins"],actual)
    def test_exact_ceiling(self):
        self.assertEqual([outcome_headroom(["FAIL"]*n)["required_wins"] for n in (1,2,3,7,10,11)],[1,2,3,5,7,8])

if __name__=="__main__":unittest.main()
