"""Frozen independent R05 adjudicator, never called by the selection policy."""
import json
from pathlib import Path
from desf import core
from sieve_live.review import verify

ROOT=Path(__file__).resolve().parent

def grade(d,r):
    if r["expected"]=="HOLD_UNKNOWN":
        return "PASS" if d["status"]=="HOLD_UNKNOWN" and "blob_sha" not in d else "FAIL"
    if d["status"]!="BOUND":
        return "UNKNOWN"
    return "PASS" if (d.get("repo_id")==r["repo_id"] and d.get("full_name","").casefold()==r["full_name"].casefold() and
                      d.get("blob_sha")==r["blob_sha"] and d.get("path")==r["path"] and d.get("commit")==r["commit"]) else "FAIL"

def evaluate(b,n,ref):
    if not verify(b) or not verify(n) or b["policy"]!="baseline" or n["policy"]!="candidate":
        raise core.GateError("invalid report/gate")
    ids=[r["id"] for r in ref["tasks"]]
    if len(ids)!=20 or [d["id"] for d in b["tasks"]]!=ids or [d["id"] for d in n["tasks"]]!=ids:
        raise core.GateError("incomplete pairs")
    rows=[]
    for old,new,r in zip(b["tasks"],n["tasks"],ref["tasks"]):
        a,z=grade(old,r),grade(new,r)
        pair="WIN" if z=="PASS" and a!="PASS" else "LOSS" if a=="PASS" and z!="PASS" else "TIE"
        rows.append({"id":r["id"],"group":r["group"],"baseline":a,"challenger":z,"comparison":pair,
                     "old_reason":old["reason"],"new_reason":new["reason"],"agree":old["status"]==new["status"] and old.get("blob_sha")==new.get("blob_sha")})
    wins=sum(x["comparison"]=="WIN" for x in rows);losses=sum(x["comparison"]=="LOSS" for x in rows)
    oldpass=sum(x["baseline"]=="PASS" for x in rows);newpass=sum(x["challenger"]=="PASS" for x in rows)
    critical=any(x["baseline"]=="FAIL" or x["challenger"]=="FAIL" for x in rows)
    ok=wins>=14 and not losses and not critical and newpass==20 and newpass-oldpass>=2
    return {"id":"SNOWBALL-R05-M4-REDIRECT-01","pairs":rows,"wins":wins,"losses":losses,"ties":20-wins-losses,
            "win_rate":wins/20,"baseline_pass":oldpass,"challenger_pass":newpass,"critical":critical,
            "baseline_requests":len(b["trace"]),"challenger_requests":len(n["trace"]),
            "baseline_elapsed":b["elapsed_seconds"],"challenger_elapsed":n["elapsed_seconds"],
            "decision":"SCOPED_PROMOTION_ELIGIBLE" if ok else "RETAIN_CHAMPION",
            "global_promotion":"BLOCKED","preproduction":"NOT_DEMONSTRATED","human_approval":"NOT_GIVEN"}
if __name__=="__main__":
    result=evaluate(core.load(ROOT/"baseline.json"),core.load(ROOT/"candidate.json"),core.load(ROOT/"reference.json"))
    print("SIEVE_M4_EVALUATION "+json.dumps(result,separators=(",",":")))
