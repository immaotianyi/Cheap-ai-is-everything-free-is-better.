import {review as verifyProvenance,gitBlob} from "./connector_review.mjs";

const CHANNELS=["repo","code"], POLICIES=["baseline","candidate"], DEFAULT_POLICY="candidate";
const REPO=/^[A-Za-z0-9_.-]+\/[A-Za-z0-9_.-]+$/, SHA=/^[0-9a-f]{40}$/;
const repoOK=s=>typeof s==="string"&&REPO.test(s)&&s.split("/").every(x=>x!=="."&&x!=="..");
const positiveID=v=>{const n=typeof v==="string"&&/^[1-9]\d*$/.test(v)?Number(v):v;return Number.isSafeInteger(n)&&n>0?n:null};
const metric=v=>Number.isSafeInteger(v)&&v>=0?v:null;
const claims=c=>({capability:c,licence:"UNKNOWN",security:"UNKNOWN",integration:"UNKNOWN"});
function decode64(s){
 if(typeof s!=="string")throw Error("missing base64");
 s=s.replace(/[\r\n \t]/g,"");
 if(s.length>2000000||s.length%4!==0||!/^(?:[A-Za-z0-9+/]{4})*(?:[A-Za-z0-9+/]{2}==|[A-Za-z0-9+/]{3}=)?$/.test(s))throw Error("invalid base64");
 const chars="ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/",out=new Uint8Array(s.length/4*3-(s.endsWith("==")?2:s.endsWith("=")?1:0));
 let p=0;
 for(let i=0;i<s.length;i+=4){let v=(chars.indexOf(s[i])<<18)|(chars.indexOf(s[i+1])<<12)|((s[i+2]==="="?0:chars.indexOf(s[i+2]))<<6)|(s[i+3]==="="?0:chars.indexOf(s[i+3]));for(let j=2;j>=0;j--)if(p<out.length)out[p++]=(v>>>(8*j))&255}
 return out;
}
function utf8(bytes){
 if(bytes.length>1500000)throw Error("source too large");
 return decodeURIComponent(Array.from(bytes,b=>"%"+b.toString(16).padStart(2,"0")).join(""));
}
function parseAction(text){
 // Conservative subset: simple block-mapping YAML, no evaluation, no aliases or merges at key level.
 if(typeof text!=="string"||text.includes("\t")||text.includes("\u0000"))return null;
 const lines=text.replace(/^\uFEFF/,"").split(/\r?\n/);
 const blocks={};
 for(const name of ["inputs","runs"]){
  const found=lines.map((s,i)=>({s,i})).filter(x=>new RegExp("^"+name+":\\s*(?:#.*)?$").test(x.s));
  if(found.length!==1)return null;
  const start=found[0].i+1;
  let end=start;
  while(end<lines.length&&(!lines[end].trim()||/^\s*#/.test(lines[end])||/^\s/.test(lines[end])))end++;
  const active=lines.slice(start,end).map((s,i)=>({s,i:start+i+1})).filter(x=>x.s.trim()&&!/^\s*#/.test(x.s));
  if(!active.length)return null;
  const indent=Math.min(...active.map(x=>x.s.match(/^ */)[0].length));
  if(indent<1)return null;
  const immediate=active.filter(x=>x.s.match(/^ */)[0].length===indent);
  const keys={},anchors={};let previous=null,indentlessSteps=false;
  for(const {s,i} of immediate){
   // YAML permits an indentless block sequence as the value of runs.steps.
   // Ignore only that sequence's entries; never treat them as input keys.
   if(/^-(?:\s|$)/.test(s.trim())){
    if(name!=="runs"||previous!=="steps"||!/^(?:#.*)?$/.test(keys.steps))return null;
    indentlessSteps=true;continue;
   }
   const m=s.trim().match(/^([A-Za-z0-9_-]+|'[A-Za-z0-9_-]+'|"[A-Za-z0-9_-]+"):\s*(.*)$/);
   if(!m)return null;
   const key=m[1].replace(/^['"]|['"]$/g,"");
   if(Object.hasOwn(keys,key)||key==="__proto__"||key==="constructor")return null;
   keys[key]=m[2];anchors[key]={line:i,key};previous=key;
  }
  blocks[name]={keys,anchors,indentlessSteps};
 }
 const inputs=Object.keys(blocks.inputs.keys);
 // Each declared input must be a block mapping, not an alias/inline scalar.
 if(inputs.some(k=>!/^(?:#.*)?$/.test(blocks.inputs.keys[k])))return null;
 const u=blocks.runs.keys.using;
 if(typeof u!=="string")return null;
 const using=u.match(/^['"]?([A-Za-z0-9_-]+)['"]?\s*(?:#.*)?$/)?.[1];
 if(!using||(blocks.runs.indentlessSteps&&using!=="composite"))return null;
 const purpose_fields=[];
 for(const k of ["name","description"]){
  const candidates=lines.map((s,i)=>({s,i})).filter(x=>new RegExp("^"+k+":").test(x.s));
  if(candidates.length!==1)continue;
  const {s,i}=candidates[0];let v=s.slice(k.length+1).trim(),end=i;
  if(/^[>|][+-]?(?:\s+#.*)?$/.test(v)){
   const chunks=[];
   for(let j=i+1;j<lines.length&&(/^ +\S/.test(lines[j])||!lines[j].trim());j++){chunks.push(lines[j].trim());end=j}
   v=chunks.join(" ").trim();
  }else{
   v=v.replace(/\s+#.*$/,"").trim();
   if((v.startsWith("'")&&v.endsWith("'"))||(v.startsWith('"')&&v.endsWith('"')))v=v.slice(1,-1);
   else if(/^[\[{&*!]/.test(v))continue;
  }
  if(v&&v.length<=600)purpose_fields.push({key:k,value:v,start_line:i+1,end_line:end+1});
 }
 return {inputs,using,input_anchors:blocks.inputs.anchors,using_anchor:blocks.runs.anchors.using,purpose_fields};
}
function readManifest(obj){
 if(!obj||obj.encoding!=="base64"||obj.git_lfs_pointer===true||!SHA.test(obj.sha||""))return {status:"UNKNOWN",reason:"missing bytes"};
 try{const bytes=decode64(obj.content),blob=gitBlob(bytes);
  if(blob!==obj.sha)return {status:"INTEGRITY_FAILURE",provider_blob:obj.sha,computed_blob:blob};
  const parsed=parseAction(utf8(bytes));
  if(!parsed)return {status:"UNKNOWN",reason:"unsupported/ambiguous YAML",blob_sha:blob,size:bytes.length};
  return {status:"DECLARED",blob_sha:blob,size:bytes.length,...parsed};
 }catch(e){return {status:"UNKNOWN",reason:String(e).slice(0,160)}}
}
function query(t,channel,variant){
 const terms=t.intent_terms.map(x=>x.includes(" ")?'"'+x+'"':x);
 const rare=[...t.required_inputs].sort((a,b)=>b.length-a.length||(a<b?-1:1))[0];
 if(channel==="repo")return {query:variant===0?terms.join(" ")+" in:name,description":terms[0]+" "+'"'+rare+'"'+" in:name,description,readme",per_page:8,page:1};
 if(channel==="code")return {query:variant===0?"filename:action.yml "+'"'+rare+'" '+terms[0]:"filename:action.yml "+terms.join(" ")+" in:file",per_page:8};
 throw Error("bad channel");
}
function fromURL(url){
 if(typeof url!=="string")return null;
 const m=url.match(/^https:\/\/github\.com\/([A-Za-z0-9_.-]+\/[A-Za-z0-9_.-]+)(?:\/(?:$|(?:blob|tree|releases)(?:\/|$)))?$/)||
 url.match(/^https:\/\/github\.com\/([A-Za-z0-9_.-]+\/[A-Za-z0-9_.-]+)\/(?:blob|tree|releases)\/[^?#]+(?:[?#].*)?$/);
 if(!m||!repoOK(m[1])||/^(topics|orgs|users|marketplace|features|search|collections|sponsors|login|settings|explore)\//i.test(m[1]))return null;
 return m[1].replace(/\.git$/,"");
}
function searchRows(channel,raw){
 const rows=channel==="repo"?raw?.repositories:raw?.items;
 if(!Array.isArray(rows))throw Error("malformed search");
 const all=[];
 for(const [i,x] of rows.entries()){
  const repo=channel==="repo"?(x.full_name??x.repository_full_name):x.repository?.full_name;
  if(!repoOK(repo))continue;
  let source_pin=null;
  if(channel==="code"){
   const expected="https://github.com/"+repo+"/blob/";
   const rest=typeof x.html_url==="string"&&x.html_url.startsWith(expected)?x.html_url.slice(expected.length):"";
   const m=rest.match(/^([a-f0-9]{40})\/action\.yml$/);
   if(x.path!=="action.yml"||!m||!SHA.test(x.sha||"")||!positiveID(x.repository?.id))continue;
   source_pin={commit:m[1],blob_sha:x.sha,path:"action.yml"};
  }
  all.push({repo,rank:i+1,search_id:channel==="repo"?positiveID(x.id??x.repository_id):positiveID(x.repository.id),url:channel==="repo"?"https://github.com/"+repo:x.html_url,source_pin,description:typeof (channel==="repo"?x.description:x.repository?.description)==="string"?(channel==="repo"?x.description:x.repository.description).slice(0,600):null});
 }
 const seen=new Set(),short=[];
 for(const r of all){const k=r.repo.toLowerCase();if(!seen.has(k)){seen.add(k);if(short.length<8)short.push(r)}}
 return {returned:rows.length,valid:all.length,within_duplicates:all.length-seen.size,short,total_count:channel==="code"?(raw.total_count??null):null,incomplete:channel==="code"?(raw.incomplete_results??null):null};
}
class Budget {
 constructor(limit,transport){this.limit=limit;this.transport=transport;this.trace=[];this.cache=new Map()}
 async read(kind,args){
  const k=JSON.stringify([kind,args]);
  if(this.cache.has(k))return this.cache.get(k);
  if(this.trace.length>=this.limit)throw Error("budget exhausted before call");
  const ev={ordinal:this.trace.length+1,kind,args,status:"ATTEMPTED",timestamp:new Date().toISOString()};
  this.trace.push(ev);const start=Date.now();let x=null;
  try{x=await this.transport(kind,args);ev.status="FETCHED"}catch(e){ev.status="UNKNOWN";ev.error=String(e).slice(0,280)}
  ev.elapsed_ms=Date.now()-start;const result={x,ev};this.cache.set(k,result);return result;
 }
}
function scoreCredit(ledger,context,channel){
 const x=ledger?.contexts?.[context]?.[channel];
 return x&&x.good>0?x.good/(x.calls+(x.unknown??0)+2):0;
}
function normalized(s){return String(s??"").toLowerCase().replace(/[^a-z0-9]+/g," ").trim()}
function groupMatch(text,groups){
 const s=" "+normalized(text)+" ";
 return groups.map(g=>g.some(x=>s.includes(" "+normalized(x)+" ")));
}
function nameSignal(r,t){return groupMatch(r.repo.split("/").at(-1),t.purpose_groups).filter(Boolean).length}
function purposeSignal(manifest,t){
 const fields=manifest?.purpose_fields??[];
 const matches=groupMatch(fields.map(x=>x.value).join(" "),t.purpose_groups);
 return {status:matches.every(Boolean)&&fields.length?"DECLARED_PURPOSE_MATCH":"UNKNOWN",matches,fields};
}
function mergeDiscoveries(searches){
 const by=new Map();
 for(const s of searches)for(const hit of s.short){
  const key=hit.repo.toLowerCase();let r=by.get(key);
  if(!r){r={repo:hit.repo,first_index:by.size,appearances:[],search_ids:[],descriptions:[]};by.set(key,r)}
  if(hit.description&&!r.descriptions.includes(hit.description))r.descriptions.push(hit.description);
  r.appearances.push({channel:s.channel,variant:s.variant,rank:hit.rank,url:hit.url,query_ordinal:s.ordinal,source_pin:hit.source_pin});
  if(hit.search_id!==null&&!r.search_ids.includes(hit.search_id))r.search_ids.push(hit.search_id);
 }
 return [...by.values()];
}
function calibrationOrder(rows){
 const out=[];for(const c of CHANNELS){const r=rows.find(x=>!out.includes(x)&&x.appearances.some(a=>a.channel===c));if(r)out.push(r)}return [...out,...rows.filter(x=>!out.includes(x))];
}
function discoverOrder(rows,t,ledger){
 const context=t.domain==="environment"?"environment":null;
 const score=r=>r.appearances.reduce((s,a)=>s+(1+scoreCredit(ledger,context,a.channel))/a.rank,0);
 const signal=r=>groupMatch(r.repo+" "+r.descriptions.join(" "),t.purpose_groups).filter(Boolean).length;
 return [...rows].sort((a,b)=>signal(b)-signal(a)||nameSignal(b,t)-nameSignal(a,t)||score(b)-score(a)||a.first_index-b.first_index);
}
function redirectID(s){
 if(typeof s!=="string"||s.trim()!==s||!/^https:\/\/api\.github\.com\/repositories\/[1-9]\d*$/.test(s))return null;
 return positiveID(s.split("/").pop());
}
function metaObj(x,normalized){
 const id=positiveID(x?.id),name=normalized?x?.repository_full_name:x?.full_name;
 if(!id||!repoOK(name)||(normalized?x.visibility!=="public":x.private!==false||(x.visibility!==undefined&&x.visibility!=="public")))return null;
 return {id,name,branch:x.default_branch??null,archived:typeof x.archived==="boolean"?x.archived:null,stars:metric(x.stargazers_count),forks:metric(x.forks_count),subscribers:metric(x.subscribers_count),maintained:null,adoption:null,declared_license:x.license?.spdx_id??null};
}
async function acquireMeta(r,b){
 if(r.search_ids.length>1)return {status:"UNKNOWN",reason:"conflicting search repository IDs"};
 const a=await b.read("metadata_by_name",{repo:r.repo});let m=metaObj(a.x,false);
 if(m&&m.name.toLowerCase()!==r.repo.toLowerCase())return {status:"UNKNOWN",reason:"direct identity mismatch"};
 if(!m&&a.x?.message==="Moved Permanently"){
  const id=redirectID(a.x.url);a.ev.redirect={target:a.x.url,id};if(!id)return {status:"UNKNOWN",reason:"unsafe redirect"};
  const q=await b.read("metadata_by_id",{id});m=metaObj(q.x,true);
  if(!m||m.id!==id)return {status:"UNKNOWN",reason:"redirect identity mismatch"};
  q.ev.metadata=m;
 }
 if(!m)return {status:"UNKNOWN",reason:"unavailable public metadata"};
 if(r.search_ids.length===1&&m.id!==r.search_ids[0])return {status:"UNKNOWN",reason:"search stable ID mismatch",observed:m};
 a.ev.metadata=m;
 return {status:"FETCHED",...m,identity_anchor:r.search_ids.length?"SEARCH_STABLE_ID":"DIRECT_PUBLIC_METADATA_ONLY"};
}
function percentile(xs,v){const a=xs.filter(x=>x!==null);return v===null?null:a.length===1?.5:(a.filter(x=>x<v).length+(a.filter(x=>x===v).length-1)/2)/(a.length-1)}
function community(rows){
 const w={stars:.5,forks:.15,subscribers:.1,maintained:.15,adoption:.1};
 return rows.map(r=>{
  let lo=0,unknown=0;
  for(const [k,z] of Object.entries(w)){const p=percentile(rows.map(x=>x.metadata[k]),r.metadata[k]);if(p===null)unknown+=z;else lo+=z*p}
  return {...r,priority_interval:[Math.round(lo*10000)/100,Math.round((lo+unknown)*10000)/100]};
 }).sort((a,b)=>b.priority_interval[0]-a.priority_interval[0]||(a.metadata.name<b.metadata.name?-1:a.metadata.name>b.metadata.name?1:0));
}
async function inspect(t,row,b){
 const m=row.metadata,decision={repo:row.repo,repo_id:m.id,canonical_repo:m.name,identity_anchor:m.identity_anchor,declared_license:m.declared_license,required:t.required_inputs.map(key=>({key,status:"UNKNOWN"})),manifest:{status:"UNKNOWN"},claims:claims("UNKNOWN"),adoption:"BLOCKED",decision:"HOLD_UNKNOWN"};
 if(m.archived!==false)return {...decision,reason:"archive status unknown/ineligible"};
 const pins=row.appearances.filter(a=>a.source_pin).map(a=>a.source_pin);
 let commit,pin=null;
 if(pins.length){
  pin=pins[0];commit=pin.commit;
  if(pins.some(x=>x.commit===commit&&x.blob_sha!==pin.blob_sha))return {...decision,reason:"conflicting search blob pins"};
 }else{
  if(typeof m.branch!=="string"||!m.branch)return {...decision,reason:"branch unavailable"};
  const q=await b.read("branch",{repo:m.name,branch:m.branch});commit=q.x?.commit?.sha;
  if(!SHA.test(commit||""))return {...decision,reason:"branch pin unavailable"};
  q.ev.commit=commit;
 }
 decision.source_pin=pin;
 let raw=null;
 const p=await verifyProvenance({id:t.id,alias:row.repo,path:t.manifest,commit,expected_repo_id:m.id},"candidate",async(kind,args)=>{
  const z=await b.read(kind,args);
  if(kind==="pinned_file")raw=z.x;
  return z.x;
 });
 const d=p.dossier,manifest=raw?readManifest(raw):{status:"UNKNOWN",reason:"source unavailable"};
 const f=b.trace.find(x=>x.kind==="pinned_file"&&x.args.repo===m.name&&x.args.commit===commit&&x.args.path===t.manifest);
 if(f)f.manifest=manifest.status==="DECLARED"?{status:manifest.status,blob_sha:manifest.blob_sha,size:manifest.size,inputs:manifest.inputs,using:manifest.using,purpose_fields:manifest.purpose_fields}:{status:manifest.status,reason:manifest.reason,blob_sha:manifest.blob_sha};
 if(d.integrity_failure||manifest.status==="INTEGRITY_FAILURE"||(pin&&d.status==="BOUND"&&d.blob_sha!==pin.blob_sha))return {...decision,commit,provenance:d,manifest,integrity_failure:true,reason:"source bytes mismatch"};
 if(d.status!=="BOUND"||manifest.status!=="DECLARED"||manifest.blob_sha!==d.blob_sha)return {...decision,commit,provenance:d,manifest,reason:"pinned contract unknown"};
 const required=t.required_inputs.map(key=>({key,status:manifest.inputs.includes(key)?"PRESENT":"ABSENT",anchor:manifest.input_anchors[key]??null}));
 const ok=required.every(x=>x.status==="PRESENT"),purpose=purposeSignal(manifest,t);
 const qualified=ok&&purpose.status==="DECLARED_PURPOSE_MATCH";
 return {...decision,commit,provenance:d,manifest,required,purpose,claims:claims(qualified?"VERIFIED":ok?"UNKNOWN":"FAILED"),decision:qualified?"REVIEW_SOURCE_ONLY":"HOLD_UNKNOWN",reason:qualified?"DECLARED_INTERFACE_AND_PURPOSE_MATCH":ok?"PURPOSE_UNPROVEN":"REQUIRED_INPUT_ABSENT"};
}
function validateTask(t){
 if(!t||!["calibration","evaluation"].includes(t.split)||!["environment","release"].includes(t.context)||!/^([CT])\d{2}$/.test(t.id)||typeof t.description!=="string"||typeof t.short_query!=="string"||t.manifest!=="action.yml"||!Array.isArray(t.required_inputs)||!t.required_inputs.length||t.required_inputs.some(x=>! /^[A-Za-z0-9_-]+$/.test(x))||new Set(t.required_inputs).size!==t.required_inputs.length)throw Error("invalid task");
}
async function runTask(t,transport,ledger,policy=DEFAULT_POLICY){
 validateTask(t);if(!POLICIES.includes(policy))throw Error("policy");
 const b=new Budget(12,transport),searches=[];
 const context=t.domain==="environment"?"environment":null;
 const third=scoreCredit(ledger,context,"code")>scoreCredit(ledger,context,"repo")?"code":"repo";
 for(const [channel,variant] of [["repo",0],["code",0],[third,1]]){
  const args=query(t,channel,variant);
  const x=await b.read("search_"+channel,args);
  let a={returned:0,valid:0,within_duplicates:0,short:[],total_count:null,incomplete:null};
  if(x.x){try{a=searchRows(channel,x.x)}catch(e){x.ev.status="UNKNOWN";x.ev.error=String(e)}}
  const s={channel,variant,ordinal:x.ev.ordinal,status:x.ev.status,...a};searches.push(s);x.ev.search=s;
 }
 const pool=mergeDiscoveries(searches),ordered=discoverOrder(pool,t,ledger);
 const metadata=[];
 for(const row of ordered.slice(0,3)){
  // Leave room for two branch+file reads; the total pre-call cap is nonnegotiable.
  if(b.trace.length>=8)break;
  metadata.push({...row,metadata:await acquireMeta(row,b)});
 }
 const valid=metadata.filter(r=>r.metadata.status==="FETCHED");
 // Deduplicate by stable repository ID once metadata becomes available.
 const ids=new Set(),unique=valid.filter(r=>{if(ids.has(r.metadata.id))return false;ids.add(r.metadata.id);return true});
 const native=community(unique),rankMap=new Map(native.map(r=>[r.metadata.id,r.priority_interval]));
 const queue=unique.map(r=>({...r,priority_interval:rankMap.get(r.metadata.id)}));
 const reviewed=[];let selected=null;
 for(const row of queue.slice(0,2)){
  if(b.trace.length>10)break;
  const d=await inspect(t,row,b);reviewed.push(d);
  if(d.integrity_failure)break;
  // Inspect both reserved alternatives, even if the first manifest matches.
 }
 const eligible=reviewed.filter(d=>d.decision==="REVIEW_SOURCE_ONLY");
 if(reviewed.length===Math.min(2,queue.length)&&!reviewed.some(d=>d.integrity_failure)&&eligible.length===1)selected=eligible[0];
 const stop_reason=selected?"UNIQUE_DECLARED_MATCH":eligible.length>1?"AMBIGUOUS_DECLARED_MATCH":reviewed.length<Math.min(2,queue.length)?"REVIEW_BUDGET_INCOMPLETE":"NO_DECLARED_MATCH";
 return {id:t.id,split:t.split,context:t.context,domain:t.domain,policy,stop_reason,third_channel:third,credit_used:{repo:scoreCredit(ledger,context,"repo"),code:scoreCredit(ledger,context,"code")},searches,pool,metadata,queue:queue.map(r=>({repo:r.repo,repo_id:r.metadata.id,priority_interval:r.priority_interval})),reviewed,selected:selected?selected.repo_id:null,selected_dossier:selected??null,trace:b.trace,attempts:b.trace.length,limit:12,claims:selected?selected.claims:claims("UNKNOWN"),adoption:"BLOCKED",human_approval:"NOT_GIVEN",scope:"declared CI action interface; no runtime capability or adoption proof"};
}
function gradeCandidate(d,ref){
 if(!d||d.manifest.status!=="DECLARED"||d.provenance?.status!=="BOUND")return "UNKNOWN";
 if(d.repo_id!==ref.repo_id||d.required.some(x=>x.status==="ABSENT"))return "FAIL";
 return d.required.every(x=>x.status==="PRESENT")?"PASS":"UNKNOWN";
}
function makeLedger(reports,refs){
 const contexts={};
 for(const t of reports){
  const ref=refs.find(x=>x.id===t.id);if(!ref||ref.status!=="FROZEN"||t.split!=="calibration")throw Error("invalid calibration reference");
  const ctx=contexts[t.context]??={repo:{calls:0,returned:0,exposures:0,duplicates:0,good:0,bad:0,unknown:0,reviewed:0},code:{calls:0,returned:0,exposures:0,duplicates:0,good:0,bad:0,unknown:0,reviewed:0}};
  for(const s of t.searches){const x=ctx[s.channel];x.calls++;x.returned+=s.returned;x.exposures+=s.short.length;x.duplicates+=s.within_duplicates}
  const reviewedById=new Map(t.reviewed.map(d=>[d.repo_id,d]));
  const rowMeta=new Map(t.metadata.filter(x=>x.metadata.status==="FETCHED").map(x=>[x.repo.toLowerCase(),x.metadata.id]));
  const merged=new Map();
  for(const row of t.pool){const id=rowMeta.get(row.repo.toLowerCase()),key=id?"id:"+id:"name:"+row.repo.toLowerCase();let x=merged.get(key);if(!x){x={id,channels:new Set(),occurrences:[]};merged.set(key,x)}for(const a of row.appearances){x.channels.add(a.channel);x.occurrences.push(a.channel)}}
  for(const x of merged.values()){
   const d=reviewedById.get(x.id),label=gradeCandidate(d,ref),weight=1/x.channels.size;
   for(const c of x.channels){const p=ctx[c];p.duplicates+=Math.max(0,x.occurrences.filter(z=>z===c).length-1);p[label==="PASS"?"good":label==="FAIL"?"bad":"unknown"]+=weight;if(label!=="UNKNOWN")p.reviewed+=weight}
  }
 }
 return {contexts,method:"equal fractional attribution among channels for distinct reviewed repository per task; unknown/unreviewed preserved; score=(good+1)/(calls+2); descriptive convenience calibration only",calibration_ids:reports.map(x=>x.id)};
}
async function selfTest(){
 const tests=[];const check=(name,pass)=>{if(!pass)throw Error("test failed "+name);tests.push({name,pass:true})};
 const good=parseAction("name: demo\ninputs:\n  path:\n    description: x\n  'cache-to':\n    required: false\nruns:\n  using: 'node20'\n  main: x.js\n");
 check("simple inputs and runs",good?.inputs.join()==="path,cache-to"&&good.using==="node20");
 check("duplicate input rejected",parseAction("inputs:\n  x:\n  x:\nruns:\n  using: node20\n")===null);
 check("aliases rejected",parseAction("inputs:\n  x: *other\nruns:\n  using: node20\n")===null);
 check("nested keys not input",!good.inputs.includes("description"));
 check("composite indentless steps",parseAction("inputs:\n  packages-dir: # alias\n    description: x\nruns:\n  using: composite\n  steps:\n  - name: x\n    run: echo x\n")?.inputs.join()==="packages-dir");
 check("indentless input list rejected",parseAction("inputs:\n  x:\n  - name: bad\nruns:\n  using: composite\n")===null);
 check("runs sequence without steps rejected",parseAction("inputs:\n  x:\nruns:\n  using: composite\n  - name: bad\n")===null);
 check("noncomposite indentless steps rejected",parseAction("inputs:\n  x:\nruns:\n  using: node20\n  steps:\n  - name: bad\n")===null);
 check("GitHub exact host",fromURL("https://github.com/o/r/blob/main/action.yml")==="o/r"&&fromURL("https://github.com.evil.example/o/r")===null);
 const z=searchRows("code",{items:[{repository:{id:3,full_name:"o/r"},path:"action.yml",sha:"b".repeat(40),html_url:"https://github.com/o/r/blob/"+"a".repeat(40)+"/action.yml"},{repository:{id:4,full_name:"o/other"},path:"nested/action.yml",sha:"b".repeat(40),html_url:"https://github.com/o/other/blob/"+"a".repeat(40)+"/nested/action.yml"}]});
 check("code root pin and stable id",z.short.length===1&&z.short[0].source_pin.commit==="a".repeat(40)&&z.short[0].search_id===3);
 const pool=mergeDiscoveries([{channel:"repo",variant:0,ordinal:1,short:[{repo:"o/a",rank:1,search_id:null,url:"x",source_pin:null},{repo:"o/b",rank:2,search_id:null,url:"y",source_pin:null}]},{channel:"code",variant:0,ordinal:2,short:z.short}]);
 check("calibration channel exploration",calibrationOrder(pool).map(x=>x.repo).join()==="o/a,o/r,o/b");
 check("unsafe redirect",redirectID("https://evil.example/repositories/1")===null&&redirectID("https://api.github.com/repositories/1")===1);
 check("zero is metric",metric(0)===0&&metric(undefined)===null);
 const b=new Budget(1,async()=>({ok:true}));await b.read("x",{a:1});await b.read("x",{a:1});
 let denied=false;try{await b.read("y",{})}catch(e){denied=true}
 check("pre-call budget and dedup",denied&&b.trace.length===1);
 const l={contexts:{environment:{code:{good:3,calls:3},repo:{good:0,calls:3}}}};
 check("positive evidence only",scoreCredit(l,"environment","code")>scoreCredit(l,"environment","repo")&&scoreCredit(l,"release","code")===0);
 check("required unknown remains unknown",gradeCandidate({manifest:{status:"UNKNOWN"}},{repo_id:1})==="UNKNOWN");
 check("purpose exact word boundary",groupMatch("setup ruby", [["ruby"],["setup"]]).every(Boolean)&&!groupMatch("rubygems setup",[["ruby"]])[0]);
 const purpose=parseAction("name: 'Set up example'\ndescription: >-\n  Install the example runtime\n  on a runner.\ninputs:\n  key:\n    description: x\nruns:\n  using: node20\n");
 check("purpose line anchors",purpose.purpose_fields.length===2&&purpose.purpose_fields[1].start_line===2&&purpose.purpose_fields[1].end_line===4);
 check("purpose does not follow input name alone",purposeSignal(purpose,{purpose_groups:[["ruby"]]}).status==="UNKNOWN");
 return tests;
}
export {DEFAULT_POLICY,parseAction,readManifest,runTask,makeLedger,gradeCandidate,selfTest,groupMatch,purposeSignal,discoverOrder};
