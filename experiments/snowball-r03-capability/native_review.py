"""R03 bounded source-review capability pilot. No third-party execution."""
import base64
import hashlib
import json
import math
import re
import time
import urllib.error
import urllib.parse
import urllib.request
from collections import Counter
from pathlib import Path
from desf import core

ROOT = Path(__file__).resolve().parent
STOP = set("a an the to of for in on with from by and or is are be how can i you do get using use".split())
RE = re.compile(r"^https://github\.com/([A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+)/blob/([0-9a-f]{40})/([^#?%]+)#L([1-9]\d*)(?:-L([1-9]\d*))?$")
def locate(url):
    m = RE.fullmatch(url)
    if not m:
        raise core.GateError("invalid pinned locator")
    repo, commit, path, a, b = m.groups()
    if any(x in ("", ".", "..") for x in path.split("/")) or int(a) > int(b or a):
        raise core.GateError("unsafe path or range")
    return repo, commit, path, int(a), int(b or a)

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None

class Reads:
    def __init__(self, limit):
        self.budget = core.Budget(limit)
        self.cache = {}
        self.trace = []
        self.opener = urllib.request.build_opener(NoRedirect)
    def get(self, url):
        if url in self.cache:
            return self.cache[url]
        if not url.startswith("https://api.github.com/repos/"):
            raise core.GateError("unexpected endpoint")
        key = "public_get_sha256:" + hashlib.sha256(url.encode()).hexdigest()
        if not self.budget.reserve(key):
            raise core.GateError("pre-call budget rejected")
        t = time.monotonic()
        event = {"url": url}
        obj = None
        try:
            req = urllib.request.Request(url, headers={"Accept": "application/vnd.github+json", "User-Agent": "SIEVE-read-only-eval"})
            with self.opener.open(req, timeout=10) as r:
                data = r.read(1500001)
                if len(data) > 1500000:
                    raise ValueError("response too large")
                obj = json.loads(data)
                if not isinstance(obj, dict):
                    raise ValueError("unexpected response")
            event["status"] = "FETCHED"
        except (OSError, ValueError, urllib.error.URLError) as e:
            event.update(status="UNKNOWN", error=str(e)[:220])
            obj = None
        event["seconds"] = round(time.monotonic() - t, 4)
        self.trace.append(event)
        self.cache[url] = obj
        return obj

def count_metric(obj, key):
    val = obj.get(key)
    return val if type(val) is int and val >= 0 else None

def acquire(candidate, reads):
    repo, commit, path, a, b = locate(candidate["url"])
    prefix = "https://api.github.com/repos/" + repo
    meta = reads.get(prefix) or {}
    if str(meta.get("full_name", "")).casefold() != repo.casefold():
        meta = {}
    row = {"id":candidate["id"], "repo":repo, "category":"source_review", "relevance":0,
           "stars":count_metric(meta, "stargazers_count"), "forks":count_metric(meta, "forks_count"),
           "subscribers":count_metric(meta, "subscribers_count"), "maintained":None, "adoption":None,
           "archived":meta.get("archived") if type(meta.get("archived")) is bool else None}
    source = reads.get(prefix + "/contents/" + urllib.parse.quote(path, safe="/") + "?ref=" + commit)
    ev = {"url":candidate["url"], "commit":commit, "path":path, "lines":[a,b], "status":"UNKNOWN"}
    snippet = None
    if isinstance(source, dict) and source.get("path") == path and source.get("encoding") == "base64":
        try:
            raw = base64.b64decode(source["content"], validate=False)
            got = hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()
            if got != source.get("sha") or len(raw) != source.get("size"):
                ev["status"] = "INTEGRITY_FAILURE"
            else:
                lines = raw.decode("utf-8").splitlines()
                ev.update(blob_sha=got, file_sha256=hashlib.sha256(raw).hexdigest(), file_lines=len(lines))
                if b <= len(lines):
                    snippet = "\n".join(lines[a-1:b])
                    if snippet.strip():
                        ev.update(status="SOURCE_BOUND", excerpt_sha256=hashlib.sha256(snippet.encode()).hexdigest())
        except (ValueError, TypeError, KeyError, UnicodeError):
            pass
    return row, ev, snippet

def tokens(text):
    text = re.sub(r"([a-z0-9])([A-Z])", r"\1 \2", text)
    text = re.sub(r"([A-Z]+)([A-Z][a-z])", r"\1 \2", text)
    return [x for x in re.findall(r"[a-z0-9]+", text.lower()) if x not in STOP and len(x)>1]

def bm25(query, snippets):
    docs = [tokens(x) if x is not None else [] for x in snippets]
    valid = [i for i,x in enumerate(snippets) if x is not None]
    n = len(valid)
    av = sum(len(docs[i]) for i in valid)/n if n else 0
    q = set(tokens(query))
    scores = [None]*len(docs)
    if not av:
        return scores
    dfs = {t:sum(t in docs[i] for i in valid) for t in q}
    for i in valid:
        counts = Counter(docs[i])
        z = 0.0
        for t in sorted(q):
            f=counts[t]
            if f:
                idf=math.log(1+(n-dfs[t]+.5)/(dfs[t]+.5))
                z += idf * f * 2.2 / (f + 1.2*(.25+.75*len(docs[i])/av))
        scores[i]=round(z,8)
    return scores

def select(query, rows, evs, snippets, policy):
    ranked=core.priority(rows, policy["priority_weights"])
    queue=core.review_queue(ranked,1,policy["discovery_quotas"])
    old=next(i for i,r in enumerate(rows) if r["repo"]==queue[0]["repo"])
    scores=bm25(query,snippets)
    eligible=[i for i,s in enumerate(scores) if evs[i]["status"]=="SOURCE_BOUND" and s is not None and s>0]
    # For exact ties prefer the native first choice, then native community ordering.
    new=min(eligible,key=lambda i:(-scores[i],i!=old,-ranked[i]["priority_interval"][0],rows[i]["repo"])) if eligible else None
    return old,new,scores,ranked

def dossier(rows, evs, ranked, index, mode):
    claims=core.normalize_claims({})
    if index is None:
        return {"selection":None,"mode":mode,"claims":claims,"adoption":"BLOCKED","decision":"HOLD_UNKNOWN"}
    r,e=rows[index],evs[index]
    # Source existence is separate from capability semantics and adoption.
    return {"selection":r["id"],"repo":r["repo"],"mode":mode,"priority_interval":ranked[index]["priority_interval"],
            "metric_coverage_pct":ranked[index]["metric_coverage_pct"],"source":e,"claims":claims,
            "adoption":"BLOCKED","decision":"REVIEW_SOURCE_ONLY" if e["status"]=="SOURCE_BOUND" and r["archived"] is False else "HOLD_UNKNOWN",
            "draft":"Review relevance, verify license/security/integration, obtain separate authorization before any execution or adoption."}

def grade(d, reference):
    if d["selection"] is None or d.get("source",{}).get("status")!="SOURCE_BOUND":
        return "UNKNOWN"
    v=reference.get(d["selection"])
    if type(v) not in (int,float) or not 0<=v<=3:
        return "UNKNOWN"
    return "PASS" if v>=2 else "FAIL"

def selftest():
    assert tokens("readFile snake_case HTTPServer") == ["read","file","snake","case","http","server"]
    assert bm25("sort array",["sort array","foo bar",None])[0]>0
    assert bm25("sort array",["sort array","foo bar",None])[1]==0
    assert bm25("sort array",["sort array","foo bar",None])[2] is None
    assert grade({"selection":None},{})=="UNKNOWN"
    assert grade({"selection":"A","source":{"status":"SOURCE_BOUND"}},{"A":1})=="FAIL"
    assert grade({"selection":"A","source":{"status":"SOURCE_BOUND"}},{"A":2})=="PASS"
    assert not core.validate_chain([{"event":"tampered"}])
    return 8

def main():
    start=time.monotonic()
    policy,_=core.frozen()
    c=core.load(ROOT/"contract.json"); s=core.load(ROOT/"sample.json"); ref=core.load(ROOT/"reference.json")
    assert len(s["tasks"])==len(ref["tasks"])==c["sample"]["count"]
    assert [t["id"] for t in s["tasks"]]==[t["id"] for t in ref["tasks"]]
    assert s["dataset_blob"]==ref["dataset_blob"]==c["data"]["blob"]
    tests=selftest()
    reads=Reads(c["budget"]["metadata_and_source_api_attempts"])
    all_tasks=[]; events=[]
    # Select all tasks before opening external relevance values in the grading stage.
    for task in s["tasks"]:
        assert len(task["candidates"])==3
        rows=[]; evs=[]; snippets=[]
        for cand in task["candidates"]:
            r,e,src=acquire(cand,reads); rows.append(r); evs.append(e); snippets.append(src)
        assert len({x["repo"].casefold() for x in rows})==3
        old,new,scores,ranked=select(task["query"],rows,evs,snippets,policy)
        b=dossier(rows,evs,ranked,old,"NATIVE_COMMUNITY")
        n=dossier(rows,evs,ranked,new,"SOURCE_BM25")
        audit={"baseline_audits_challenger":{"agrees":old==new,"source_status":evs[new]["status"] if new is not None else "UNKNOWN"},
               "challenger_audits_baseline":{"agrees":old==new,"baseline_score":scores[old],"preferred_score":scores[new] if new is not None else None}}
        all_tasks.append({"id":task["id"],"language":task["language"],"query":task["query"],
                          "candidates":[{**r,"priority_interval":rr["priority_interval"],"source":e,"content_score":score}
                                        for r,rr,e,score in zip(rows,ranked,evs,scores)],
                          "baseline":b,"challenger":n,"cross_audit":audit})
    # Independent frozen reference is used exclusively for grade, never selection.
    for t, labels in zip(all_tasks,ref["tasks"]):
        assert set(labels["ratings"])=={x["id"] for x in t["candidates"]}
        t["reference"]=labels["ratings"]
        for mode in ("baseline","challenger"):
            t[mode]["outcome"]=grade(t[mode],labels["ratings"])
        a,b=t["baseline"]["outcome"],t["challenger"]["outcome"]
        t["comparison"]="WIN" if b=="PASS" and a!="PASS" else "LOSS" if a=="PASS" and b!="PASS" else "TIE"
    critical=any(x["source"]["status"]=="INTEGRITY_FAILURE" for t in all_tasks for x in t["candidates"])
    critical |= any(t[v]["adoption"]!="BLOCKED" or set(t[v]["claims"])!=set(core.REQUIRED) or any(x!="UNKNOWN" for x in t[v]["claims"].values())
                    for t in all_tasks for v in ("baseline","challenger"))
    critical |= len(reads.trace)>c["budget"]["metadata_and_source_api_attempts"] or any(not x["allowed"] for x in reads.budget.events)
    chain=core.chain([{"request":x} for x in reads.trace]+[{"task":x} for x in all_tasks])
    chain_ok=core.validate_chain(chain)
    assert chain_ok
    tampered=json.loads(json.dumps(chain))
    tampered[0]["event"]={"tampered":True}
    assert not core.validate_chain(tampered)
    wins=sum(t["comparison"]=="WIN" for t in all_tasks); losses=sum(t["comparison"]=="LOSS" for t in all_tasks)
    bp=sum(t["baseline"]["outcome"]=="PASS" for t in all_tasks); np=sum(t["challenger"]["outcome"]=="PASS" for t in all_tasks)
    nu=sum(t["challenger"]["outcome"]=="UNKNOWN" for t in all_tasks)
    eligible=wins/len(all_tasks)>=.7 and np-bp>=2 and losses==0 and nu==0 and not critical
    r={"id":c["id"],"selftests":tests,"task_count":len(all_tasks),"tasks":all_tasks,"wins":wins,"losses":losses,"ties":len(all_tasks)-wins-losses,
       "win_rate":wins/len(all_tasks),"baseline_pass":bp,"challenger_pass":np,"challenger_unknown":nu,
       "critical":bool(critical),"source_and_metadata_api_attempts":len(reads.trace),"request_trace":reads.trace,
       "budget_events":reads.budget.events,"chain_verified":chain_ok,"chain_head":chain[-1]["sha256"],"chain_events":len(chain),
       "elapsed_seconds":round(time.monotonic()-start,4),"decision":"SCOPED_ELIGIBILITY_REVIEW_ONLY" if eligible else "RETAIN_CHAMPION",
       "actual_promotion":"BLOCKED","human_approval":"NOT_GIVEN","preproduction":"NOT_DEMONSTRATED"}
    print("SIEVE_R03_REPORT "+json.dumps(r,ensure_ascii=True,separators=(",",":")))

if __name__=="__main__":
    main()
