const DEFAULT_POLICY="candidate";

function repoOK(s){return typeof s==="string"&&/^[A-Za-z0-9_.-]+\/[A-Za-z0-9_.-]+$/.test(s)&&s.split("/").every(x=>x!=="."&&x!=="..")}

function pathOK(s){return typeof s==="string"&&s.length>0&&s.length<=512&&s.split("/").every(x=>x!==""&&x!=="."&&x!=="..")&&!/[\x00-\x1f\\?#%]/.test(s)}

function redirectID(s){if(typeof s!=="string"||!/^https:\/\/api\.github\.com\/repositories\/[1-9][0-9]*$/.test(s)||s.trim()!==s)return null;const n=Number(s.split("/").pop());return Number.isSafeInteger(n)&&n>0?n:null}

function decode64(s){
 if(typeof s!=="string")throw Error("missing base64");
 s=s.replace(/[\r\n \t]/g,"");
 if(s.length>2000000||s.length%4!==0||!/^(?:[A-Za-z0-9+/]{4})*(?:[A-Za-z0-9+/]{2}==|[A-Za-z0-9+/]{3}=)?$/.test(s))throw Error("invalid/oversize base64");
 const table="ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/",pad=s.endsWith("==")?2:s.endsWith("=")?1:0,out=new Uint8Array(s.length/4*3-pad);
 let p=0;
 for(let i=0;i<s.length;i+=4){const a=table.indexOf(s[i]),b=table.indexOf(s[i+1]),c=s[i+2]==="="?0:table.indexOf(s[i+2]),d=s[i+3]==="="?0:table.indexOf(s[i+3]);const v=(a<<18)|(b<<12)|(c<<6)|d;if(p<out.length)out[p++]=(v>>>16)&255;if(p<out.length)out[p++]=(v>>>8)&255;if(p<out.length)out[p++]=v&255;}
 return out;
}

function sha1(bytes){
 const n=bytes.length,buf=new Uint8Array(Math.ceil((n+9)/64)*64);buf.set(bytes);buf[n]=128;const bits=n*8;for(let i=0;i<8;i++)buf[buf.length-1-i]=Math.floor(bits/2**(8*i))&255;
 let h0=0x67452301|0,h1=0xefcdab89|0,h2=0x98badcfe|0,h3=0x10325476|0,h4=0xc3d2e1f0|0;const w=new Int32Array(80),rol=(v,k)=>(v<<k)|(v>>>(32-k));
 for(let off=0;off<buf.length;off+=64){for(let i=0;i<16;i++){const j=off+4*i;w[i]=(buf[j]<<24)|(buf[j+1]<<16)|(buf[j+2]<<8)|buf[j+3]}for(let i=16;i<80;i++)w[i]=rol(w[i-3]^w[i-8]^w[i-14]^w[i-16],1);let a=h0,b=h1,c=h2,d=h3,e=h4;for(let i=0;i<80;i++){let f,k;if(i<20){f=(b&c)|(~b&d);k=0x5a827999}else if(i<40){f=b^c^d;k=0x6ed9eba1}else if(i<60){f=(b&c)|(b&d)|(c&d);k=0x8f1bbcdc}else{f=b^c^d;k=0xca62c1d6}const t=(rol(a,5)+f+e+k+w[i])|0;e=d;d=c;c=rol(b,30);b=a;a=t}h0=(h0+a)|0;h1=(h1+b)|0;h2=(h2+c)|0;h3=(h3+d)|0;h4=(h4+e)|0}
 return [h0,h1,h2,h3,h4].map(x=>(x>>>0).toString(16).padStart(8,"0")).join("");
}

function gitBlob(bytes){const h="blob "+bytes.length+"\0",out=new Uint8Array(h.length+bytes.length);for(let i=0;i<h.length;i++)out[i]=h.charCodeAt(i);out.set(bytes,h.length);return sha1(out)}

function validMeta(obj,normalized){
 if(!obj||typeof obj!=="object")return null;
 const id=normalized&&typeof obj.id==="string"&&/^[1-9][0-9]*$/.test(obj.id)?Number(obj.id):obj.id;
 const name=normalized?obj.repository_full_name:obj.full_name;
 if(!Number.isSafeInteger(id)||id<=0||!repoOK(name)|| (normalized?obj.visibility!=="public":obj.private!==false||(obj.visibility!==undefined&&obj.visibility!=="public")))return null;
 return {id,full_name:name,visibility:"public"};
}

function validateTask(t){if(!t||Object.keys(t).sort().join(",")!=="alias,commit,expected_repo_id,id,path"||typeof t.id!=="string"||!/^[A-Za-z0-9_-]{1,80}$/.test(t.id)||!repoOK(t.alias)||!pathOK(t.path)||typeof t.commit!=="string"||! /^[0-9a-f]{40}$/.test(t.commit)||!Number.isSafeInteger(t.expected_repo_id)||t.expected_repo_id<=0)throw Error("invalid task")}

async function review(t,policy,transport){
 validateTask(t);if(!["baseline","candidate"].includes(policy))throw Error("invalid policy");
 const trace=[],seen=new Set();
 async function read(kind,args){const key=JSON.stringify([kind,args]);if(trace.length>=3||seen.has(key))throw Error("pre-call budget violated");seen.add(key);const ev={task:t.id,ordinal:trace.length+1,kind,args,status:"ATTEMPTED"};trace.push(ev);try{const x=await transport(kind,args);ev.status="FETCHED";return {x,ev}}catch(e){ev.status=/NOT_FOUND|404/.test(String(e))?"NOT_FOUND":"UNKNOWN";ev.error=String(e).slice(0,280);return {x:null,ev}}}
 const d={id:t.id,alias:t.alias,path:t.path,commit:t.commit,expected_repo_id:t.expected_repo_id,status:"HOLD_UNKNOWN",decision:"HOLD_UNKNOWN",claims:{capability:"UNKNOWN",licence:"UNKNOWN",security:"UNKNOWN",integration:"UNKNOWN"},adoption:"BLOCKED"};
 function done(reason){return {dossier:{...d,reason},trace}}
 let a=await read("metadata_by_name",{repo:t.alias}),m=validMeta(a.x,false);
 if(m){a.ev.metadata=m;if(m.full_name.toLowerCase()!==t.alias.toLowerCase())return done("DIRECT_NAME_MISMATCH")}
 else if(a.x?.message==="Moved Permanently"){
  const id=redirectID(a.x.url);a.ev.redirect={target:a.x.url,validated_id:id};
  if(policy==="baseline")return done("REDIRECT_UNHANDLED");
  if(id===null)return done("REDIRECT_REJECTED");
  const b=await read("metadata_by_id",{id});m=validMeta(b.x,true);
  if(!m)return done("REDIRECT_METADATA_UNAVAILABLE");b.ev.metadata=m;
  if(m.id!==id)return done("REDIRECT_ID_MISMATCH");
 }else return done("METADATA_UNAVAILABLE");
 d.repo_id=m.id;d.full_name=m.full_name;
 if(policy==="candidate"&&m.id!==t.expected_repo_id)return done("EXPECTED_ID_MISMATCH");
 const s=await read("pinned_file",{repo:m.full_name,path:t.path,commit:t.commit});
 if(!s.x||s.x.encoding!=="base64"||s.x.git_lfs_pointer===true||! /^[0-9a-f]{40}$/.test(s.x.sha||""))return done("PINNED_FILE_UNAVAILABLE");
 let bytes,blob;
 try{bytes=decode64(s.x.content);if(bytes.length>1500000)throw Error("source cap");blob=gitBlob(bytes)}catch(e){s.ev.byte_error=String(e).slice(0,180);return done("INVALID_FILE_BYTES")}
 s.ev.source={provider_blob:s.x.sha,computed_blob:blob,byte_count:bytes.length};
 if(blob!==s.x.sha){d.integrity_failure=true;return done("BLOB_MISMATCH")}
 Object.assign(d,{status:"BOUND",decision:"REVIEW_SOURCE_ONLY",blob_sha:blob,size:bytes.length});
 return done("PINNED_PUBLIC_SOURCE_BYTES_VERIFIED");
}

async function run(tasks,transport,policy=DEFAULT_POLICY){
 if(!Array.isArray(tasks)||tasks.length<1||tasks.length>20||new Set(tasks.map(t=>t.id)).size!==tasks.length)throw Error("invalid task set");
 const rows=await Promise.all(tasks.map(t=>review(t,policy,transport)));
 const trace=rows.flatMap(x=>x.trace);if(trace.length>3*tasks.length)throw Error("run budget");
 return {policy,tasks:rows.map(x=>x.dossier),trace,limit:3*tasks.length,attempts:trace.length,human_approval:"NOT_GIVEN",scope:"bounded connector public provenance review; actual source reads; no third-party execution or adoption"};
}

async function selfTest(){
 const checks=[];const check=(name,pass)=>{checks.push({name,pass:!!pass});if(!pass)throw Error("selftest failed "+name)};
 const t={id:"C",alias:"old/repo",path:"README.md",commit:"a".repeat(40),expected_repo_id:123};
 const meta={id:123,full_name:"old/repo",private:false},moved={message:"Moved Permanently",url:"https://api.github.com/repositories/123"},norm={id:"123",repository_full_name:"new/repo",visibility:"public"},file={content:"aGVsbG8K",encoding:"base64",sha:"ce013625030ba8dba906f756967f9e9ca394464a"};
 const transport=(name,obj,source=file)=>async(kind)=>kind==="metadata_by_name"?name:kind==="metadata_by_id"?obj:source;
 check("sha1 empty",sha1(new Uint8Array())==="da39a3ee5e6b4b0d3255bfef95601890afd80709");
 check("git blob empty",gitBlob(new Uint8Array())==="e69de29bb2d1d6434b8b29ae775ad8c2e48c5391");
 check("git blob hello",gitBlob(decode64(file.content))===file.sha);
 check("unsafe redirects",["http://api.github.com/repositories/123","https://evil.example/repositories/123","https://api.github.com:443/repositories/123","https://x@api.github.com/repositories/123","https://api.github.com/repositories/123?x=1","https://api.github.com/repositories/123#x","https://api.github.com/repositories/123\n","https://api.github.com/repos/old/repo"].every(s=>redirectID(s)===null));
 check("safe numeric redirect",redirectID(moved.url)===123);
 let b=await review(t,"baseline",transport(moved,norm)),n=await review(t,"candidate",transport(moved,norm));check("old no-follow vs bounded resolution",b.dossier.reason==="REDIRECT_UNHANDLED"&&b.trace.length===1&&n.dossier.status==="BOUND"&&n.trace.length===3);
 n=await review(t,"candidate",transport({...meta,id:456},norm));check("wrong stable ID blocked before file",n.dossier.reason==="EXPECTED_ID_MISMATCH"&&n.trace.length===1&&!n.dossier.blob_sha);
 b=await review(t,"baseline",transport({...meta,id:456},norm));check("reproduced unguarded wrong identity",b.dossier.status==="BOUND"&&b.dossier.repo_id===456);
 n=await review(t,"candidate",transport(moved,{...norm,id:"456"}));check("redirect identity mismatch",n.dossier.reason==="REDIRECT_ID_MISMATCH"&&n.trace.length===2);
 n=await review(t,"candidate",transport({...moved,url:"https://evil.example/repositories/123"},norm));check("offhost not called",n.trace.length===1&&n.dossier.reason==="REDIRECT_REJECTED");
 n=await review(t,"candidate",transport(meta,norm,{...file,sha:"0".repeat(40)}));check("blob mismatch",n.dossier.integrity_failure===true&&n.dossier.status==="HOLD_UNKNOWN");
 n=await review(t,"candidate",async(kind)=>{if(kind==="metadata_by_name")return meta;throw Error("404 NOT_FOUND")});check("missing file remains unknown",n.dossier.status==="HOLD_UNKNOWN"&&n.trace[1].status==="NOT_FOUND");
 n=await review(t,"candidate",transport(meta,norm));check("normal direct unchanged and claims blocked",n.dossier.status==="BOUND"&&n.trace.length===2&&Object.values(n.dossier.claims).every(x=>x==="UNKNOWN")&&n.dossier.adoption==="BLOCKED");
 n=await review(t,"candidate",transport({...meta,private:true},norm));check("private metadata rejected",n.trace.length===1&&n.dossier.status==="HOLD_UNKNOWN");
 let bad=false;try{validateTask({...t,path:"../secret"})}catch(e){bad=true}check("unsafe task path rejected",bad);
 return checks;
}

export {DEFAULT_POLICY,review,run,selfTest,gitBlob};
