"""Independent recurrence verification using the frozen R07 trace validator."""
import json
from pathlib import Path
from desf import core
from evaluate import validate_batch, require

ROOT=Path(__file__).resolve().parent

def main():
    s=core.load(ROOT/"recurrence-schedule.json")
    r=core.load(ROOT/"recurrence-reference.json")
    require(s["original_count"]==len(r["rows"])==6 and s["eligible_count"]==len(s["tasks"])==5,"population")
    refs={x["id"]:x for x in r["rows"]}
    require([x["id"] for x in r["rows"] if x["status"]!="FROZEN"]==s["blocked_ids"]==["REC03"],"blocked population")
    require([x["id"] for x in s["tasks"]]==sum(s["batches"],[]),"schedule")
    results={}; trace=[]; hashes={}
    for i,ids in enumerate(s["batches"],1):
        p=ROOT/f"recurrence-batch-{i}.json"
        b=core.load(p)
        require(b["execution_id"]==s["id"] and b["task_ids"]==ids and b["policy_commit"]==s["policy_commit"] and b["default_invocation"] is True,"run binding")
        report=b["report"]
        validate_batch(report,"candidate",[x for x in s["tasks"] if x["id"] in ids])
        trace.extend(report["trace"]);hashes[str(i)]=core.sha(p)
        for d in report["tasks"]:
            ref=refs[d["id"]]
            if ref["expected"]=="BOUND":
                ok=d["status"]=="BOUND" and d["repo_id"]==ref["expected_repo_id"] and d["full_name"].casefold()==ref["full_name"].casefold() and d["blob_sha"]==ref["blob_sha"] and d["path"]==ref["path"] and d["commit"]==ref["commit"]
            else:
                ok=d["status"]=="HOLD_UNKNOWN" and "blob_sha" not in d
                if d["id"]=="REC04":
                    ok=ok and d["reason"]=="EXPECTED_ID_MISMATCH"
                if d["id"]=="REC06":
                    ok=ok and d["reason"]=="PINNED_FILE_UNAVAILABLE"
            results[d["id"]]={"id":d["id"],"outcome":"PASS" if ok else "FAIL","status":d["status"],"reason":d["reason"],"repo_id":d.get("repo_id"),"blob_sha":d.get("blob_sha")}
    require(len(trace)<=s["request_limit"] and len(results)==5,"coverage/budget")
    results["REC03"]={"id":"REC03","outcome":"BLOCKED","reason":"Original 404; no verified stable repository ID; not invoked."}
    rows=[results[x["id"]] for x in r["rows"]]
    chain=core.chain([{"request":t} for t in trace]+[{"recurrence":x} for x in rows])
    require(core.validate_chain(chain),"chain")
    tampered=json.loads(json.dumps(chain));tampered[0]["event"]={"tampered":True};require(not core.validate_chain(tampered),"tamper")
    passed=sum(x["outcome"]=="PASS" for x in rows)
    report={"id":s["id"],"rows":rows,"pass":passed,"blocked":1,"fail":5-passed,"executed":5,"required":6,"requests":len(trace),"batch_sha256":hashes,"chain_head":chain[-1]["sha256"],"chain_events":len(chain),"native_gate_verified":True,"scoped_status":"PARTIAL_RECURRENCE_BLOCKED","global_m4":"PARTIAL","global_promotion":"BLOCKED","preproduction":"NOT_DEMONSTRATED"}
    print("SIEVE_RECURRENCE "+json.dumps(report,ensure_ascii=True,separators=(",",":")))
if __name__=="__main__":
    main()
