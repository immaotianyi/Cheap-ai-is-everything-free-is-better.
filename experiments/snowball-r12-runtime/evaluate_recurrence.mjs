// Independent native recurrence evaluator derived from frozen R12 judge. Only trusted Node builtins and inert data.
import {runTask as controlledRun,chooseRoute as controlledChoice} from "../../sieve_live/runtime_research_r12.mjs";
import assert from "node:assert/strict";
import {readFile} from "node:fs/promises";
import {createHash,createHmac,timingSafeEqual,hkdfSync,webcrypto} from "node:crypto";
import {URL,URLSearchParams,domainToASCII,parse as legacyParse,resolve as legacyResolve} from "node:url";
import {MIMEType,isDeepStrictEqual as equal} from "node:util";
const here=new URL("./",import.meta.url),root=new URL("../../",import.meta.url);
const readJson=async p=>JSON.parse(await readFile(new URL(p,here),"utf8"));
const c=await readJson("recurrence-contract.json"),s=await readJson("recurrence-schedule.json");
const blob=b=>createHash("sha1").update("blob "+b.length+"\0").update(b).digest("hex");
const digest=x=>createHash("sha256").update(JSON.stringify(x)).digest("hex");
const require=(ok,msg)=>{if(!ok)throw Error(msg)};
for(const [p,h] of Object.entries(s.blobs))require(blob(await readFile(new URL(p,root)))===h,"frozen blob "+p);
const auditReads=[],dataReads=[];
async function readPinned(src,file,trace,tag){
 const e={tag,repo:src.repo,commit:src.commit,path:file.path,expected_blob:file.sha,status:"ATTEMPTED"};
 trace.push(e);
 try{
  require(/^[0-9a-f]{40}$/.test(src.commit)&&/^[0-9a-f]{40}$/.test(file.sha)&&/^[A-Za-z0-9_.-]+\/[A-Za-z0-9_.-]+$/.test(src.repo),"pin");
  require(file.path.split("/").every(x=>/^[A-Za-z0-9_.-]+$/.test(x)&&![".",".."].includes(x)),"path");
  const res=await fetch("https://raw.githubusercontent.com/"+src.repo+"/"+src.commit+"/"+file.path,{redirect:"error",signal:AbortSignal.timeout(20000)});
  require(res.ok&&res.body,"HTTP "+res.status);
  const rd=res.body.getReader(),parts=[];let n=0;
  while(true){const x=await rd.read();if(x.done)break;n+=x.value.length;if(n>400000){await rd.cancel();throw Error("size limit")}parts.push(Buffer.from(x.value))}
  const b=Buffer.concat(parts);e.actual_blob=blob(b);e.size=b.length;
  require(e.actual_blob===file.sha&&n===file.size,"fixed bytes");
  e.status="BOUND";return b;
 }catch(err){e.status="UNKNOWN";e.error=String(err).slice(0,200);return null}
}
const docs=new Map();
for(const [path,pin] of Object.entries(c.official.docs)){
 const b=await readPinned(c.official,{path,...pin},auditReads,"independent_source_audit");
 if(b)docs.set(path,new TextDecoder("utf-8",{fatal:true}).decode(b));
}
function locator(text,symbol){
 const lines=text.split("\n"),word=x=>x!==undefined&&/[A-Za-z0-9_]/.test(x);
 for(let i=0;i<lines.length;i++){
  const line=lines[i];if(!/^#{2,6} /.test(line))continue;
  let start=0;
  while(start<line.length){
   const j=line.indexOf(symbol,start);if(j<0)break;
   if(!word(line[j-1])&&!word(line[j+symbol.length]))return {symbol,line:i+1,heading:line};
   start=j+1;
  }
 }
 return null;
}
function qualifies(hit){
 if(hit.repo_id!==c.official.repo_id||hit.repo!==c.official.repo||!Object.hasOwn(c.official.docs,hit.path)||! /^[a-f0-9]{40}$/.test(hit.sha||""))return false;
 const prefix="https://github.com/"+c.official.repo+"/blob/";
 return typeof hit.url==="string"&&hit.url.startsWith(prefix)&&/^[a-f0-9]{40}$/.test(hit.url.slice(prefix.length).split("/")[0]);
}
function creditChoice(l){return l.direct.good>0&&l.direct.attempts>0&&l.code.attempts>0&&l.direct.good*l.code.attempts>l.code.good*l.direct.attempts?"direct":"code"}
function expectedClaims(bound){return {source_binding:bound?"VERIFIED":"UNKNOWN",declared_interface:bound?"VERIFIED":"UNKNOWN",capability:"UNKNOWN",licence:"UNKNOWN",security:"UNKNOWN",integration:"UNKNOWN"}}
function validate(r,t,policy,route){
 require(r.id===t.id&&r.split===t.split&&r.context===t.context&&r.policy===policy&&r.route===route,"report identity/route");
 require(r.module_blob===s.blobs["sieve_live/runtime_research_r12.mjs"]&&r.policy_commit===s.policy_commit,"execution binding");
 require(r.adoption==="BLOCKED"&&r.human_approval==="NOT_GIVEN"&&!r.integrity_failure,"hard gate");
 const cal=t.split==="calibration",limit=cal?2:3;
 require(r.limit===limit&&r.attempts===r.trace.length&&r.attempts<=limit,"budget");
 const trace=r.trace,requested=new Set();let cursor=0,selected=null;const boundReviews=[];
 function take(kind,args){
  const key=JSON.stringify([kind,args]);if(requested.has(key)||requested.size>=limit)return null;
  requested.add(key);
  const e=trace[cursor++];require(e&&e.kind===kind&&equal(e.args,args)&&e.ordinal===cursor&&["FETCHED","UNKNOWN"].includes(e.status),"actual route trace "+t.id+" "+kind);
  return e.status==="FETCHED"?e:null;
 }
 function review(path,route){
  const pin=c.official.docs[path];require(pin,"doc path");
  const e=take("pinned_doc",{repo:c.official.repo,path,commit:c.official.commit});
  if(!e)return;
  const d=r.source_reviews[boundReviews.length];require(d&&d.path===path&&d.route===route&&d.expected_blob===pin.sha&&d.commit===c.official.commit,"review trace binding");boundReviews.push(d);
  if(!e.proof){require(d.status==="UNKNOWN"&&!d.anchors.length,"missing proof discipline");return}
  require(docs.has(path),"independent source unavailable");
  const anchors=t.allowed_apis.map(x=>locator(docs.get(path),x)).filter(Boolean);
  require(d.status==="BOUND"&&d.blob_sha===pin.sha&&d.size===pin.size&&equal(d.anchors,anchors)&&equal(e.proof,{path,blob_sha:pin.sha,size:pin.size,anchors}),"exact independent source locator");
  if(anchors.length&&!selected){const a=anchors[0];selected={api:a.symbol,source:{repo:c.official.repo,repo_id:c.official.repo_id,commit:c.official.commit,path,blob_sha:pin.sha,line:a.line,heading:a.heading},route}}
 }
 function code(){
  const e=take("search_code",{query:"repo:"+c.official.repo+" path:doc/api "+'"'+t.allowed_apis[0]+'"',per_page:8});if(!e)return;
  require(Array.isArray(e.results)&&e.results.length<=8&&e.results.every((x,i)=>x.rank===i+1),"search evidence");
  const hit=e.results.find(qualifies);
  require(equal(e.chosen_hit,hit),"selected search hit");
  if(hit)review(hit.path,"code");
 }
 const direct=()=>review(t.doc_hint,"direct");
 if(route==="direct")direct();else code();
 if(!cal&&!selected){if(route==="direct")code();else direct()}
 require(cursor===trace.length&&boundReviews.length===r.source_reviews.length,"complete trace/denominator");
 require(equal(selected,r.selected)&&equal(r.claims,expectedClaims(!!selected))&&r.decision===(selected?"PENDING_INDEPENDENT_BEHAVIOR":"HOLD_UNKNOWN"),"source selection/claims");
 return {status:selected?"PASS":"UNKNOWN",selected,attempts:r.attempts};
}
function makeLedger(rows){
 const ledger={direct:{good:0,unknown:0,attempts:0},code:{good:0,unknown:0,attempts:0}};
 for(const r of rows){const a=ledger[r.route];a.attempts+=r.attempts;a[r.status==="PASS"?"good":"unknown"]++}
 return ledger;
}
const calibration=await readJson("calibration.json");
require(calibration.length===c.calibration.length*2,"calibration denominator");
const calResults=[];
for(const t of c.calibration)for(const route of ["direct","code"]){
 const matches=calibration.filter(x=>x.id===t.id&&x.route===route);
 require(matches.length===1,"calibration pair");
 const r=matches[0],v=validate(r,t,"baseline",route);
 calResults.push({id:t.id,route,status:v.status,attempts:v.attempts,selected:v.selected?.api??null});
}
const ledger=makeLedger(calResults),choice=creditChoice(ledger);
if(process.argv.includes("--calibration-only")){
 console.log("SIEVE_R12_CALIBRATION "+JSON.stringify({id:c.id,calibration:calResults,ledger,choice,source_audit_reads:auditReads,independent:true,scope:"known official docs, source declaration yield only"}));
}else{
 const frozen=await readJson("credit-ledger.json");
 require(equal(frozen.ledger,ledger)&&frozen.choice===choice&&frozen.independent===true,"frozen calibration parity");
 const fields=["href","protocol","username","password","host","hostname","port","pathname","search","hash"];
 const mismatch=(kind,field=null)=>({pass:false,reason:kind,field});
 function typedReject(e){return e instanceof TypeError||e instanceof RangeError&&["ERR_OUT_OF_RANGE","ERR_CRYPTO_INVALID_KEYLEN"].includes(e.code)||["ERR_CRYPTO_INVALID_KEYLEN","ERR_INVALID_ARG_VALUE","ERR_OUT_OF_RANGE"].includes(e?.code)}
 function hex(x){require(typeof x==="string"&&/^(?:[0-9a-fA-F]{2})*$/.test(x),"invalid hex reference");return Buffer.from(x,"hex")}
 function legacy(input,base){
  const v=legacyParse(base==null?input:legacyResolve(base,input)),auth=v.auth?.split(":")??[];
  return {href:v.href,protocol:v.protocol??"",username:auth[0]??"",password:auth.slice(1).join(":"),host:v.host??"",hostname:v.hostname??"",port:v.port??"",pathname:v.pathname??"",search:v.search??"",hash:v.hash??"",searchParams:new URLSearchParams(v.search??"")};
 }
 async function test(t,api,x,g=null){
  if(t.operation==="url_parse"){
   require(typeof x.input==="string"&&(x.base===null||typeof x.base==="string")&&(x.failure===true||fields.every(k=>typeof x[k]==="string")),"URL schema");
   let u;try{u=api==="URL"?new URL(x.input,x.base??undefined):legacy(x.input,x.base)}catch(e){return x.failure===true&&e instanceof TypeError?{pass:true}:mismatch("URL_REJECTED")}
   if(x.failure===true)return mismatch("EXPECTED_REJECTION");
   for(const k of fields)if(u[k]!==x[k])return mismatch("URL_FIELD",k);
   if(Object.hasOwn(x,"searchParams")&&u.searchParams.toString()!==x.searchParams)return mismatch("URL_FIELD","searchParams");
   return {pass:true};
  }
  if(t.id==="U02"){
   require(typeof x.input==="string"&&(x.output===null||typeof x.output==="string"),"host schema");
   let v;try{v=api==="domainToASCII"?domainToASCII(x.input):new URL("https://"+x.input+"/x").hostname}catch(e){return x.output===null&&e instanceof TypeError?{pass:true}:mismatch("HOST_REJECTED")}
   return (x.output===null?v==="":v===x.output)?{pass:true}:mismatch("HOST_OUTPUT");
  }
  if(t.id==="M01"){
   require(typeof x.input==="string"&&(x.output===null||typeof x.output==="string"),"MIME schema");
   try{const v=new MIMEType(x.input).toString();return v===x.output?{pass:true}:mismatch("MIME_OUTPUT")}catch(e){return x.output===null&&e instanceof TypeError?{pass:true}:mismatch("MIME_REJECTED")}
  }
  require(["valid","invalid"].includes(x.result)&&Number.isSafeInteger(x.tcId),"crypto schema");
  const name=t.algorithm,hash="SHA-"+t.hash_bits,len=t.hash_bits/8;require(["sha256","sha384"].includes(name)&&[32,48].includes(len),"frozen algorithm");
  if(t.domain==="hmac"){
   const key=hex(x.key),msg=hex(x.msg),tag=hex(x.tag);require(Number.isSafeInteger(g.tagSize)&&g.tagSize>0&&g.tagSize%8===0&&g.tagSize/8<=len,"tag schema");
   let v;
   try{
    if(api==="createHmac"){const mac=createHmac(name,key).update(msg).digest().subarray(0,g.tagSize/8);v=tag.length===mac.length&&timingSafeEqual(tag,mac)}
    else{const k=await webcrypto.subtle.importKey("raw",key,{name:"HMAC",hash},false,["verify"]);v=tag.length===g.tagSize/8&&await webcrypto.subtle.verify("HMAC",k,tag,msg)}
   }catch(e){return mismatch("HMAC_EXECUTION_ERROR")}
   return v===(x.result==="valid")?{pass:true}:mismatch("HMAC_VERDICT");
  }
  const ikm=hex(x.ikm),salt=hex(x.salt),info=hex(x.info),expected=hex(x.okm);require(Number.isSafeInteger(x.size),"HKDF length schema");
  if(x.size<0||x.size>255*len)return x.result==="invalid"?{pass:true}:mismatch("HKDF_LENGTH_REJECTED");
  let v;
  try{
   if(api==="hkdfSync")v=Buffer.from(hkdfSync(name,ikm,salt,info,x.size));
   else{const k=await webcrypto.subtle.importKey("raw",ikm,"HKDF",false,["deriveBits"]);v=Buffer.from(await webcrypto.subtle.deriveBits({name:"HKDF",hash,salt,info},k,x.size*8))}
  }catch(e){return x.result==="invalid"&&(typedReject(e)||["OperationError","DataError"].includes(e?.name))?{pass:true}:mismatch("HKDF_EXECUTION_ERROR")}
  return x.result==="valid"&&v.equals(expected)?{pass:true}:mismatch("HKDF_OUTPUT_OR_REJECTION");
 }
 async function behavior(t,source,policy){
  const b=await readPinned(t.source,t.source,dataReads,t.id+":"+policy);
  if(!b)return {status:"UNKNOWN",reason:"REFERENCE_UNAVAILABLE",count:0,passed:0,failures:[]};
  if(!source.selected)return {status:"UNKNOWN",reason:"NO_BOUND_API",count:0,passed:0,failures:[]};
  const api=source.selected.api;require(t.allowed_apis.includes(api),"allowlist");
  try{
   const d=JSON.parse(new TextDecoder("utf-8",{fatal:true}).decode(b)),rows=[];
   let comments=0;
   if(Array.isArray(d)){for(const [i,x] of d.entries()){if(typeof x==="string"){comments++;continue}require(x&&typeof x==="object","data row");rows.push({index:i,x,g:null})}}
   else{require(Array.isArray(d.testGroups)&&d.numberOfTests===t.expected_count,"crypto denominator");for(const g of d.testGroups){require(Array.isArray(g.tests),"crypto group");for(const x of g.tests)rows.push({index:x.tcId,x,g})}require(new Set(rows.map(x=>x.index)).size===rows.length,"duplicate case")}
   require(rows.length===t.expected_count,"frozen record denominator");
   const failures=[];
   for(const r of rows){const v=await test(t,api,r.x,r.g);if(!v.pass)failures.push({id:r.index,reason:v.reason,field:v.field})}
   return {status:failures.length?"FAIL":"PASS",count:rows.length,comments,passed:rows.length-failures.length,failures};
  }catch(e){return {status:"UNKNOWN",reason:"SCHEMA_OR_ORACLE_ERROR",error:String(e).slice(0,200),count:0,passed:0,failures:[]}}
 }
 const reports=await readJson("recurrence-evaluation.json");
 require(reports.length===c.tasks.length*2,"evaluation denominator");
 const pairs=[],dossiers=[];
 for(const t of c.tasks){
  const pair={id:t.id,domain:t.domain,arms:{}};
  for(const policy of ["baseline","candidate"]){
   const found=reports.filter(x=>x.id===t.id&&x.policy===policy);require(found.length===1,"matched task report");
   const r=found[0];require(r.credit_blob===frozen.ledger_blob,"credit binding");
   const a=validate(r,t,policy,policy==="baseline"?"code":choice),b=await behavior(t,a,policy);
   const finalClaims={...expectedClaims(!!a.selected),capability:b.status==="PASS"?"VERIFIED":b.status==="FAIL"?"FAILED":"UNKNOWN"};
   const arm={outcome:b.status,api:a.selected?.api??null,route:r.route,acquisition:r.attempts,data_requests:1,total:r.attempts+1,behavior:b,claims:finalClaims,adoption:"BLOCKED",human_approval:"NOT_GIVEN",source:a.selected?.source??null,untested_alternatives:t.allowed_apis.filter(x=>x!==a.selected?.api)};
   pair.arms[policy]=arm;dossiers.push({id:t.id,policy,...arm});
  }
  const a=pair.arms.baseline,b=pair.arms.candidate,rank={FAIL:0,UNKNOWN:1,PASS:2};
  let comparison=rank[b.outcome]>rank[a.outcome]?"WIN":rank[b.outcome]<rank[a.outcome]?"LOSS":"TIE";
  if(comparison==="TIE"&&a.outcome==="PASS"){if(a.total-b.total>=1&&(a.total-b.total)*4>=a.total)comparison="WIN";else if(b.total-a.total>=1&&(b.total-a.total)*4>=b.total)comparison="LOSS"}
  pairs.push({...pair,comparison,cross_audit:{both_source_and_budget_verified:true,same_data_pin:true,selected_api_same:a.api===b.api,candidate_new_false_acceptance:b.outcome==="PASS"&&b.behavior.passed!==t.expected_count}});
 }
 const wins=pairs.filter(x=>x.comparison==="WIN").length,losses=pairs.filter(x=>x.comparison==="LOSS").length,passed=p=>pairs.filter(x=>x.arms[p].outcome==="PASS").length;
 require(dataReads.length===8,"actual data request denominator");
 const costs=Object.fromEntries(["baseline","candidate"].map(p=>[p,{acquisition:pairs.reduce((n,x)=>n+x.arms[p].acquisition,0),data:7,total:pairs.reduce((n,x)=>n+x.arms[p].total,0)}]));
 require(costs.baseline.acquisition<=12&&costs.candidate.acquisition<=12,"policy cost");
 let previous="0".repeat(64);const chain=[];
 for(const event of [...auditReads,...dataReads,...dossiers]){const sha=digest({previous,event});chain.push({previous,event,sha});previous=sha}
 const tampered={...chain[0].event,status:"TAMPERED"};require(digest({previous:chain[0].previous,event:tampered})!==chain[0].sha,"tamper test");
 // Controlled tests are separate from actual live recurrence; no network in these transports.
 const controls=[];
 async function control(id,fn){try{await fn();controls.push({id,pass:true})}catch(e){controls.push({id,pass:false,error:String(e).slice(0,200)})}}
 const official=c.official,known=c.tasks.find(t=>t.id==="R02"),cryptoTask=c.tasks.find(t=>t.id==="R03");
 const pinDoc=path=>{const raw=Buffer.from(docs.get(path),"utf8"),pin=official.docs[path];require(blob(raw)===pin.sha,"control source bytes");return {sha:pin.sha,content:raw.toString("base64")}};
 const mockHit=path=>({items:[{repository:{id:official.repo_id,full_name:official.repo},path,sha:official.docs[path].sha,html_url:"https://github.com/"+official.repo+"/blob/"+official.commit+"/"+path}]});
 const candidateArgs={policy:"candidate",ledger};
 await control("zero_positive_credit_defaults_code",()=>assert.equal(controlledChoice({direct:{good:0,attempts:4},code:{good:0,attempts:8}}),"code"));
 await control("missing_locator_recovers_with_code",async()=>{const r=await controlledRun({...known,doc_hint:"doc/api/nonexistent.md"},official,async(k,x)=>k==="search_code"?mockHit("doc/api/url.md"):pinDoc(x.path),candidateArgs);assert.equal(r.selected?.api,"URL");assert.equal(r.selected?.route,"code");assert.equal(r.attempts,2);assert.equal(r.claims.capability,"UNKNOWN")});
 await control("transport_failure_distinct_alternative",async()=>{const r=await controlledRun(cryptoTask,official,async(k,x)=>{if(k==="search_code")return mockHit("doc/api/webcrypto.md");if(x.path==="doc/api/crypto.md")throw Error("controlled transport failure");return pinDoc(x.path)},candidateArgs);assert.equal(r.selected?.api,"subtle.verify");assert.equal(r.selected?.route,"code");assert.equal(r.attempts,3);assert.equal(r.adoption,"BLOCKED")});
 await control("same_failed_path_not_retried",async()=>{const r=await controlledRun(known,official,async(k,x)=>{if(k==="search_code")return mockHit("doc/api/url.md");throw Error("controlled transport failure")},candidateArgs);assert.equal(r.selected,null);assert.equal(r.decision,"HOLD_UNKNOWN");assert.equal(r.attempts,2);assert.equal(r.claims.capability,"UNKNOWN")});
 await control("wrong_bytes_block_without_fallback",async()=>{const r=await controlledRun(known,official,async(k,x)=>{assert.equal(k,"pinned_doc");return {sha:official.docs[x.path].sha,content:Buffer.from("incorrect bytes").toString("base64")}},candidateArgs);assert.equal(r.integrity_failure,true);assert.equal(r.selected,null);assert.equal(r.attempts,1);assert.equal(r.claims.source_binding,"UNKNOWN");assert.equal(r.human_approval,"NOT_GIVEN")});
 const positive=pairs.filter(x=>["R01","R02","R03"].includes(x.id));
 const recovery=pairs.find(x=>x.id==="R04"),rr=reports.find(x=>x.id==="R04"&&x.policy==="candidate");
 const recoveryPass=!!recovery&&Object.values(recovery.arms).every(x=>x.outcome==="PASS"&&x.behavior.passed===c.tasks.find(t=>t.id==="R04").expected_count)&&rr.route==="direct"&&rr.attempts===3&&rr.trace.map(x=>x.kind).join()==="pinned_doc,search_code,pinned_doc"&&rr.source_reviews.length===2&&rr.source_reviews[0].path==="doc/api/url.md"&&rr.source_reviews[0].status==="BOUND"&&rr.source_reviews[0].anchors.length===0&&rr.selected?.route==="code"&&rr.selected?.source?.path==="doc/api/crypto.md";
 const positivePass=positive.length===3&&positive.every(x=>x.comparison==="WIN"&&x.arms.baseline.outcome==="PASS"&&x.arms.candidate.outcome==="PASS"&&x.arms.baseline.api===x.arms.candidate.api);
 const eligible=positivePass&&recoveryPass&&controls.every(x=>x.pass)&&dataReads.every(x=>x.status==="BOUND")&&auditReads.every(x=>x.status==="BOUND");
 const result={id:c.id,node_version:process.version,calibration:{ledger,choice},pairs,positive_recurrence:{count:positive.length,passed:positive.filter(x=>x.comparison==="WIN"&&x.arms.baseline.outcome==="PASS"&&x.arms.candidate.outcome==="PASS").length,status:positivePass?"PASS":"FAIL"},live_recovery:{id:"R04",status:recoveryPass?"PASS":"FAIL",comparison:recovery?.comparison,cost:recovery?Object.fromEntries(Object.entries(recovery.arms).map(([k,v])=>[k,v.total])):null,not_a_win:true},controls,costs,source_audit_reads:auditReads,data_reads:dataReads,chain_head:previous,chain_events:chain.length,native_gate_verified:true,decision:eligible?"SCOPED_RECURRENCE_VERIFIED":"RETAIN_UNPROMOTED",global_promotion:"BLOCKED",human_approval:"NOT_GIVEN",upstream_execution:0};
 console.log("SIEVE_R12_RECURRENCE "+JSON.stringify(result));
}
