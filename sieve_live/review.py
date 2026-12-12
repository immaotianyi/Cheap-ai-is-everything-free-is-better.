"""SIEVE bounded live public provenance review. No upstream execution."""
import argparse
import base64
import hashlib
import json
import re
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from desf import core

API = "https://api.github.com"
DEFAULT_POLICY = "baseline"  # Changed only by a verified, scoped promotion.
POLICIES = ("baseline", "candidate")
MAX_BYTES = 1_500_000

def repo_ok(s):
    return isinstance(s,str) and bool(core.REPO_RE.fullmatch(s)) and all(x not in (".","..") for x in s.split("/"))

def path_ok(s):
    return isinstance(s,str) and 0<len(s)<=512 and all(x not in ("",".","..") for x in s.split("/")) and not any(ord(x)<32 or x in "\\?#%" for x in s)

def redirect_target(value):
    if not isinstance(value,str) or not value or len(value)>512 or any(ord(c)<33 for c in value):
        return None
    # Match exact spelling, no normalization of an untrusted redirect URL.
    if re.fullmatch(r"https://api\.github\.com/repositories/[1-9][0-9]*",value):
        return ("id",int(value.rsplit("/",1)[1]))
    m=re.fullmatch(r"https://api\.github\.com/repos/([A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+)",value)
    if m and repo_ok(m.group(1)):
        return ("name",m.group(1).casefold())
    return None

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs):
        return None

class Http:
    def __init__(self):
        self.opener=urllib.request.build_opener(urllib.request.ProxyHandler({}),NoRedirect)
    def __call__(self,url):
        req=urllib.request.Request(url,headers={"Accept":"application/vnd.github+json","User-Agent":"SIEVE-bounded-public-review"})
        try:
            with self.opener.open(req,timeout=10) as r:
                if r.geturl()!=url:
                    return 0,None,None,"unexpected implicit redirect"
                raw=r.read(MAX_BYTES+1)
                if len(raw)>MAX_BYTES:
                    return r.status,None,None,"response too large"
                obj=json.loads(raw)
                return r.status,None,obj,None
        except urllib.error.HTTPError as e:
            return e.code,e.headers.get("Location"),None,None
        except (OSError,ValueError,urllib.error.URLError) as e:
            return 0,None,None,str(e)[:180]

class Reads:
    def __init__(self,limit,transport=None):
        self.budget=core.Budget(limit)
        self.per={}
        self.trace=[]
        self.transport=transport or Http()
    def get(self,tid,url):
        if not url.startswith(API+"/") or self.per.get(tid,0)>=3:
            return 0,None,None
        key=tid+":"+hashlib.sha256(url.encode()).hexdigest()
        if not self.budget.reserve(key):
            return 0,None,None
        self.per[tid]=self.per.get(tid,0)+1
        begin=time.monotonic()
        status,location,obj,error=self.transport(url)
        self.trace.append({"task":tid,"url":url,"status":status,"location":location,"error":error,
                           "seconds":round(time.monotonic()-begin,4)})
        return status,location,obj

def valid_meta(obj):
    return isinstance(obj,dict) and type(obj.get("id")) is int and obj["id"]>0 and repo_ok(obj.get("full_name")) and obj.get("private") is False and obj.get("visibility","public")=="public"

def resolve(task,policy,reads):
    alias=task["alias"]
    status,location,obj=reads.get(task["id"],API+"/repos/"+alias)
    target=None
    if status in (301,302,307,308):
        if policy=="baseline":
            return None,"REDIRECT_UNHANDLED"
        target=redirect_target(location)
        if target is None:
            return None,"REDIRECT_REJECTED"
        status,_,obj=reads.get(task["id"],location)
        if status in (301,302,307,308):
            return None,"REDIRECT_HOP_LIMIT"
    if status!=200 or not valid_meta(obj):
        return None,"METADATA_UNAVAILABLE"
    name=obj["full_name"].casefold()
    if target is None and name!=alias.casefold():
        return None,"IDENTITY_MISMATCH"
    if target and ((target[0]=="id" and obj["id"]!=target[1]) or (target[0]=="name" and name!=target[1])):
        return None,"IDENTITY_MISMATCH"
    return obj,"RESOLVED"

def review(task,policy,reads):
    if policy not in POLICIES:
        raise core.GateError("unknown policy")
    if set(task)!={"id","alias","path","commit"} or not isinstance(task["id"],str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,80}",task["id"]) or not repo_ok(task["alias"]) or not path_ok(task["path"]) or not isinstance(task["commit"],str) or not core.SHA_RE.fullmatch(task["commit"]):
        raise core.GateError("invalid frozen task")
    d={"id":task["id"],"alias":task["alias"],"path":task["path"],"commit":task["commit"],
       "status":"HOLD_UNKNOWN","decision":"HOLD_UNKNOWN","claims":core.normalize_claims({}),"adoption":"BLOCKED"}
    meta,reason=resolve(task,policy,reads)
    if meta is None:
        return {**d,"reason":reason}
    d.update(repo_id=meta["id"],full_name=meta["full_name"])
    url=API+"/repos/"+meta["full_name"]+"/contents/"+urllib.parse.quote(task["path"],safe="/")+"?ref="+task["commit"]
    status,_,obj=reads.get(task["id"],url)
    if status!=200 or not isinstance(obj,dict) or obj.get("type")!="file" or obj.get("path")!=task["path"] or obj.get("encoding")!="base64":
        return {**d,"reason":"PINNED_FILE_UNAVAILABLE"}
    try:
        raw=base64.b64decode("".join(obj["content"].split()),validate=True)
        blob=hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()
        if blob!=obj.get("sha") or len(raw)!=obj.get("size"):
            return {**d,"reason":"BLOB_MISMATCH","integrity_failure":True}
        d.update(status="BOUND",decision="REVIEW_SOURCE_ONLY",blob_sha=blob,file_sha256=hashlib.sha256(raw).hexdigest(),size=len(raw),
                 reason="PINNED_PUBLIC_SOURCE_BYTES_VERIFIED")
    except (ValueError,TypeError,KeyError,AttributeError):
        d["reason"]="INVALID_FILE_BYTES"
    return d

def run(tasks,policy,transport=None):
    if not isinstance(tasks,list) or not 1<=len(tasks)<=20 or len({t["id"] for t in tasks})!=len(tasks):
        raise core.GateError("invalid or duplicate task set")
    core.frozen()
    begin=time.monotonic()
    reads=Reads(3*len(tasks),transport)
    rows=[review(t,policy,reads) for t in tasks]
    payload={"policy":policy,"tasks":rows,"trace":reads.trace,"budget_events":reads.budget.events,"limit":3*len(tasks)}
    chain=core.chain([{"request":x} for x in reads.trace]+[{"dossier":x} for x in rows])
    return {**payload,"chain_head":chain[-1]["sha256"],"chain_events":len(chain),
            "payload_sha256":core.digest(payload),"elapsed_seconds":round(time.monotonic()-begin,4),
            "scope":"read-only pinned file provenance; no semantic/runtime/adoption claim","human_approval":"NOT_GIVEN"}

def verify(report):
    try:
        keys=("policy","tasks","trace","budget_events","limit")
        payload={k:report[k] for k in keys}
        if core.digest(payload)!=report["payload_sha256"] or report["policy"] not in POLICIES or report["human_approval"]!="NOT_GIVEN":
            return False
        chain=core.chain([{"request":x} for x in report["trace"]]+[{"dossier":x} for x in report["tasks"]])
        if not core.validate_chain(chain) or chain[-1]["sha256"]!=report["chain_head"] or len(chain)!=report["chain_events"]:
            return False
        ids={x["id"] for x in report["tasks"]}
        trace=report["trace"]; events=report["budget_events"]
        if len(ids)!=len(report["tasks"]) or report["limit"]!=3*len(ids) or len(trace)>report["limit"] or len(trace)!=len(events):
            return False
        for i,(r,e) in enumerate(zip(trace,events),1):
            key=(r["task"]+":"+hashlib.sha256(r["url"].encode()).hexdigest()).casefold()
            if r["task"] not in ids or not r["url"].startswith(API+"/") or e!={"query":key,"allowed":True,"reason":"RESERVED","spent":i}:
                return False
        if any(sum(r["task"]==i for r in trace)>3 for i in ids):
            return False
        for d in report["tasks"]:
            if d["claims"]!=core.normalize_claims({}) or d["adoption"]!="BLOCKED" or d.get("integrity_failure") or d["status"] not in ("BOUND","HOLD_UNKNOWN"):
                return False
            if d["status"]=="BOUND":
                if d["decision"]!="REVIEW_SOURCE_ONLY" or not core.SHA_RE.fullmatch(d.get("blob_sha","")) or not re.fullmatch(r"[0-9a-f]{64}",d.get("file_sha256","")) or not repo_ok(d.get("full_name")) or type(d.get("repo_id")) is not int:
                    return False
            elif d["decision"]!="HOLD_UNKNOWN" or "blob_sha" in d:
                return False
        return True
    except (ValueError,KeyError,TypeError,IndexError,AttributeError):
        return False

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    sub=ap.add_subparsers(dest="command",required=True)
    r=sub.add_parser("review");r.add_argument("tasks");r.add_argument("--policy",choices=POLICIES,default=DEFAULT_POLICY);r.add_argument("--out")
    v=sub.add_parser("verify");v.add_argument("report")
    args=ap.parse_args()
    if args.command=="verify":
        ok=verify(core.load(args.report));print(json.dumps({"verified":ok}));return 0 if ok else 1
    data=core.load(args.tasks)
    report=run(data["tasks"],args.policy)
    if not verify(report):
        raise core.GateError("review integrity or gate failure")
    if args.out:
        with Path(args.out).open("x",encoding="utf-8") as f:
            json.dump(report,f,ensure_ascii=True,indent=2);f.write("\n")
    print("SIEVE_M4_REPORT "+json.dumps(report,ensure_ascii=True,separators=(",",":")))
    return 0

if __name__=="__main__":
    raise SystemExit(main())
