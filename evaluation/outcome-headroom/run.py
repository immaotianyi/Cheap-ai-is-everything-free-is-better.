import hashlib
import json
from pathlib import Path
from sieve_live.outcome_headroom import outcome_headroom

ROOT=Path(__file__).resolve().parent
REPO=ROOT.parent.parent

def git_blob(p):
    data=p.read_bytes()
    return hashlib.sha1(b"blob "+str(len(data)).encode()+b"\0"+data).hexdigest()

def main():
    c=json.loads((ROOT/"contract.json").read_text())
    records=[]
    for item in c["historical_cases"]:
        p=REPO/item["path"]
        assert git_blob(p)==item["blob"]
        r=json.loads(p.read_text())
        assert r["native_gate_verified"] and len(r["pairs"])==7
        b=[x["baseline"] for x in r["pairs"]]
        o=outcome_headroom(b)
        assert o==item["expected"]
        assert r["wins"]<=o["max_wins"]
        records.append({"id":item["id"],"baseline":b,"headroom":o,"historical_candidate_calls":r["cost"]["candidate"],"historical_verdict":r["decision"]})
    print("SIEVE_HEADROOM "+json.dumps({"id":c["id"],"records":records,"external_requests":0,"status":"QUALIFIED_SCOPED_MATHEMATICAL_PREFLIGHT","counterfactual_only":True,"no_old_result_changed":True},separators=(",",":")))

if __name__=="__main__":main()
