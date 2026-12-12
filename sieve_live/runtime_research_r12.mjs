// Self-authored bounded official runtime research policy.
import {gitBlob} from "./connector_review.mjs";
function require(ok,msg){if(!ok)throw Error(msg)}
function decode(s){
 if(typeof s!=="string")throw Error("missing bytes");s=s.replace(/[\r\n \t]/g,"");
 if(s.length>700000||s.length%4!==0||!/^(?:[A-Za-z0-9+/]{4})*(?:[A-Za-z0-9+/]{2}==|[A-Za-z0-9+/]{3}=)?$/.test(s))throw Error("invalid base64");
 const chars="ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/",out=new Uint8Array(s.length/4*3-(s.endsWith("==")?2:s.endsWith("=")?1:0));let i=0;
 for(let j=0;j<s.length;j+=4){const v=(chars.indexOf(s[j])<<18)|(chars.indexOf(s[j+1])<<12)|((s[j+2]==="="?0:chars.indexOf(s[j+2]))<<6)|(s[j+3]==="="?0:chars.indexOf(s[j+3]));for(let k=2;k>=0;k--)if(i<out.length)out[i++]=(v>>>(8*k))&255;}
 return out;
}
function anchor(text,symbol){
 const escaped=symbol.replace(/[.*+?^$()|[\]{}\\]/g,"\\$&");
 const rx=new RegExp("(^|[^A-Za-z0-9_])"+escaped+"([^A-Za-z0-9_]|$)");
 const lines=text.split("\n");
 for(let i=0;i<lines.length;i++)if(/^#{2,6} /.test(lines[i])&&rx.test(lines[i]))return {symbol,line:i+1,heading:lines[i]};
 return null;
}
function chooseRoute(ledger){
 const d=ledger?.direct,c=ledger?.code;
 return d&&c&&d.good>0&&d.attempts>0&&c.attempts>0&&d.good/d.attempts>c.good/c.attempts?"direct":"code";
}
function claims(source=false){return {source_binding:source?"VERIFIED":"UNKNOWN",declared_interface:source?"VERIFIED":"UNKNOWN",capability:"UNKNOWN",licence:"UNKNOWN",security:"UNKNOWN",integration:"UNKNOWN"}}
async function runTask(t,official,transport,{policy="baseline",ledger=null,calibrationRoute=null}={}){
 require(["baseline","candidate"].includes(policy)&&["evaluation","calibration"].includes(t.split),"invalid task");
 const cal=t.split==="calibration";require(cal?["direct","code"].includes(calibrationRoute):calibrationRoute===null,"calibration route");
 const first=cal?calibrationRoute:policy==="baseline"?"code":chooseRoute(ledger),trace=[],attempted=new Set(),source_reviews=[];
 let selected=null,integrity_failure=false;
 async function request(kind,args){
  const key=JSON.stringify([kind,args]);if(attempted.has(key)||trace.length>=(cal?2:3))return null;
  attempted.add(key);const e={ordinal:trace.length+1,kind,args,status:"ATTEMPTED"};trace.push(e);
  try{const value=await transport(kind,args);e.status="FETCHED";return {value,e}}catch(err){e.status="UNKNOWN";e.error=String(err).slice(0,300);return null}
 }
 async function review(path,route){
  const pin=official.docs[path];if(!pin)return;
  const r=await request("pinned_doc",{repo:official.repo,path,commit:official.commit});if(!r)return;
  const d={path,route,commit:official.commit,expected_blob:pin.sha,status:"UNKNOWN",anchors:[]};source_reviews.push(d);
  try{
   const raw=decode(r.value.content),hash=gitBlob(raw);
   if(r.value.sha!==pin.sha||hash!==pin.sha||raw.length!==pin.size){integrity_failure=true;d.reason="BLOB_MISMATCH";return}
   const text=decodeURIComponent(Array.from(raw,b=>"%"+b.toString(16).padStart(2,"0")).join(""));
   d.status="BOUND";d.blob_sha=hash;d.size=raw.length;d.anchors=t.allowed_apis.map(x=>anchor(text,x)).filter(Boolean);
   r.e.proof={path,blob_sha:hash,size:raw.length,anchors:d.anchors};
   if(d.anchors.length&&!selected)selected={api:d.anchors[0].symbol,source:{repo:official.repo,repo_id:official.repo_id,commit:official.commit,path,blob_sha:hash,line:d.anchors[0].line,heading:d.anchors[0].heading},route};
  }catch(err){d.reason=String(err).slice(0,200)}
 }
 async function code(){
  const args={query:"repo:"+official.repo+" path:doc/api "+'"'+t.allowed_apis[0]+'"',per_page:8},r=await request("search_code",args);if(!r)return;
  const hits=Array.isArray(r.value?.items)?r.value.items.slice(0,8):[];
  const rows=hits.map((x,i)=>({rank:i+1,repo_id:x.repository?.id??null,repo:x.repository?.full_name??null,path:x.path??null,sha:x.sha??null,url:x.html_url??null}));
  r.e.results=rows;r.e.total_count=r.value?.total_count??null;r.e.incomplete=r.value?.incomplete_results??null;
  const hit=rows.find(x=>x.repo_id===official.repo_id&&x.repo===official.repo&&Object.hasOwn(official.docs,x.path)&&/^[a-f0-9]{40}$/.test(x.sha||"")&&typeof x.url==="string"&&x.url.startsWith("https://github.com/"+official.repo+"/blob/")&&/^[a-f0-9]{40}$/.test(x.url.slice(("https://github.com/"+official.repo+"/blob/").length).split("/")[0]));
  if(hit){r.e.chosen_hit=hit;await review(hit.path,"code")}
 }
 const direct=()=>review(t.doc_hint,"direct");
 if(first==="direct")await direct();else await code();
 if(!cal&&!selected&&!integrity_failure){if(first==="direct")await code();else await direct()}
 if(integrity_failure)selected=null;
 return {id:t.id,split:t.split,context:t.context,policy,route:first,attempts:trace.length,limit:cal?2:3,trace,source_reviews,selected,claims:claims(!!selected),decision:selected?"PENDING_INDEPENDENT_BEHAVIOR":"HOLD_UNKNOWN",integrity_failure,adoption:"BLOCKED",human_approval:"NOT_GIVEN"};
}
export {runTask,anchor,chooseRoute};
