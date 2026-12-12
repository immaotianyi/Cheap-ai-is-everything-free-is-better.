"""CLI for the qualified outcome-only pre-challenger gate."""
import argparse
import json
from pathlib import Path
from sieve_live.outcome_headroom import outcome_headroom

def main():
    p=argparse.ArgumentParser()
    p.add_argument("baseline",help="JSON array of frozen baseline outcomes; null is incomplete")
    p.add_argument("--cost-wins",action="store_true",help="Only when predeclared by the frozen contract")
    a=p.parse_args()
    r=outcome_headroom(json.loads(Path(a.baseline).read_text()),cost_wins=a.cost_wins)
    print(json.dumps(r,separators=(",",":")))
    if r["state"].startswith("BLOCKED_"):raise SystemExit(2)

if __name__=="__main__":main()
