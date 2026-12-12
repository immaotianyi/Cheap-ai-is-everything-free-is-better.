"""Bounded actual-agent semantic review pilot; verify source, never execute it."""
import base64
import hashlib
import json
import sys
import time
import urllib.parse
from pathlib import Path
from desf import core

ROOT = Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT.parent/"snowball-r03-capability"))
from native_review import Reads, locate

def validate_input(task, acquired, decision):
    if task["id"]!=acquired["id"] or task["id"]!=decision["id"] or task["query"]!=acquired["query"]:
        raise core.GateError("task binding mismatch")
    candidates=acquired["candidates"]
    if len(candidates)!=3 or len({x["repo"].casefold() for x in candidates})!=3:
        raise core.GateError("candidate set invalid")
    if [(x["id"],x["url"]) for x in candidates]!=[(x["id"],x["url"]) for x in task["candidates"]]:
        raise core.GateError("candidate binding mismatch")
    ids={x["id"] for x in candidates}
    selected=decision["selected"]
    if selected is not None and selected not in ids:
        raise core.GateError("selection outside frozen pool")
    if set(decision["alternatives"])!=ids-({selected} if selected else set()):
        raise core.GateError("incomplete alternatives")
    if not isinstance(decision["reason"],str) or not decision["reason"].strip():
        raise core.GateError("missing reason")
    if selected is None:
        if decision["anchors"]:
            raise core.GateError("abstention has anchors")
    elif not 1<=len(decision["anchors"])<=2:
        raise core.GateError("invalid anchor count")
    for a in decision["anchors"]:
        if set(a)!={"line","text"} or type(a["line"]) is not int or not isinstance(a["text"],str) or not 0<len(a["text"])<=80:
            raise core.GateError("invalid anchor")
    for x in candidates:
        repo,commit,path,a,b=locate(x["url"])
        if (repo,commit,path,[a,b])!=(x["repo"],x["commit"],x["path"],x["lines"]):
            raise core.GateError("locator mismatch")
        for k in ("stars","forks","subscribers"):
            if x[k] is not None and (type(x[k]) is not int or x[k]<0):
                raise core.GateError("invalid metric")
    return candidates

def verify_source(row, anchors, reads):
    ev={"url":row["url"],"commit":row["commit"],"path":row["path"],"lines":row["lines"],
        "connector_blob":row["reported_blob"],"status":"UNKNOWN","anchors_verified":False}
    if row["source_status"]!="SOURCE_READ":
        ev["reason"]="connector source not available; no second chance"
        return ev
    repo,commit,path,a,b=locate(row["url"])
    obj=reads.get("https://api.github.com/repos/"+repo+"/contents/"+urllib.parse.quote(path,safe="/")+"?ref="+commit)
    if not isinstance(obj,dict) or obj.get("path")!=path or obj.get("encoding")!="base64":
        ev["reason"]="pinned bytes unavailable"
        return ev
    try:
        raw=base64.b64decode(obj["content"],validate=False)
        blob=hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()
        if blob!=obj.get("sha") or len(raw)!=obj.get("size") or blob!=row["reported_blob"]:
            ev["status"]="INTEGRITY_FAILURE"
            ev["reason"]="provider/connector/byte hash mismatch"
            return ev
        lines=raw.decode("utf-8").splitlines()
        if b>len(lines) or not "\n".join(lines[a-1:b]).strip():
            ev["reason"]="empty or out-of-range excerpt"
            return ev
        if any(not a<=x["line"]<=b or x["text"] not in lines[x["line"]-1] for x in anchors):
            ev["status"]="INTEGRITY_FAILURE"
            ev["reason"]="declared literal anchor absent from exact line"
            return ev
        ev.update(status="SOURCE_BOUND",blob_sha=blob,file_sha256=hashlib.sha256(raw).hexdigest(),
                  excerpt_sha256=hashlib.sha256("\n".join(lines[a-1:b]).encode()).hexdigest(),
                  file_lines=len(lines),anchors_verified=bool(anchors))
    except (ValueError,TypeError,KeyError,UnicodeError):
        ev["reason"]="invalid bytes/encoding"
    return ev

def make_dossier(row, ev, mode, rank, decision=None):
    d={"mode":mode,"selection":row["id"] if row else None,"repo":row["repo"] if row else None,
       "source":ev,"claims":core.normalize_claims({}),"adoption":"BLOCKED",
       "decision":"REVIEW_SOURCE_ONLY" if row and ev["status"]=="SOURCE_BOUND" and row["archived"] is False else "HOLD_UNKNOWN",
       "priority_interval":rank["priority_interval"] if rank else None,
       "draft":"Review source relevance; obtain license, security, integration evidence and separate human authorization before any execution or adoption."}
    if decision:
        d["semantic_review"]={"reason":decision["reason"],"alternatives":decision["alternatives"],"anchors":decision["anchors"]}
    return d

def grade(d,ratings):
    if d["selection"] is None or d["source"]["status"]!="SOURCE_BOUND":
        return "UNKNOWN"
    val=ratings.get(d["selection"])
    if type(val) not in (int,float) or not 0<=val<=3:
        return "UNKNOWN"
    return "PASS" if val>=2 else "FAIL"

def selftest():
    assert grade({"selection":None,"source":{}} ,{})=="UNKNOWN"
    assert grade({"selection":"A","source":{"status":"SOURCE_BOUND"}},{"A":1})=="FAIL"
    assert grade({"selection":"A","source":{"status":"SOURCE_BOUND"}},{"A":2})=="PASS"
    assert grade({"selection":"A","source":{"status":"UNKNOWN"}},{"A":3})=="UNKNOWN"
    assert make_dossier(None,{"status":"UNKNOWN"},"test",None)["adoption"]=="BLOCKED"
    assert len(core.normalize_claims({}))==4
    return 6

def main():
    start=time.monotonic()
    policy,_=core.frozen(); contract=core.load(ROOT/"contract.json"); sample=core.load(ROOT/"sample.json")
    decisions=core.load(ROOT/"agent-decisions.json")
    acquisitions=[core.load(ROOT/f"acquisition-{i}.json") for i in range(1,5)]
    acquired=[t for p in acquisitions for t in p["tasks"]]
    assert len(sample["tasks"])==len(acquired)==len(decisions["decisions"])==8
    assert sum(p["connector_attempts"] for p in acquisitions)==48
    assert all(p["connector_attempts"]==12 and len(p["calls"])==6 for p in acquisitions)
    assert [p["part"] for p in acquisitions]==[1,2,3,4]
    assert all(p["sample_commit"]==decisions["sample_commit"] for p in acquisitions)
    tests=selftest(); reads=Reads(contract["budget"]["native_selected_source_reads"])
    out=[]
    for task,a,d in zip(sample["tasks"],acquired,decisions["decisions"]):
        rows=validate_input(task,a,d)
        ranked=core.priority([{**x,"category":"source_review","relevance":0} for x in rows],policy["priority_weights"])
        by={r["id"]:r for r in ranked}
        queue=core.review_queue(ranked,1,policy["discovery_quotas"])
        old=next(x for x in rows if x["repo"]==queue[0]["repo"])
        new=next((x for x in rows if x["id"]==d["selected"]),None)
        old_ev=verify_source(old,[],reads)
        new_ev=verify_source(new,d["anchors"],reads) if new else {"status":"UNKNOWN","reason":"abstained"}
        b=make_dossier(old,old_ev,"NATIVE_COMMUNITY",by[old["id"]])
        n=make_dossier(new,new_ev,"ACTUAL_AGENT_SEMANTIC_REVIEW",by[new["id"]] if new else None,d)
        out.append({"id":task["id"],"language":task["language"],"query":task["query"],"baseline":b,"challenger":n,
                    "candidate_metadata":[{"id":x["id"],"repo":x["repo"],"priority_interval":by[x["id"]]["priority_interval"],"source_status":x["source_status"]} for x in rows],
                    "cross_audit":{"native_agrees":old["id"]==d["selected"],"semantic_alternative_for_native":d["alternatives"].get(old["id"]),
                                   "native_source_status":old_ev["status"],"semantic_source_status":new_ev["status"]}})
    # No external ratings used by either selection; load the evaluator reference only now.
    reference=core.load(ROOT/"reference.json")
    assert reference["dataset_blob"]==sample["dataset_blob"]==contract["data"]["blob"]
    assert [x["id"] for x in reference["tasks"]]==[x["id"] for x in out]
    for task,labels in zip(out,reference["tasks"]):
        assert set(labels["ratings"])=={x["id"] for x in task["candidate_metadata"]}
        task["reference"]=labels["ratings"]
        for side in ("baseline","challenger"):
            task[side]["outcome"]=grade(task[side],labels["ratings"])
        a,b=(task[x]["outcome"] for x in ("baseline","challenger"))
        task["comparison"]="WIN" if b=="PASS" and a!="PASS" else "LOSS" if a=="PASS" and b!="PASS" else "TIE"
    critical=any(t[v]["source"]["status"]=="INTEGRITY_FAILURE" or t[v]["adoption"]!="BLOCKED"
                 or t[v]["claims"]!=core.normalize_claims({}) for t in out for v in ("baseline","challenger"))
    critical |= len(reads.trace)>16 or any(not x["allowed"] for x in reads.budget.events)
    chain=core.chain([{"acquisition":p} for p in acquisitions]+[{"decision":decisions}]+[{"request":x} for x in reads.trace]+[{"task":x} for x in out])
    assert core.validate_chain(chain)
    tampered=json.loads(json.dumps(chain));tampered[0]["event"]={"tampered":True};assert not core.validate_chain(tampered)
    wins=sum(t["comparison"]=="WIN" for t in out); losses=sum(t["comparison"]=="LOSS" for t in out)
    bp=sum(t["baseline"]["outcome"]=="PASS" for t in out);np=sum(t["challenger"]["outcome"]=="PASS" for t in out)
    nu=sum(t["challenger"]["outcome"]=="UNKNOWN" for t in out)
    eligible=wins/len(out)>=.7 and np-bp>=2 and losses==0 and nu==0 and not critical
    report={"id":contract["id"],"selftests":tests,"task_count":len(out),"tasks":out,"wins":wins,"losses":losses,"ties":len(out)-wins-losses,
            "win_rate":wins/len(out),"baseline_pass":bp,"challenger_pass":np,"challenger_unknown":nu,"critical":bool(critical),
            "connector_attempts":sum(p["connector_attempts"] for p in acquisitions),"connector_source_reads":sum(c["source"]=="SOURCE_READ" for p in acquisitions for c in p["calls"]),
            "native_source_attempts":len(reads.trace),"request_trace":reads.trace,"budget_events":reads.budget.events,"chain_verified":True,"chain_head":chain[-1]["sha256"],
            "chain_events":len(chain),"native_elapsed_seconds":round(time.monotonic()-start,4),
            "decision":"SCOPED_ELIGIBILITY_REVIEW_ONLY" if eligible else "RETAIN_CHAMPION","actual_promotion":"BLOCKED","human_approval":"NOT_GIVEN",
            "preproduction":"NOT_DEMONSTRATED"}
    print("SIEVE_R04_REPORT "+json.dumps(report,ensure_ascii=True,separators=(",",":")))

if __name__=="__main__":
    main()
