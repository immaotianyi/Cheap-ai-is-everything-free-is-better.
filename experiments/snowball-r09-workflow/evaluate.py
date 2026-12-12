"""Independent native R09 adjudicator; external workflow identity reference, not semantic/runtime proof."""
import argparse
import hashlib
import json
import math
from pathlib import Path
from desf import core

ROOT=Path(__file__).resolve().parent
CHANNELS=("repo","code")

def require(ok,msg):
    if not ok: raise core.GateError(msg)

def credit(ledger,context,channel):
    x=ledger.get("contexts",{}).get(context,{}).get(channel)
    return (x["good"]+1)/(x["calls"]+2) if x else .5

def grade(d,ref):
    if not d or d.get("manifest",{}).get("status")!="DECLARED" or d.get("provenance",{}).get("status")!="BOUND":
        return "UNKNOWN"
    if d["repo_id"]!=ref["repo_id"] or any(x["status"]=="ABSENT" for x in d["required"]):
        return "FAIL"
    return "PASS" if all(x["status"]=="PRESENT" for x in d["required"]) else "UNKNOWN"

def validate(report,t,policy,ledger,schedule):
    require(report["executed_source_match"] is True and report["module_blob"]==schedule["module_blob"] and report["provenance_blob"]==schedule["provenance_blob"],"executed code binding")
    require(report["id"]==t["id"] and report["split"]==t["split"] and report["context"]==t["context"] and report["policy"]==policy,"task/policy binding")
    require(report["limit"]==12 and report["attempts"]==len(report["trace"])<=12,"budget")
    require(report["adoption"]=="BLOCKED" and report["human_approval"]=="NOT_GIVEN","permission")
    trace=report["trace"]; require([x["ordinal"] for x in trace]==list(range(1,len(trace)+1)),"trace order")
    require(len({core.digest([x["kind"],x["args"]]) for x in trace})==len(trace),"duplicate actual request")
    require(all(x["status"] in ("FETCHED","UNKNOWN") and x["elapsed_ms"]>=0 for x in trace),"attempt status")
    third="code" if policy=="candidate" and credit(ledger,t["context"],"code")>credit(ledger,t["context"],"repo") else "repo"
    require(report["third_channel"]==third and all(math.isclose(report["credit_used"][c],credit(ledger,t["context"],c)) for c in CHANNELS),"credit allocation")
    expected=[("repo",0),("code",0),(third,1)]
    searches=report["searches"];require([(s["channel"],s["variant"]) for s in searches]==expected,"search plan")
    require([x["kind"] for x in trace[:3]]==["search_"+c for c,v in expected],"actual search calls")
    words=t["short_query"].strip().split()
    for s,e in zip(searches,trace[:3]):
        require(s==e["search"] and s["ordinal"]==e["ordinal"] and s["status"]==e["status"],"search trace binding")
        require(len(s["short"])<=2 and len({x["repo"].casefold() for x in s["short"]})==len(s["short"]),"shortlist")
        if s["channel"]=="repo":
            q=" ".join(words[:3])+" action in:name,description" if s["variant"]==0 else t["required_inputs"][0]+" action in:name,description,readme"
            require(e["args"]=={"query":q,"per_page":8,"page":1},"repo query")
        else:
            generic=t["required_inputs"][0] in ("name","path")
            keys=" ".join('"'+k+'"' for k in t["required_inputs"][:3])
            q="filename:action.yml "+keys+(" "+words[0] if generic else "") if s["variant"]==0 else 'filename:action.yml "'+t["required_inputs"][0]+'" '+" ".join(words[:2])+" in:file"
            require(e["args"]=={"query":q,"per_page":8},"code query")
            for hit in s["short"]:
                pin=hit["source_pin"]
                require(type(hit["search_id"]) is int and hit["search_id"]>0 and pin["path"]=="action.yml" and core.SHA_RE.fullmatch(pin["commit"]) and core.SHA_RE.fullmatch(pin["blob_sha"]) and hit["url"]=="https://github.com/"+hit["repo"]+"/blob/"+pin["commit"]+"/action.yml","code source pin")
    pool={}
    for s in searches:
        for x in s["short"]:
            key=x["repo"].casefold()
            if key not in pool:pool[key]={"repo":x["repo"],"first_index":len(pool),"appearances":[],"search_ids":[]}
            r=pool[key];r["appearances"].append({"channel":s["channel"],"variant":s["variant"],"rank":x["rank"],"url":x["url"],"query_ordinal":s["ordinal"],"source_pin":x["source_pin"]})
            if x["search_id"] is not None and x["search_id"] not in r["search_ids"]:r["search_ids"].append(x["search_id"])
    require(list(pool.values())==report["pool"],"discovery pool")
    ordered=list(pool.values())
    if t["split"]=="calibration":
        first=[]
        for c in CHANNELS:
            z=next((r for r in ordered if r not in first and any(a["channel"]==c for a in r["appearances"])),None)
            if z is not None:first.append(z)
        ordered=first+[r for r in ordered if r not in first]
    elif policy=="candidate":
        ordered.sort(key=lambda r:(-sum(credit(ledger,t["context"],a["channel"])/a["rank"] for a in r["appearances"]),r["first_index"]))
    meta=report["metadata"];require(len(meta)<=3 and all({k:v for k,v in x.items() if k!="metadata"}==ordered[i] for i,x in enumerate(meta)),"metadata order")
    valid=[]; seen=set()
    for row in meta:
        m=row["metadata"]
        if m["status"]!="FETCHED":continue
        require(type(m["id"]) is int and m["id"]>0 and core.REPO_RE.fullmatch(m["name"]),"public identity")
        require(not row["search_ids"] or row["search_ids"]==[m["id"]],"stable ID")
        require(any(e["kind"]=="metadata_by_name" and e["args"]=={"repo":row["repo"]} and e.get("metadata") and e["metadata"]["id"]==m["id"] for e in trace),"metadata evidence")
        if m["id"] not in seen:valid.append(row);seen.add(m["id"])
    native_policy,_=core.frozen()
    ranked=core.priority([{"repo":x["metadata"]["name"],"category":t["context"],"relevance":0,**{k:x["metadata"][k] for k in native_policy["priority_weights"]}} for x in valid],native_policy["priority_weights"])
    ranks={x["repo"]:x["priority_interval"] for x in ranked}
    queue=sorted(valid,key=lambda x:(-ranks[x["metadata"]["name"]][0],x["metadata"]["name"])) if policy=="baseline" and t["split"]!="calibration" else valid
    require(report["queue"]==[{"repo":x["repo"],"repo_id":x["metadata"]["id"],"priority_interval":ranks[x["metadata"]["name"]]} for x in queue],"native rank parity")
    reviewed=report["reviewed"];require(len(reviewed)<=2 and [x["repo_id"] for x in reviewed]==[x["metadata"]["id"] for x in queue[:len(reviewed)]],"review order")
    for d,row in zip(reviewed,queue):
        m=row["metadata"]
        require(d["repo_id"]==m["id"] and d["canonical_repo"]==m["name"] and d["adoption"]=="BLOCKED","dossier identity")
        require([x["key"] for x in d["required"]]==t["required_inputs"] and not d.get("integrity_failure"),"required claims/integrity")
        p=d.get("provenance",{});man=d["manifest"]
        capability="UNKNOWN"
        if p.get("status")=="BOUND" and man["status"]=="DECLARED" and man["blob_sha"]==p["blob_sha"]:
            require(m["archived"] is False and core.SHA_RE.fullmatch(d["commit"]),"pinned public source")
            require(p["repo_id"]==m["id"] and p["full_name"]==m["name"] and p["commit"]==d["commit"] and p["path"]==t["manifest"] and p["adoption"]=="BLOCKED","provenance binding")
            pins=[a["source_pin"] for a in row["appearances"] if a["source_pin"]]
            if pins:
                pin=d["source_pin"]
                require(pin==pins[0] and pin["commit"]==d["commit"] and pin["blob_sha"]==man["blob_sha"] and not any(x["commit"]==pin["commit"] and x["blob_sha"]!=pin["blob_sha"] for x in pins),"code pin bound to bytes")
            else:
                require(d["source_pin"] is None and any(e["kind"]=="branch" and e["args"]=={"repo":m["name"],"branch":m["branch"]} and e.get("commit")==d["commit"] for e in trace),"branch commit pin")
            require(any(e["kind"]=="pinned_file" and e["args"]=={"repo":m["name"],"path":t["manifest"],"commit":d["commit"]} and e.get("manifest",{}).get("blob_sha")==man["blob_sha"] and e["manifest"]["inputs"]==man["inputs"] and e["manifest"]["using"]==man["using"] for e in trace),"source trace")
            require(isinstance(man["using"],str) and man["using"] and len(set(man["inputs"]))==len(man["inputs"]),"declared keys")
            for item in d["required"]:
                present=item["key"] in man["inputs"]
                require(item["status"]==("PRESENT" if present else "ABSENT"),"atomic input status")
                if present:require(item["anchor"]==man["input_anchors"][item["key"]] and item["anchor"]["key"]==item["key"] and item["anchor"]["line"]>0,"anchor")
            capability="VERIFIED" if all(x["status"]=="PRESENT" for x in d["required"]) else "FAILED"
        else:
            require(all(x["status"]=="UNKNOWN" for x in d["required"]),"unknown input discipline")
        require(d["claims"]==core.normalize_claims({"capability":capability}),"claim ledger")
        require(d["decision"]==("REVIEW_SOURCE_ONLY" if capability=="VERIFIED" else "HOLD_UNKNOWN"),"review gate")
    chosen=[x for x in reviewed if x["decision"]=="REVIEW_SOURCE_ONLY"]
    if t["split"]!="calibration":require(len(chosen)<=1 and (not chosen or reviewed[-1]==chosen[0]),"stop after eligible review")
    require(report["selected_dossier"]==(chosen[0] if chosen else None) and report["selected"]==(chosen[0]["repo_id"] if chosen else None),"selection binding")
    require(report["claims"]==(chosen[0]["claims"] if chosen else core.normalize_claims({})),"task claim denominator")
    return True

def make_ledger(reports,refs):
    contexts={}
    for t in reports:
        ctx=contexts.setdefault(t["context"],{c:dict.fromkeys(("calls","returned","exposures","duplicates","good","bad","unknown","reviewed"),0) for c in CHANNELS})
        for s in t["searches"]:
            x=ctx[s["channel"]];x["calls"]+=1;x["returned"]+=s["returned"];x["exposures"]+=len(s["short"]);x["duplicates"]+=s["within_duplicates"]
        rm={x["repo"].casefold():x["metadata"]["id"] for x in t["metadata"] if x["metadata"]["status"]=="FETCHED"}
        rd={x["repo_id"]:x for x in t["reviewed"]};merged={}
        for row in t["pool"]:
            rid=rm.get(row["repo"].casefold());key=("id",rid) if rid else ("name",row["repo"].casefold())
            x=merged.setdefault(key,{"id":rid,"channels":set(),"occurrences":[]})
            for a in row["appearances"]:x["channels"].add(a["channel"]);x["occurrences"].append(a["channel"])
        for x in merged.values():
            label=grade(rd.get(x["id"]),refs[t["id"]]);w=1/len(x["channels"])
            for c in x["channels"]:
                p=ctx[c];p["duplicates"]+=max(0,x["occurrences"].count(c)-1)
                p[{"PASS":"good","FAIL":"bad","UNKNOWN":"unknown"}[label]]+=w
                if label!="UNKNOWN":p["reviewed"]+=w
    return contexts

def main():
    ap=argparse.ArgumentParser();ap.add_argument("--calibration-only",action="store_true");args=ap.parse_args()
    s=core.load(ROOT/"schedule.json")
    task_path=ROOT.parent/"snowball-r08-workflow"/"tasks.json";ref_path=ROOT.parent/"snowball-r08-workflow"/"reference.json"
    def git_blob(path):
        data=path.read_bytes();return hashlib.sha1(b"blob "+str(len(data)).encode()+b"\0"+data).hexdigest()
    require(git_blob(task_path)==s["tasks_blob"] and git_blob(ref_path)==s["reference_blob"],"frozen reference/task blobs")
    tasks={x["id"]:x for x in core.load(task_path)["tasks"]};refs={x["id"]:x for x in core.load(ref_path)["refs"]}
    require(len(tasks)==len(refs)==11 and all(r["status"]=="FROZEN" and r["evidence"]["status"]=="DECLARED" and r["blob_sha"]==r["evidence"]["blob_sha"] and set(tasks[k]["required_inputs"])<=set(r["evidence"]["inputs"]) for k,r in refs.items()),"reference denominator")
    calibration=[core.load(ROOT/f"calibration-{k}.json") for k in s["calibration"]]
    for r in calibration:validate(r,tasks[r["id"]],"baseline",{},s)
    require(sum(r["attempts"] for r in calibration)<=s["calibration_limit"],"calibration budget")
    contexts=make_ledger(calibration,refs)
    summary={"calibration_ids":s["calibration"],"contexts":contexts,"attempts":sum(r["attempts"] for r in calibration),"outcomes":[{"id":r["id"],"outcome":grade(r["selected_dossier"],refs[r["id"]])} for r in calibration]}
    if args.calibration_only:
        print("SIEVE_R09_CALIBRATION "+json.dumps(summary,separators=(",",":")));return
    ledger=core.load(ROOT/"credit-ledger.json")
    require(ledger["calibration_ids"]==s["calibration"] and ledger["contexts"]==contexts,"independent calibration ledger parity")
    pairs=[];reports=[];cost={"baseline":0,"candidate":0};all_trace=[]
    for k in s["evaluation"]:
        b=core.load(ROOT/f"evaluation-{k}-baseline.json");n=core.load(ROOT/f"evaluation-{k}-candidate.json")
        for r,p in ((b,"baseline"),(n,"candidate")):
            validate(r,tasks[k],ledger=ledger,policy=p,schedule=s)
            cost[p]+=r["attempts"];reports.append(r);all_trace.extend({"task":k,"policy":p,"request":x} for x in r["trace"])
        a,z=grade(b["selected_dossier"],refs[k]),grade(n["selected_dossier"],refs[k])
        pair="WIN" if z=="PASS" and a!="PASS" else "LOSS" if a=="PASS" and z!="PASS" else "TIE"
        pairs.append({"id":k,"context":tasks[k]["context"],"baseline":a,"challenger":z,"comparison":pair,"baseline_selected":b["selected"],"challenger_selected":n["selected"],"baseline_third":b["third_channel"],"challenger_third":n["third_channel"],"baseline_reviewed":[{"repo":x["canonical_repo"],"reason":x["reason"]} for x in b["reviewed"]],"challenger_reviewed":[{"repo":x["canonical_repo"],"reason":x["reason"]} for x in n["reviewed"]]})
    require(len(pairs)==7 and all(v<=s["eval_per_policy_limit"] for v in cost.values()),"paired denominator/cost")
    chain=core.chain(all_trace+[{"pair":x} for x in pairs]);require(core.validate_chain(chain),"chain")
    modified=json.loads(json.dumps(chain));modified[0]["event"]={"tampered":True};require(not core.validate_chain(modified),"tamper")
    wins=sum(x["comparison"]=="WIN" for x in pairs);losses=sum(x["comparison"]=="LOSS" for x in pairs);bp=sum(x["baseline"]=="PASS" for x in pairs);np=sum(x["challenger"]=="PASS" for x in pairs)
    eligible=wins>=5 and wins/7>=.7 and np-bp>=2 and losses==0 and np==7
    result={"id":"SNOWBALL-R09-COMPLETE-RESEARCH-WORKFLOW-01","calibration":summary,"pairs":pairs,"wins":wins,"losses":losses,"ties":7-wins-losses,"win_rate":wins/7,"baseline_pass":bp,"challenger_pass":np,"cost":cost,"chain_head":chain[-1]["sha256"],"chain_events":len(chain),"native_gate_verified":True,"decision":"SCOPED_PROMOTION_ELIGIBLE" if eligible else "RETAIN_CHAMPION","global_promotion":"BLOCKED","preproduction":"NOT_DEMONSTRATED","human_approval":"NOT_GIVEN"}
    print("SIEVE_R09_EVALUATION "+json.dumps(result,ensure_ascii=True,separators=(",",":")))
if __name__=="__main__":main()
