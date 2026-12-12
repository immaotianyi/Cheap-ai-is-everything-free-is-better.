// Independent behavior oracle for fixed external data, no third-party code execution.
import assert from "node:assert/strict";
import {createHash} from "node:crypto";
import {readFile} from "node:fs/promises";
import {spawnSync} from "node:child_process";
import {isDeepStrictEqual} from "node:util";
import {applyPatch,canonicalize,BehaviorReject,codes} from "../../sieve_live/behavior_r11.mjs";
const here=new URL("./",import.meta.url);
const root=new URL("../../",import.meta.url);
const contract=JSON.parse(await readFile(new URL("pilot-contract.json",here),"utf8"));
function require(ok,msg){if(!ok)throw Error(msg)}
const blob=b=>createHash("sha1").update("blob "+b.length+"\0").update(b).digest("hex");
const sha=b=>createHash("sha256").update(b).digest("hex");
function json(b){return JSON.parse(new TextDecoder("utf-8",{fatal:true}).decode(b))}
const stable=(a,b)=>isDeepStrictEqual(JSON.parse(JSON.stringify(a)),JSON.parse(JSON.stringify(b)));
const attemptLog=[];
async function readData(source,file){
 const e={repo:source.repo,commit:source.commit,path:file.path,expected_blob:file.sha,ordinal:attemptLog.length+1,status:"ATTEMPTED"};
 attemptLog.push(e);
 try{
  require(/^[a-f0-9]{40}$/.test(source.commit)&&/^[a-f0-9]{40}$/.test(file.sha),"invalid pin");
  const url="https://raw.githubusercontent.com/"+source.repo+"/"+source.commit+"/"+file.path;
  const res=await fetch(url,{redirect:"error",signal:AbortSignal.timeout(20000)});
  require(res.ok&&res.body,"data unavailable "+res.status);
  const reader=res.body.getReader(),parts=[];let size=0;
  while(true){const r=await reader.read();if(r.done)break;size+=r.value.length;if(size>100000){await reader.cancel();throw Error("data size bound")}parts.push(Buffer.from(r.value))}
  const data=Buffer.concat(parts);
  e.actual_blob=blob(data);e.size=data.length;require(e.actual_blob===file.sha,"pinned data hash mismatch");
  e.status="BOUND";return data;
 }catch(err){e.status="UNKNOWN";e.error=String(err).slice(0,250);return null}
}
function gradePatch(test,impl=applyPatch){
 const before=JSON.stringify(test.doc),pBefore=JSON.stringify(test.patch);
 let value,err=null;
 try{value=impl(test.doc,test.patch)}catch(e){err=e}
 const immutable=JSON.stringify(test.doc)===before&&JSON.stringify(test.patch)===pBefore;
 const negative=Object.hasOwn(test,"error");
 let ok=false;
 if(negative)ok=err instanceof BehaviorReject&&codes.has(err.code)&&err.code!=="RESOURCE_LIMIT"&&err.code!=="JSON_DOMAIN"&&(err.operation===null||Number.isSafeInteger(err.operation)&&err.operation>=0&&err.operation<test.patch.length);
 else if(!err){try{ok=stable(value,test.expected)}catch{}}
 return {pass:ok&&immutable,immutable,negative,error_code:err instanceof BehaviorReject?err.code:null,unexpected_error:err&&!(err instanceof BehaviorReject)?String(err).slice(0,180):null,reason:!immutable?"MUTATED_INPUT":!ok?"OUTCOME_MISMATCH":null};
}
function mustReject(fn,code){assert.throws(fn,e=>e instanceof BehaviorReject&&e.code===code)}
function controls(){
 const results=[];const run=(id,fn)=>{try{fn();results.push({id,pass:true})}catch(e){results.push({id,pass:false,error:String(e).slice(0,200)})}};
 run("pointer_escape_order",()=>assert.deepEqual(applyPatch({"~1":1,"/":2},[{op:"replace",path:"/~01",value:3}]),{"~1":3,"/":2}));
 run("bad_pointer_escape",()=>mustReject(()=>applyPatch({},[{op:"add",path:"/~2",value:1}]),"POINTER_SYNTAX"));
 run("missing_parent",()=>mustReject(()=>applyPatch({},[{op:"add",path:"/x/y",value:1}]),"MISSING_TARGET"));
 run("test_strict_type",()=>mustReject(()=>applyPatch({a:1},[{op:"test",path:"/a",value:true}]),"TEST_FAILED"));
 run("test_key_order",()=>assert.deepEqual(applyPatch({a:{x:1,y:2}},[{op:"test",path:"/a",value:{y:2,x:1}}]),{a:{x:1,y:2}}));
 run("move_descendant",()=>mustReject(()=>applyPatch({a:{}},[{op:"move",from:"/a",path:"/a/b"}]),"MOVE_DESCENDANT"));
 run("leading_zero",()=>mustReject(()=>applyPatch([1,2],[{op:"remove",path:"/01"}]),"ARRAY_INDEX"));
 run("array_replace_not_insert",()=>assert.deepEqual(applyPatch([1,2],[{op:"replace",path:"/0",value:3}]),[3,2]));
 run("copy_no_alias",()=>assert.deepEqual(applyPatch({a:{x:1}},[{op:"copy",from:"/a",path:"/b"},{op:"replace",path:"/b/x",value:2}]),{a:{x:1},b:{x:2}}));
 run("failed_patch_atomic",()=>{const a={x:1},p=[{op:"add",path:"/y",value:2},{op:"test",path:"/x",value:2}];mustReject(()=>applyPatch(a,p),"TEST_FAILED");assert.deepEqual(a,{x:1});assert.deepEqual(p,[{op:"add",path:"/y",value:2},{op:"test",path:"/x",value:2}])});
 run("prototype_safe_own_data",()=>{const a=applyPatch({},[{op:"add",path:"/__proto__",value:{sieve_probe:true}},{op:"add",path:"/__proto__/own",value:1}]);assert.equal(Object.hasOwn(a,"__proto__"),true);assert.equal(a.__proto__.own,1);assert.equal(Object.prototype.sieve_probe,undefined);assert.equal(Object.getPrototypeOf(a),Object.prototype)});
 run("inherited_path_rejected",()=>mustReject(()=>applyPatch({},[{op:"add",path:"/constructor/prototype/sieve_probe",value:true}]),"MISSING_TARGET"));
 run("root_remove_rejected",()=>mustReject(()=>applyPatch({},[{op:"remove",path:""}]),"ROOT_REMOVE"));
 run("root_replace",()=>assert.deepEqual(applyPatch({a:1},[{op:"replace",path:"",value:[1]}]),[1]));
 run("patch_invalid_op",()=>mustReject(()=>applyPatch({},[{op:"nonsense",path:""}]),"PATCH_SCHEMA"));
 run("resource_limit",()=>mustReject(()=>applyPatch({},Array.from({length:10001},()=>({op:"add",path:"/x",value:0}))),"RESOURCE_LIMIT"));
 run("jcs_key_order",()=>assert.equal(canonicalize({"2":2,"10":10,"z":0,"a":1}),'{"10":10,"2":2,"a":1,"z":0}'));
 run("jcs_permutation",()=>assert.equal(canonicalize({a:[1,2],b:{z:1,a:2}}),canonicalize({b:{a:2,z:1},a:[1,2]})));
 run("jcs_array_order",()=>assert.notEqual(canonicalize([1,2]),canonicalize([2,1])));
 run("jcs_surrogate_value",()=>mustReject(()=>canonicalize("\ud800"),"JCS_UNICODE"));
 run("jcs_surrogate_key",()=>mustReject(()=>canonicalize({["\udc00"]:1}),"JCS_UNICODE"));
 run("jcs_nonfinite",()=>mustReject(()=>canonicalize({x:Infinity}),"JSON_DOMAIN"));
 run("jcs_no_accessors",()=>{let called=false;const a={get x(){called=true;return 1}};mustReject(()=>canonicalize(a),"JSON_DOMAIN");assert.equal(called,false)});
 run("grader_rejects_crash",()=>assert.equal(gradePatch({doc:{},patch:[{op:"test",path:"/x",value:1}],error:"missing"},()=>{throw Error("crash")}).pass,false));
 run("grader_rejects_wrong_success",()=>assert.equal(gradePatch({doc:{},patch:[{op:"add",path:"/x",value:1}],expected:{x:1}},()=>({})).pass,false));
 run("grader_rejects_mutation",()=>assert.equal(gradePatch({doc:{},patch:[{op:"add",path:"/x",value:1}],expected:{x:1}},d=>{d.x=1;return d}).pass,false));
 run("grader_rejects_negative_success",()=>assert.equal(gradePatch({doc:{},patch:[],error:"negative"},()=>({})).pass,false));
 return results;
}
async function patchSuite(src,file){
 const data=await readData(src,file);if(!data)return {path:file.path,status:"BLOCKED_DATA"};
 const cases=json(data);require(Array.isArray(cases),"invalid suite schema");
 const results=[];let disabled=0,invalid=0;
 for(const [index,t] of cases.entries()){
  if(t?.disabled===true){disabled++;continue}
  if(!t||typeof t!=="object"||!Object.hasOwn(t,"doc")||!Array.isArray(t.patch)||Object.hasOwn(t,"expected")===(typeof t.error==="string"&&t.error.length>0)){invalid++;results.push({index,pass:false,reason:"AMBIGUOUS_REFERENCE"});continue}
  results.push({index,...gradePatch(t)});
 }
 const frozen=file.role==="development"?{total:17,disabled:1,enabled:16}:{total:95,disabled:3,enabled:92};
 require(cases.length===frozen.total&&disabled===frozen.disabled&&results.length===frozen.enabled&&invalid===0,"frozen patch denominator");
 return {path:file.path,role:file.role,status:results.every(x=>x.pass)?"PASS":"FAIL",total:cases.length,disabled,invalid,enabled:results.length,positive:results.filter(x=>!x.negative).length,negative:results.filter(x=>x.negative).length,passed:results.filter(x=>x.pass).length,failed:results.filter(x=>!x.pass),records:results};
}
function oldBytes(data){
 const child=spawnSync("python3",["-B","-c","import json,sys; from desf import core; sys.stdout.buffer.write(core.canonical(json.load(sys.stdin)))"],{cwd:new URL(".",root),env:{...process.env,PYTHONPATH:"desf-preprod"},input:data,maxBuffer:100000,timeout:10000});
 return child.status===0?{status:"EXECUTED",bytes:child.stdout}:{status:"UNKNOWN",error:String(child.stderr??child.error??"python failure").slice(0,180)};
}
async function jcsSuite(src){
 const results=[];
 for(const pair of src.vectors){
  const a=await readData(src,pair.input),b=await readData(src,pair.output);
  if(!a||!b){results.push({name:pair.name,status:"BLOCKED_DATA"});continue}
  let r={name:pair.name,status:"FAIL",expected_sha256:sha(b)};
  try{
   const parsed=json(a),before=JSON.stringify(parsed),actual=Buffer.from(canonicalize(parsed),"utf8");
   r.actual_sha256=sha(actual);r.exact_bytes=actual.equals(b);r.idempotent=canonicalize(json(actual))===actual.toString("utf8");r.immutable=before===JSON.stringify(parsed);
   r.status=r.exact_bytes&&r.idempotent&&r.immutable?"PASS":"FAIL";
  }catch(e){r.error=String(e).slice(0,180)}
  const old=oldBytes(a);r.old_desf={status:old.status,exact_bytes:old.status==="EXECUTED"?old.bytes.equals(b):null,sha256:old.status==="EXECUTED"?sha(old.bytes):null,error:old.error};
  results.push(r);
 }
 return {status:results.every(x=>x.status==="PASS")?"PASS":results.some(x=>x.status==="BLOCKED_DATA")?"BLOCKED_DATA":"FAIL",count:results.length,passed:results.filter(x=>x.status==="PASS").length,old_desf_exact:results.filter(x=>x.old_desf?.exact_bytes===true).length,results};
}
const control=controls();
if(process.argv.includes("--controls-only")){console.log("R11_CONTROLS "+JSON.stringify(control));if(control.some(x=>!x.pass))process.exitCode=1}
else{
 const expected=JSON.parse(await readFile(new URL("schedule.json",here),"utf8"));
 for(const [path,wanted] of Object.entries(expected.blobs)){const b=await readFile(new URL(path,root));require(blob(b)===wanted,"frozen blob mismatch "+path)}
 const patch=contract.families.find(x=>x.id==="PATCH").external,jcs=contract.families.find(x=>x.id==="JCS").external;
 const suites=[];for(const f of patch.files)suites.push(await patchSuite(patch,f));
 const canonical=await jcsSuite(jcs);
 const result={id:contract.id,controls:control,patch:suites,jcs:canonical,data_attempts:attemptLog.length,data_trace:attemptLog,qualification:control.every(x=>x.pass)&&suites.every(x=>x.status==="PASS")&&canonical.status==="PASS"&&attemptLog.length===14?"QUALIFIED_SCOPED_BEHAVIOR":"NOT_QUALIFIED",global_promotion:"BLOCKED",upstream_execution:0,adoption:"BLOCKED",human_approval:"NOT_GIVEN"};
 console.log("SIEVE_R11_BEHAVIOR "+JSON.stringify(result));
}
