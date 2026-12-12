"""Independent native R10 adjudicator; external workflow identity reference, not semantic/runtime proof."""
import importlib.util
import re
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
    return x["good"]/(x["calls"]+x.get("unknown",0)+2) if x and x["good"]>0 else 0

def norm(s):
    return re.sub(r"[^a-z0-9]+"," ",(s or "").lower()).strip()

def groups(text,t):
    s=" "+norm(text)+" "
    return [any(" "+norm(k)+" " in s for k in g) for g in t["purpose_groups"]]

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
    context="environment" if t["domain"]=="environment" else None
    third="code" if credit(ledger,context,"code")>credit(ledger,context,"repo") else "repo"
    require(report["domain"]==t["domain"] and report["third_channel"]==third and all(math.isclose(report["credit_used"][c],credit(ledger,context,c)) for c in CHANNELS),"credit allocation")
    expected=[("repo",0),("code",0),(third,1)]
    searches=report["searches"];require([(s["channel"],s["variant"]) for s in searches]==expected,"search plan")
    require([x["kind"] for x in trace[:3]]==["search_"+c for c,v in expected],"actual search calls")
    terms=['"'+x+'"' if " " in x else x for x in t["intent_terms"]]
    rare=sorted(t["required_inputs"],key=lambda k:(-len(k),k))[0]
    for s,e in zip(searches,trace[:3]):
        require(s==e["search"] and s["ordinal"]==e["ordinal"] and s["status"]==e["status"],"search trace binding")
        require(len(s["short"])<=8 and len({x["repo"].casefold() for x in s["short"]})==len(s["short"]),"shortlist")
        if s["channel"]=="repo":
            q=" ".join(terms)+" in:name,description" if s["variant"]==0 else terms[0]+' "'+rare+'" in:name,description,readme'
            require(e["args"]=={"query":q,"per_page":8,"page":1},"repo query")
        else:
            q='filename:action.yml "'+rare+'" '+terms[0] if s["variant"]==0 else "filename:action.yml "+" ".join(terms)+" in:file"
            require(e["args"]=={"query":q,"per_page":8},"code query")
            for hit in s["short"]:
                pin=hit["source_pin"]
                require(type(hit["search_id"]) is int and hit["search_id"]>0 and pin["path"]=="action.yml" and core.SHA_RE.fullmatch(pin["commit"]) and core.SHA_RE.fullmatch(pin["blob_sha"]) and hit["url"]=="https://github.com/"+hit["repo"]+"/blob/"+pin["commit"]+"/action.yml","code source pin")
    pool={}
    for s in searches:
        for x in s["short"]:
            key=x["repo"].casefold()
            if key not in pool:pool[key]={"repo":x["repo"],"first_index":len(pool),"appearances":[],"search_ids":[],"descriptions":[]}
            r=pool[key]
            require(x["description"] is None or isinstance(x["description"],str) and len(x["description"])<=600,"search description")
            if x["description"] and x["description"] not in r["descriptions"]:r["descriptions"].append(x["description"])
            r["appearances"].append({"channel":s["channel"],"variant":s["variant"],"rank":x["rank"],"url":x["url"],"query_ordinal":s["ordinal"],"source_pin":x["source_pin"]})
            if x["search_id"] is not None and x["search_id"] not in r["search_ids"]:r["search_ids"].append(x["search_id"])
    require(list(pool.values())==report["pool"],"discovery pool")
    ordered=list(pool.values())
    ordered.sort(key=lambda r:(-sum(groups(r["repo"]+" "+" ".join(r["descriptions"]),t)),-sum(groups(r["repo"].split("/")[-1],t)),-sum((1+credit(ledger,context,a["channel"]))/a["rank"] for a in r["appearances"]),r["first_index"]))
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
    queue=valid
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
            fields=man["purpose_fields"]
            require(isinstance(fields,list) and len(fields)<=2 and len({f["key"] for f in fields})==len(fields),"purpose fields")
            require(all(f["key"] in ("name","description") and isinstance(f["value"],str) and 0<len(f["value"])<=600 and 0<f["start_line"]<=f["end_line"] for f in fields),"purpose locators")
            require(any(e["kind"]=="pinned_file" and e["args"]=={"repo":m["name"],"path":t["manifest"],"commit":d["commit"]} and e.get("manifest",{}).get("purpose_fields")==fields for e in trace),"purpose trace")
            matches=groups(" ".join(f["value"] for f in fields),t)
            purpose="DECLARED_PURPOSE_MATCH" if all(matches) and fields else "UNKNOWN"
            require(d["purpose"]=={"status":purpose,"matches":matches,"fields":fields},"purpose match")
            all_inputs=all(x["status"]=="PRESENT" for x in d["required"])
            capability="VERIFIED" if all_inputs and purpose=="DECLARED_PURPOSE_MATCH" else "UNKNOWN" if all_inputs else "FAILED"
        else:
            require(all(x["status"]=="UNKNOWN" for x in d["required"]),"unknown input discipline")
        require(d["claims"]==core.normalize_claims({"capability":capability}),"claim ledger")
        require(d["decision"]==("REVIEW_SOURCE_ONLY" if capability=="VERIFIED" else "HOLD_UNKNOWN"),"review gate")
    chosen=[x for x in reviewed if x["decision"]=="REVIEW_SOURCE_ONLY"]
    complete=len(reviewed)==min(2,len(queue))
    selected=chosen[0] if complete and len(chosen)==1 else None
    stop="UNIQUE_DECLARED_MATCH" if selected else "AMBIGUOUS_DECLARED_MATCH" if len(chosen)>1 else "REVIEW_BUDGET_INCOMPLETE" if not complete else "NO_DECLARED_MATCH"
    require(report["stop_reason"]==stop and report["selected_dossier"]==selected and report["selected"]==(selected["repo_id"] if selected else None),"comparative stop")
    require(report["claims"]==(selected["claims"] if selected else core.normalize_claims({})),"task claim denominator")
    return True


def git_blob(path):
    data=path.read_bytes()
    return hashlib.sha1(b"blob "+str(len(data)).encode()+b"\0"+data).hexdigest()

def load_old():
    path=ROOT.parent/"snowball-r09-workflow"/"evaluate.py"
    spec=importlib.util.spec_from_file_location("r09_judge",path)
    module=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module

def main():
    s=core.load(ROOT/"schedule.json")
    root=ROOT.parent.parent
    paths={"tasks":ROOT/"tasks.json","reference":ROOT/"reference.json","credit":ROOT.parent/"snowball-r09-workflow"/"credit-ledger.json","baseline":root/"sieve_live"/"research_workflow_r09.mjs","candidate":root/"sieve_live"/"research_workflow_r10.mjs","provenance":root/"sieve_live"/"connector_review.mjs","old_judge":ROOT.parent/"snowball-r09-workflow"/"evaluate.py","contract":ROOT/"contract.json"}
    require(all(git_blob(p)==s["blobs"][k] for k,p in paths.items()),"frozen input/module blobs")
    tasks={x["id"]:x for x in core.load(paths["tasks"])["tasks"]}
    refs={x["id"]:x for x in core.load(paths["reference"])["refs"]}
    require(list(tasks)==list(refs)==s["evaluation"] and len(tasks)==7 and all(r["status"]=="FROZEN" and r["evidence"]["status"]=="DECLARED" and r["blob_sha"]==r["evidence"]["blob_sha"] and set(tasks[k]["required_inputs"])<=set(r["evidence"]["inputs"]) for k,r in refs.items()),"reference denominator")
    ledger=core.load(paths["credit"]);old=load_old()
    pairs=[];cost={"baseline":0,"candidate":0};all_trace=[]
    outcomes={"FAIL":0,"UNKNOWN":1,"PASS":2}
    for k in s["evaluation"]:
        b=core.load(ROOT/f"evaluation-{k}-baseline.json");n=core.load(ROOT/f"evaluation-{k}-candidate.json")
        for r,p in ((b,"baseline"),(n,"candidate")):
            require(r["policy_commit"]==s["policy_commit"] and r["ledger_blob"]==s["blobs"]["credit"],"execution binding")
            ss={"module_blob":s["blobs"][p],"provenance_blob":s["blobs"]["provenance"]}
            (old.validate if p=="baseline" else validate)(r,tasks[k],p,ledger,ss)
            cost[p]+=r["attempts"]
            all_trace.extend({"task":k,"policy":p,"request":x} for x in r["trace"])
        a,z=grade(b["selected_dossier"],refs[k]),grade(n["selected_dossier"],refs[k])
        pair="WIN" if outcomes[z]>outcomes[a] else "LOSS" if outcomes[z]<outcomes[a] else "TIE"
        pairs.append({"id":k,"domain":tasks[k]["domain"],"expected":refs[k]["full_name"],"baseline":a,"challenger":z,"comparison":pair,"baseline_selected":b["selected_dossier"]["canonical_repo"] if b["selected_dossier"] else None,"challenger_selected":n["selected_dossier"]["canonical_repo"] if n["selected_dossier"] else None,"baseline_reviewed":[{"repo":x["canonical_repo"],"reason":x["reason"]} for x in b["reviewed"]],"challenger_reviewed":[{"repo":x["canonical_repo"],"reason":x["reason"]} for x in n["reviewed"]],"challenger_stop":n["stop_reason"]})
    require(len(pairs)==7 and all(v<=84 for v in cost.values()),"paired denominator/cost")
    chain=core.chain(all_trace+[{"pair":x} for x in pairs])
    require(core.validate_chain(chain),"chain")
    tampered=json.loads(json.dumps(chain));tampered[0]["event"]={"tampered":True}
    require(not core.validate_chain(tampered),"tamper")
    wins=sum(x["comparison"]=="WIN" for x in pairs);losses=sum(x["comparison"]=="LOSS" for x in pairs)
    bp=sum(x["baseline"]=="PASS" for x in pairs);np=sum(x["challenger"]=="PASS" for x in pairs)
    false_new=sum(x["baseline"]!="FAIL" and x["challenger"]=="FAIL" for x in pairs)
    eligible=wins>=5 and wins/7>=.7 and np-bp>=2 and losses==0 and false_new==0 and np==7
    result={"id":"SNOWBALL-R10-INTENT-AND-STOP-01","pairs":pairs,"wins":wins,"losses":losses,"ties":7-wins-losses,"win_rate":wins/7,"baseline_pass":bp,"challenger_pass":np,"new_false_selections":false_new,"cost":cost,"chain_head":chain[-1]["sha256"],"chain_events":len(chain),"native_gate_verified":True,"decision":"SCOPED_PROMOTION_ELIGIBLE_PENDING_RECURRENCE_AND_SOURCE_AUDIT" if eligible else "RETAIN_CHAMPION","global_promotion":"BLOCKED","preproduction":"NOT_DEMONSTRATED","human_approval":"NOT_GIVEN"}
    print("SIEVE_R10_EVALUATION "+json.dumps(result,ensure_ascii=True,separators=(",",":")))

if __name__=="__main__":main()
