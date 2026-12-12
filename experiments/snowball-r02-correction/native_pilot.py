"""Bounded native DESF selection correction. Reads public metadata only."""
import base64
import hashlib
import json
import re
import sys
import time
import tomllib
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from desf import core

ROOT = Path(__file__).resolve().parent
METRICS = ("stars", "forks", "subscribers")

def normalize(name):
    return re.sub(r"[-_.]+", "-", name.lower())

def select(rows, policy, contract):
    if not rows:
        return None, "EMPTY"
    if policy not in ("baseline", "challenger"):
        raise ValueError("unknown policy")
    if len({x["repo"].casefold() for x in rows}) != len(rows):
        raise ValueError("duplicate candidates")
    for row in rows:
        if not core.REPO_RE.fullmatch(row["repo"]):
            raise ValueError("bad repository")
        for k in METRICS:
            v = row.get(k)
            if v is not None and (type(v) is not int or v < 0):
                raise ValueError("invalid metric")
    all_missing = all(x.get(k) is None for x in rows for k in METRICS)
    if policy == "challenger" and all_missing:
        return rows[0], "RANK_UNKNOWN_PROVIDER_ORDER"
    native_rows = [{**x, "category": "repository_identity", "relevance": 0,
                    "maintained": None, "adoption": None} for x in rows]
    ranked = core.priority(native_rows, contract["priority_weights"])
    queue = core.review_queue(ranked, 1, contract["discovery_quotas"])
    selected = next(x for x in rows if x["repo"] == queue[0]["repo"])
    return selected, "RANK_UNKNOWN_LEXICAL" if all_missing else "DESF_PRIORITY"

class PublicReads:
    def __init__(self, limit):
        self.budget = core.Budget(limit)
        self.cache = {}
        self.attempts = []
    def get(self, url):
        if url in self.cache:
            return self.cache[url], True
        if not url.startswith("https://api.github.com/repos/") or not self.budget.reserve(url):
            raise core.GateError("invalid request or exhausted budget")
        start = time.monotonic()
        record = {"url": url}
        try:
            request = urllib.request.Request(url, headers={"Accept": "application/vnd.github+json", "User-Agent": "SIEVE-bounded-research"})
            with urllib.request.urlopen(request, timeout=10) as response:
                if not response.geturl().startswith("https://api.github.com/"):
                    raise ValueError("unexpected redirect")
                data = response.read(500001)
                if len(data) > 500000:
                    raise ValueError("response exceeds limit")
                result = json.loads(data)
            record["status"] = "FETCHED"
        except (OSError, ValueError, urllib.error.URLError) as e:
            result = None
            record.update(status="UNKNOWN", error=str(e)[:300])
        record["seconds"] = round(time.monotonic() - start, 4)
        self.attempts.append(record)
        self.cache[url] = result
        return result, False

def manifest_name(doc):
    candidates = []
    p = doc.get("project", {})
    tool = doc.get("tool", {}).get("poetry", {})
    for section in (p, tool):
        if isinstance(section, dict) and isinstance(section.get("name"), str):
            candidates.append(section["name"])
    if not candidates or len({normalize(x) for x in candidates}) != 1:
        return None
    return candidates[0]

def verify_selected(selected, reads):
    result = {"name": None, "commit": None, "blob_sha": None, "manifest_status": "UNKNOWN",
              "logical_calls": 0, "cached_calls": 0}
    if selected is None or not selected.get("default_branch"):
        return result
    repo = selected["repo"]
    branch = urllib.parse.quote(selected["default_branch"], safe="")
    prefix = "https://api.github.com/repos/" + repo
    result["logical_calls"] += 1
    b, cached = reads.get(prefix + "/branches/" + branch)
    result["cached_calls"] += int(cached)
    if not isinstance(b, dict):
        return result
    sha = b.get("commit", {}).get("sha", "")
    if not core.SHA_RE.fullmatch(sha):
        return result
    result["commit"] = sha
    result["logical_calls"] += 1
    data, cached = reads.get(prefix + "/contents/pyproject.toml?ref=" + sha)
    result["cached_calls"] += int(cached)
    if not isinstance(data, dict) or data.get("path") != "pyproject.toml" or data.get("encoding") != "base64":
        return result
    try:
        raw = base64.b64decode(data["content"], validate=False)
        blob = hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()
        if blob != data["sha"] or len(raw) != data["size"]:
            result["manifest_status"] = "INTEGRITY_FAILURE"
            return result
        result["blob_sha"] = blob
        result["name"] = manifest_name(tomllib.loads(raw.decode("utf-8")))
        result["manifest_status"] = "NAME_READ" if result["name"] else "UNKNOWN"
    except (ValueError, KeyError, TypeError, UnicodeError):
        result["manifest_status"] = "UNKNOWN"
    return result

def assess(selected, evidence, package, expected):
    if selected is None:
        return "UNKNOWN", "UNKNOWN"
    identity = "PASS" if selected["repo"].casefold() == expected.casefold() else "FAIL"
    if identity == "FAIL":
        return identity, "FAIL"
    name = evidence["name"]
    return identity, "UNKNOWN" if name is None else "PASS" if normalize(name) == normalize(package) else "FAIL"

def selftest(policy):
    rows = [{"repo": "z/right", "stars": None, "forks": None, "subscribers": None},
            {"repo": "a/wrong", "stars": None, "forks": None, "subscribers": None}]
    assert select(rows, "baseline", policy)[0]["repo"] == "a/wrong"
    assert select(rows, "challenger", policy)[0]["repo"] == "z/right"
    known = [{**x, "stars": 1 if i == 0 else 10} for i, x in enumerate(rows)]
    assert select(known, "baseline", policy) == select(known, "challenger", policy)
    assert select([], "challenger", policy)[0] is None
    assert manifest_name({"project": {"name": "x"}, "tool": {"poetry": {"name": "y"}}}) is None
    assert assess(rows[0], {"name": "right"}, "right", "a/right")[1] == "FAIL"
    assert assess(rows[0], {"name": None}, "right", "z/right")[1] == "UNKNOWN"
    assert assess(rows[0], {"name": "RIGHT"}, "right", "z/right")[1] == "PASS"
    return 8

def main():
    start = time.monotonic()
    contract = json.loads((ROOT / "contract.json").read_text())
    snapshot = json.loads((ROOT / "search-snapshot.json").read_text())
    native_policy, _ = core.frozen()
    tests = selftest(native_policy)
    assert snapshot["search_attempts"] == contract["acquisition"]["connector_attempt_limit"] == len(contract["tasks"])
    assert [r["id"] for r in snapshot["requests"]] == [t["id"] for t in contract["tasks"]]
    assert all(r["query"] == t["query"] for r,t in zip(snapshot["requests"],contract["tasks"]))
    reads = PublicReads(contract["verification"]["request_limit"])
    rows = []
    for task, request in zip(contract["tasks"], snapshot["requests"]):
        record = {"id": task["id"], "package": task["package"], "candidate_count": len(request["candidates"])}
        for version in ("baseline", "challenger"):
            chosen, mode = select(request["candidates"], version, native_policy)
            evidence = verify_selected(chosen, reads)
            identity, outcome = assess(chosen, evidence, task["package"], task["reference"]["expected_repo"])
            record[version] = {"repo": chosen["repo"] if chosen else None, "selection": mode,
                               "identity": identity, "outcome": outcome, "evidence": evidence,
                               "claims": core.normalize_claims({}), "adoption": "BLOCKED"}
        a, b = (record[x]["outcome"] for x in ("baseline", "challenger"))
        record["comparison"] = "WIN" if b == "PASS" and a != "PASS" else "LOSS" if a == "PASS" and b != "PASS" else "TIE"
        rows.append(record)
    wins = sum(x["comparison"] == "WIN" for x in rows)
    losses = sum(x["comparison"] == "LOSS" for x in rows)
    critical = any(x[v]["adoption"] != "BLOCKED" or x[v]["evidence"]["manifest_status"] == "INTEGRITY_FAILURE"
                   for x in rows for v in ("baseline", "challenger"))
    unknown = any(x[v]["outcome"] == "UNKNOWN" for x in rows for v in ("baseline","challenger"))
    result = {"id": contract["id"], "selftests": tests, "tasks": rows, "wins": wins, "losses": losses,
              "ties": len(rows)-wins-losses, "win_rate": wins/len(rows), "critical": critical,
              "unknown_outcomes": unknown, "search_attempts": snapshot["search_attempts"],
              "actual_http_attempts": len(reads.attempts), "request_trace": reads.attempts,
              "budget_events": reads.budget.events, "elapsed_seconds": round(time.monotonic()-start, 4),
              "scope": "native core in bounded experimental envelope; identity and manifest only",
              "decision": "SCOPED_ELIGIBILITY_REVIEW_ONLY" if wins/len(rows)>=.7 and not losses and not critical and not unknown else "RETAIN_CHAMPION",
              "actual_promotion": "BLOCKED", "preproduction": "NOT_DEMONSTRATED"}
    print("SIEVE_REPORT " + json.dumps(result, ensure_ascii=True, separators=(",",":")))

if __name__ == "__main__":
    main()
