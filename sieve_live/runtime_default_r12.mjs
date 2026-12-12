// Scope-limited executable default, not a replacement for the global Champion.
import {runTask,chooseRoute} from "./runtime_research_r12.mjs";
import {gitBlob} from "./connector_review.mjs";
import {readFile} from "node:fs/promises";
import {pathToFileURL} from "node:url";
function freeze(x){if(x&&typeof x==="object"&&!Object.isFrozen(x)){for(const v of Object.values(x))freeze(v);Object.freeze(x)}return x}
const OFFICIAL=freeze({"repo":"nodejs/node","repo_id":27193779,"release":"v22.11.0","commit":"4e0f2773ff9465148a654dd0a2c1668104c20fec","docs":{"doc/api/url.md":{"sha":"475bae16be1d2d0e9825e39263c355b87fef1756","size":57474},"doc/api/util.md":{"sha":"309428eebdec514c75d02e1be5c88c959decc8fb","size":103258},"doc/api/crypto.md":{"sha":"eafee87cd532de20409fbf9df46ce4fa190650bb","size":197047},"doc/api/webcrypto.md":{"sha":"18d17aab78a084dc3191576fbec059db8bb7f026","size":47279}}});
const CREDIT=freeze({"direct":{"good":4,"unknown":0,"attempts":4},"code":{"good":4,"unknown":0,"attempts":8}});
const PROOF=freeze({"contract_blob":"58610262bc6e40c5176fc4a82b463adb6353004e","credit_blob":"86ec0af9786cb2123be5b564a934810d05868dc4","competition_blob":"803820f101c30ffab9af591186a7ea000118c8e2","recurrence_blob":"ac8fc41e0676aa462f553e8f83d6ab90112346ac","policy_blob":"0634a1e675b9d0d176965d2279744f4e3b185be5","provenance_blob":"29d85f354915fb997e3ad546f0bb68f02b459e51","competition_run":49011063212,"recurrence_run":49011734598,"scope":"known-official-runtime-document","status":"SCOPED_DEFAULT_PENDING_INTEGRATION"});

const unknown=()=>({source_binding:"UNKNOWN",declared_interface:"UNKNOWN",capability:"UNKNOWN",licence:"UNKNOWN",security:"UNKNOWN",integration:"UNKNOWN"});
function hold(t,reason){return {id:typeof t?.id==="string"?t.id:null,scope:PROOF.scope,default_policy:"NOT_APPLICABLE",decision:"HOLD_UNKNOWN",reason,attempts:0,trace:[],source_reviews:[],selected:null,claims:unknown(),adoption:"BLOCKED",human_approval:"NOT_GIVEN"}}
function valid(t){return !!t&&typeof t==="object"&&t.split==="evaluation"&&typeof t.id==="string"&&/^[A-Za-z0-9_-]{1,80}$/.test(t.id)&&Array.isArray(t.allowed_apis)&&t.allowed_apis.length>0&&t.allowed_apis.length<=4&&new Set(t.allowed_apis).size===t.allowed_apis.length&&t.allowed_apis.every(x=>typeof x==="string"&&/^[A-Za-z][A-Za-z0-9_.]{0,63}$/.test(x))}
async function runDefault(t,transport=nativeTransport){
 if(t?.context!==PROOF.scope)return hold(t,"UNSUPPORTED_CONTEXT");
 if(!valid(t))return hold(t,"INVALID_TASK");
 const known=typeof t.doc_hint==="string"&&Object.hasOwn(OFFICIAL.docs,t.doc_hint);
 const normalized={...t,doc_hint:known?t.doc_hint:null};
 const policy=known&&chooseRoute(CREDIT)==="direct"?"candidate":"baseline";
 const r=await runTask(normalized,OFFICIAL,transport,{policy,ledger:known?CREDIT:null});
 return {...r,scope:PROOF.scope,default_policy:policy==="candidate"?"VERIFIED_KNOWN_LOCATOR_DIRECT_FIRST":"SEARCH_FIRST_NO_KNOWN_LOCATOR",proof:PROOF};
}
async function bounded(url,limit){
 const res=await fetch(url,{redirect:"error",signal:AbortSignal.timeout(20000),headers:{"User-Agent":"SIEVE-scoped-runtime-review","Accept":"application/vnd.github+json"}});
 if(!res.ok||!res.body)throw Error("HTTP "+res.status);
 const reader=res.body.getReader(),parts=[];let size=0;
 while(true){const x=await reader.read();if(x.done)break;size+=x.value.length;if(size>limit){await reader.cancel();throw Error("response size limit")}parts.push(Buffer.from(x.value))}
 return Buffer.concat(parts);
}
async function nativeTransport(kind,args){
 if(kind==="pinned_doc"){
  if(args.repo!==OFFICIAL.repo||args.commit!==OFFICIAL.commit||!Object.hasOwn(OFFICIAL.docs,args.path))throw Error("unapproved source");
  const b=await bounded("https://raw.githubusercontent.com/"+OFFICIAL.repo+"/"+OFFICIAL.commit+"/"+args.path,400000);
  return {sha:gitBlob(new Uint8Array(b)),content:b.toString("base64")};
 }
 if(kind==="search_code"){
  if(args.per_page!==8||typeof args.query!=="string"||!/^repo:nodejs\/node path:doc\/api "[A-Za-z][A-Za-z0-9_.]{0,63}"$/.test(args.query))throw Error("unapproved query");
  return JSON.parse((await bounded("https://api.github.com/search/code?q="+encodeURIComponent(args.query)+"&per_page=8",400000)).toString("utf8"));
 }
 throw Error("unapproved transport kind");
}
if(process.argv[1]&&import.meta.url===pathToFileURL(process.argv[1]).href){
 if(process.argv.length!==4||process.argv[2]!=="--task")throw Error("usage: node sieve_live/runtime_default_r12.mjs --task task.json");
 const t=JSON.parse(await readFile(process.argv[3],"utf8"));
 console.log(JSON.stringify(await runDefault(t),null,2));
}
export {runDefault,nativeTransport,OFFICIAL,CREDIT,PROOF};
