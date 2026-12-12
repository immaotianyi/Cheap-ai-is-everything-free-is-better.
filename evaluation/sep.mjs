function parseLocator(url) {
  if (typeof url !== "string") return null;
  const m = url.match(/^https:\/\/github\.com\/([A-Za-z0-9_.-]+\/[A-Za-z0-9_.-]+)\/blob\/([0-9a-f]{40})\/([^#?]+)#L([1-9]\d*)(?:-L([1-9]\d*))?$/);
  if (!m) return null;
  const start = Number(m[4]), end = Number(m[5] || m[4]);
  if (!Number.isSafeInteger(start) || !Number.isSafeInteger(end) || start > end || m[3].split("/").includes("..")) return null;
  return {repository:m[1],commit:m[2],path:m[3],start,end};
}

function countLines(source) {
  if (typeof source !== "string") throw Error("source must be text");
  return source === "" ? 0 : source.split(/\r\n|\n|\r/).length - (/(?:\r\n|\n|\r)$/.test(source) ? 1 : 0);
}

function locatorDecision(url, snapshot) {
  const loc=parseLocator(url);
  if (!loc) return {baseline:"REJECT",candidate:"REJECT",reason:"INVALID_SYNTAX"};
  if (!snapshot || snapshot.status !== "FETCHED") return {baseline:"BOUND",candidate:"UNKNOWN",reason:"SOURCE_UNAVAILABLE"};
  if (!Number.isSafeInteger(snapshot.line_count) || snapshot.line_count < 0 || snapshot.repository !== loc.repository || snapshot.commit !== loc.commit || snapshot.path !== loc.path || !/^[0-9a-f]{40}$/.test(snapshot.reported_blob || "")) return {baseline:"BOUND",candidate:"UNKNOWN",reason:"INVALID_SNAPSHOT"};
  return loc.end <= snapshot.line_count ? {baseline:"BOUND",candidate:"LOCATOR_RESOLVED",reason:"RANGE_PRESENT"} : {baseline:"BOUND",candidate:"REJECT",reason:"OUT_OF_RANGE"};
}

function tokens(s) {return new Set(String(s).toLowerCase().match(/[a-z0-9]+/g)||[])}

function overlap(query,url) {
  const l=parseLocator(url);
  if (!l) return 0;
  const p=tokens(l.path);return [...tokens(query)].filter(t=>p.has(t)).length;
}

function outcome(rating) {return typeof rating==="number"&&Number.isFinite(rating)&&rating>=0&&rating<=3?(rating>=2?"PASS":"FAIL"):"UNKNOWN"}

function evaluateTask(task) {
  if (!task || !Array.isArray(task.candidates) || task.candidates.length!==3 || new Set(task.candidates.map(c=>c.url)).size!==3) throw Error("invalid task candidates");
  const candidates=task.candidates.map(c=>({...c,overlap:overlap(task.query,c.url),outcome:outcome(c.reference_median)}));
  const old=candidates[0];const best=[...candidates].sort((a,b)=>b.overlap-a.overlap||a.first_record_index-b.first_record_index)[0];
  const comparison=old.outcome==="UNKNOWN"||best.outcome==="UNKNOWN"?"UNKNOWN":best.reference_median>old.reference_median?"WIN":best.reference_median<old.reference_median?"LOSS":"TIE";
  const binary=old.outcome==="UNKNOWN"||best.outcome==="UNKNOWN"?"UNKNOWN":old.outcome===best.outcome?"TIE":best.outcome==="PASS"?"WIN":"LOSS";
  return {id:task.id,language:task.language,query:task.query,candidates,baseline:{url:old.url,rating:old.reference_median,outcome:old.outcome},challenger:{url:best.url,rating:best.reference_median,outcome:best.outcome},ordinal_comparison:comparison,binary_comparison:binary};
}

function selfTest() {
  const p="https://github.com/o/r/blob/"+"a".repeat(40)+"/src/file.go#L2-L3",l=parseLocator(p);
  const s={status:"FETCHED",repository:"o/r",commit:"a".repeat(40),path:"src/file.go",reported_blob:"b".repeat(40),line_count:3};
  const tests=[
    ["valid locator",l&&l.start===2&&l.end===3],
    ["invalid reversed span",parseLocator(p.replace("L2-L3","L3-L2"))===null],
    ["traversal",parseLocator(p.replace("src/file.go","../file.go"))===null],
    ["empty file",countLines("")===0],["trailing newline",countLines("a\nb\n")===2],["CRLF",countLines("a\r\nb")===2],
    ["resolved",locatorDecision(p,s).candidate==="LOCATOR_RESOLVED"],["out of bounds",locatorDecision(p,{...s,line_count:2}).candidate==="REJECT"],["missing",locatorDecision(p,null).candidate==="UNKNOWN"],["wrong identity",locatorDecision(p,{...s,path:"other"}).candidate==="UNKNOWN"],["missing rating",outcome("UNKNOWN")==="UNKNOWN"],["rating bounds",outcome(4)==="UNKNOWN"],["threshold",outcome(2)==="PASS"&&outcome(1.5)==="FAIL"],["token overlap",overlap("file other",p)===1]
  ];
  return tests.map(([name,pass])=>({name,pass:!!pass}));
}

export {parseLocator,countLines,locatorDecision,overlap,outcome,evaluateTask,selfTest};
