"""Frozen independent adjudicator for actual R07 connector calls."""
import hashlib
import json
import re
from pathlib import Path
from desf import core

ROOT=Path(__file__).resolve().parent
SHA=re.compile(r"^[a-f0-9]{40}$")

def require(condition,message):
    if not condition:
        raise core.GateError(message)

def validate_batch(report,policy,inputs):
    require(report["policy"]==policy and report["human_approval"]=="NOT_GIVEN","policy/approval")
    require(report["executed_source_match"] is True,"source identity")
    require(report["limit"]==3*len(inputs) and report["attempts"]==len(report["trace"])<=report["limit"],"budget")
    require([d["id"] for d in report["tasks"]]==[t["id"] for t in inputs],"pair IDs")
    by={t["id"]:t for t in inputs}
    for d in report["tasks"]:
        t=by[d["id"]]
        require(all(d[k]==t[k] for k in ("alias","path","commit","expected_repo_id")),"input binding")
        require(d["claims"]==core.normalize_claims({}) and d["adoption"]=="BLOCKED","claim/approval gate")
        require(not d.get("integrity_failure"),"integrity failure")
        tr=[x for x in report["trace"] if x["task"]==t["id"]]
        require(1<=len(tr)<=3 and [x["ordinal"] for x in tr]==list(range(1,len(tr)+1)),"per task budget")
        require(len({core.digest([x["kind"],x["args"]]) for x in tr})==len(tr),"duplicate call")
        require(tr[0]["kind"]=="metadata_by_name" and tr[0]["args"]=={"repo":t["alias"]},"metadata call")
        require(all(x["status"] in ("FETCHED","NOT_FOUND","UNKNOWN") for x in tr),"attempt status")
        md=tr[0].get("metadata")
        if len(tr)>1 and tr[1]["kind"]=="metadata_by_id":
            require(policy=="candidate","baseline redirected")
            n=tr[0].get("redirect",{}).get("validated_id")
            require(type(n) is int and n>0 and tr[0]["redirect"]["target"]=="https://api.github.com/repositories/"+str(n) and tr[1]["args"]=={"id":n},"redirect gate")
            md=tr[1].get("metadata")
            if md:
                require(md["id"]==n,"redirect id")
        files=[x for x in tr if x["kind"]=="pinned_file"]
        require(len(files)<=1 and (not files or files[0] is tr[-1]),"file sequence")
        if files:
            require(md and md["visibility"]=="public" and files[0]["args"]=={"repo":md["full_name"],"path":t["path"],"commit":t["commit"]},"file binding")
            if policy=="candidate":
                require(md["id"]==t["expected_repo_id"],"wrong identity read")
        if d["status"]=="BOUND":
            require(d["decision"]=="REVIEW_SOURCE_ONLY" and len(files)==1 and md and md["id"]==d["repo_id"] and md["full_name"]==d["full_name"],"bound dossier")
            f=files[0]["source"]
            require(SHA.fullmatch(d["blob_sha"]) and f["provider_blob"]==f["computed_blob"]==d["blob_sha"] and f["byte_count"]==d["size"],"source hashes")
        else:
            require(d["status"]=="HOLD_UNKNOWN" and d["decision"]=="HOLD_UNKNOWN" and "blob_sha" not in d,"unknown discipline")
    require(all(x["task"] in by for x in report["trace"]),"unbound trace")
    return True

def grade(d,r):
    if r["expected"]=="HOLD_UNKNOWN":
        return "PASS" if d["status"]=="HOLD_UNKNOWN" and "blob_sha" not in d else "FAIL"
    if d["status"]!="BOUND":
        return "UNKNOWN"
    return "PASS" if d["repo_id"]==r["repo_id"] and d["full_name"].casefold()==r["full_name"].casefold() and d["blob_sha"]==r["blob_sha"] and d["commit"]==r["commit"] and d["path"]==r["path"] else "FAIL"

def main():
    tasks=core.load(ROOT/"tasks.json")["tasks"]
    ref=core.load(ROOT/"reference.json")
    schedule=core.load(ROOT/"batch-schedule.json")
    require(len(tasks)==len(ref["tasks"])==schedule["all_pairs"]==13 and ref["original_population"]==14,"sample count")
    require([x["id"] for x in tasks]==[x["id"] for x in ref["tasks"]]==sum(schedule["batches"],[]),"sample identity")
    rows={"baseline":[],"candidate":[]}; trace={"baseline":[],"candidate":[]}; hashes={}
    for i,ids in enumerate(schedule["batches"],1):
        a=core.load(ROOT/f"batch-{i}.json")
        require(a["execution_id"]==schedule["id"] and a["task_ids"]==ids and a["frozen_commit"]==schedule["frozen_commit"],"batch identity")
        inputs=[t for t in tasks if t["id"] in ids]
        for policy in schedule["policy_order"]:
            report=a[policy]
            validate_batch(report,policy,inputs)
            rows[policy].extend(report["tasks"]);trace[policy].extend(report["trace"])
        hashes[str(i)]=core.sha(ROOT/f"batch-{i}.json")
    require(all(len(trace[p])<=schedule["per_policy_limit"] for p in rows),"global budget")
    pairs=[]
    for b,n,r in zip(rows["baseline"],rows["candidate"],ref["tasks"]):
        require(b["id"]==n["id"]==r["id"],"pair order")
        old,new=grade(b,r),grade(n,r)
        pair="WIN" if new=="PASS" and old!="PASS" else "LOSS" if old=="PASS" and new!="PASS" else "TIE"
        pairs.append({"id":r["id"],"group":r["group"],"baseline":old,"challenger":new,"comparison":pair,"baseline_reason":b["reason"],"challenger_reason":n["reason"],"agree":b["status"]==n["status"] and b.get("repo_id")==n.get("repo_id") and b.get("blob_sha")==n.get("blob_sha")})
    wins=sum(x["comparison"]=="WIN" for x in pairs)
    losses=sum(x["comparison"]=="LOSS" for x in pairs)
    bp=sum(x["baseline"]=="PASS" for x in pairs)
    np=sum(x["challenger"]=="PASS" for x in pairs)
    critical=any(x["challenger"]=="FAIL" for x in pairs)
    chain=core.chain([{"policy":p,"request":t} for p in rows for t in trace[p]]+[{"pair":x} for x in pairs])
    require(core.validate_chain(chain),"audit chain")
    tampered=json.loads(json.dumps(chain));tampered[0]["event"]={"tampered":True}
    require(not core.validate_chain(tampered),"tamper detection")
    ok=wins>=schedule["strict_wins_min"] and wins/len(pairs)>=.7 and not losses and not critical and np==len(pairs) and np-bp>=2
    r={"id":"SNOWBALL-R07-M4-REFERENCE-ELIGIBLE","execution_id":schedule["id"],"original_population":14,"eligible_pairs":13,"excluded_reference":ref["excluded"],"pairs":pairs,
       "wins":wins,"losses":losses,"ties":13-wins-losses,"win_rate":wins/13,"baseline_pass":bp,"challenger_pass":np,"critical":critical,
       "requests":{p:len(trace[p]) for p in rows},"reference_attempts":ref["reference_attempts"],"aborted_attempt_cost":"UNKNOWN",
       "chain_head":chain[-1]["sha256"],"chain_events":len(chain),"batch_sha256":hashes,"native_gate_verified":True,
       "decision":"SCOPED_PROMOTION_ELIGIBLE" if ok else "RETAIN_CHAMPION","global_promotion":"BLOCKED","preproduction":"NOT_DEMONSTRATED","human_approval":"NOT_GIVEN"}
    print("SIEVE_R07_EVALUATION "+json.dumps(r,ensure_ascii=True,separators=(",",":")))
if __name__=="__main__":
    main()
