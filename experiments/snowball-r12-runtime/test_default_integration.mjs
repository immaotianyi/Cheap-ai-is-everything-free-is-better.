// Verify exact qualified evidence, exercise executable default, preserve UNKNOWN for untested capability.
import assert from "node:assert/strict";
import {readFile} from "node:fs/promises";
import {createHash} from "node:crypto";
import {runDefault,nativeTransport,OFFICIAL,CREDIT,PROOF} from "../../sieve_live/runtime_default_r12.mjs";
const root=new URL("../../",import.meta.url),dir="experiments/snowball-r12-runtime/";
const blob=b=>createHash("sha1").update("blob "+b.length+"\0").update(b).digest("hex");
const read=async(path,wanted)=>{const b=await readFile(new URL(path,root));assert.equal(blob(b),wanted);return JSON.parse(b.toString("utf8"))};
const c=await read(dir+"contract.json",PROOF.contract_blob),credit=await read(dir+"credit-ledger.json",PROOF.credit_blob),p=await read(dir+"recorded-results.json",PROOF.competition_blob),r=await read(dir+"recurrence-results.json",PROOF.recurrence_blob);
assert.equal(blob(await readFile(new URL("sieve_live/runtime_research_r12.mjs",root))),PROOF.policy_blob);
assert.equal(blob(await readFile(new URL("sieve_live/connector_review.mjs",root))),PROOF.provenance_blob);
assert.deepEqual(OFFICIAL,c.official);assert.deepEqual(CREDIT,credit.ledger);assert.equal(credit.choice,"direct");
assert.equal(p.wins,7);assert.equal(p.losses,0);assert.equal(p.candidate_pass,7);assert.equal(p.decision,"SCOPED_ELIGIBLE_PENDING_RECURRENCE");
assert.equal(r.raw_native_result.decision,"SCOPED_RECURRENCE_VERIFIED");assert.equal(r.raw_native_result.positive_recurrence.passed,3);assert.equal(r.raw_native_result.live_recovery.status,"PASS");assert.equal(r.raw_native_result.controls.length,5);assert.ok(r.raw_native_result.controls.every(x=>x.pass));
for(const policy of ["baseline","candidate"]){const actual=r.raw_native_result.data_reads.filter(x=>x.tag.endsWith(":"+policy)).length,a=r.independent_accounting.corrected_costs[policy];assert.equal(actual,4);assert.equal(a.data,actual);assert.equal(a.total,a.acquisition+actual);assert.equal(a.total,r.raw_native_result.pairs.reduce((n,x)=>n+x.arms[policy].total,0));}
const checks=[],live=[],cache=new Map();
async function check(id,fn){try{await fn();checks.push({id,pass:true})}catch(e){checks.push({id,pass:false,error:String(e).slice(0,200)})}}
const task=(id,api,doc_hint)=>({id,split:"evaluation",context:PROOF.scope,allowed_apis:[api],doc_hint});
const bound=async(k,args)=>{const r=await nativeTransport(k,args);if(k==="pinned_doc")cache.set(args.path,r);return r};
for(const t of [task("D01","createHmac","doc/api/crypto.md"),task("D02","URL.canParse","doc/api/url.md")]){
 await check("live_default_"+t.id,async()=>{
  const v=await runDefault(t,bound);live.push(v);assert.equal(v.default_policy,"VERIFIED_KNOWN_LOCATOR_DIRECT_FIRST");assert.equal(v.route,"direct");assert.equal(v.attempts,1);assert.equal(v.selected?.api,t.allowed_apis[0]);assert.equal(v.selected?.source.path,t.doc_hint);assert.equal(v.claims.source_binding,"VERIFIED");assert.equal(v.claims.capability,"UNKNOWN");assert.equal(v.adoption,"BLOCKED");
 });
}
const mockHit=path=>({items:[{repository:{id:OFFICIAL.repo_id,full_name:OFFICIAL.repo},path,sha:OFFICIAL.docs[path].sha,html_url:"https://github.com/"+OFFICIAL.repo+"/blob/"+OFFICIAL.commit+"/"+path}]});
const mock=async(k,x)=>k==="search_code"?mockHit("doc/api/url.md"):cache.get(x.path);
await check("unsupported_scope_zero_requests",async()=>{let n=0;const v=await runDefault({...task("D03","URL","doc/api/url.md"),context:"general-research"},async()=>{n++;throw Error("must not run")});assert.equal(n,0);assert.equal(v.decision,"HOLD_UNKNOWN");assert.equal(v.reason,"UNSUPPORTED_CONTEXT")});
await check("invalid_task_zero_requests",async()=>{const v=await runDefault(task("D04",'URL" repo:evil/r',"doc/api/url.md"),async()=>{throw Error("must not run")});assert.equal(v.attempts,0);assert.equal(v.reason,"INVALID_TASK")});
await check("unknown_locator_uses_search_first",async()=>{const v=await runDefault(task("D05","URL","doc/api/not-found.md"),mock);assert.equal(v.route,"code");assert.equal(v.default_policy,"SEARCH_FIRST_NO_KNOWN_LOCATOR");assert.equal(v.selected?.api,"URL");assert.equal(v.attempts,2)});
await check("wrong_known_locator_recovers",async()=>{const v=await runDefault(task("D06","URL.canParse","doc/api/crypto.md"),mock);assert.equal(v.route,"direct");assert.equal(v.selected?.api,"URL.canParse");assert.equal(v.selected?.route,"code");assert.equal(v.attempts,3);assert.equal(v.claims.capability,"UNKNOWN")});
await check("mismatched_bytes_fail_closed",async()=>{const v=await runDefault(task("D07","URL","doc/api/url.md"),async()=>({sha:OFFICIAL.docs["doc/api/url.md"].sha,content:Buffer.from("wrong").toString("base64")}));assert.equal(v.attempts,1);assert.equal(v.integrity_failure,true);assert.equal(v.selected,null);assert.equal(v.decision,"HOLD_UNKNOWN")});
const result={id:"R12-DEFAULT-INTEGRATION-01",checks,live,live_attempts:live.reduce((n,x)=>n+x.attempts,0),prior_accounting_verified:true,proof:PROOF,node_version:process.version,decision:checks.length===7&&checks.every(x=>x.pass)?"SCOPED_DEFAULT_INTEGRATION_VERIFIED":"BLOCKED_DEFAULT",global_promotion:"BLOCKED",human_approval:"NOT_GIVEN"};
console.log("SIEVE_R12_DEFAULT "+JSON.stringify(result));if(result.decision!=="SCOPED_DEFAULT_INTEGRATION_VERIFIED")process.exitCode=1;
