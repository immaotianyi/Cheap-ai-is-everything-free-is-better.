// Self-authored isolated parsed-JSON behavior pilot. Not wired to DESF records.
// Semantics: RFC 6901 sections 3-4; RFC 6902 sections 4-5;
// RFC 8785 sections 3.1-3.2.4. No external implementation copied.
const own=(v,k)=>Object.hasOwn(v,k);
const isObj=v=>v!==null&&typeof v==="object"&&!Array.isArray(v);
const codes=new Set(["JSON_DOMAIN","RESOURCE_LIMIT","PATCH_SCHEMA","POINTER_SYNTAX","MISSING_TARGET","ARRAY_INDEX","ROOT_REMOVE","MOVE_DESCENDANT","TEST_FAILED","JCS_UNICODE"]);
class BehaviorReject extends Error {
 constructor(code,operation=null){super(code);this.name="BehaviorReject";this.code=code;this.operation=operation}
}
const reject=code=>{throw new BehaviorReject(code)};
function budget(){return {visits:0,chars:0}}
function visit(b,depth){if(depth>128||++b.visits>1000000)reject("RESOURCE_LIMIT")}
function chars(b,n){b.chars+=n;if(b.chars>4000000)reject("RESOURCE_LIMIT")}
function member(v,k){
 const d=Object.getOwnPropertyDescriptor(v,k);
 if(!d||!own(d,"value")||!d.enumerable)reject("JSON_DOMAIN");
 return d.value;
}
function dataObject(v){
 if(!isObj(v)||![Object.prototype,null].includes(Object.getPrototypeOf(v)))reject("JSON_DOMAIN");
 if(Reflect.ownKeys(v).length!==Object.keys(v).length)reject("JSON_DOMAIN");
}
function arrayShape(v){
 if(Object.getPrototypeOf(v)!==Array.prototype||Reflect.ownKeys(v).length!==v.length+1||Object.keys(v).length!==v.length)reject("JSON_DOMAIN");
}
function assign(v,k,x){Object.defineProperty(v,k,{value:x,writable:true,enumerable:true,configurable:true})}
function clone(v,b=budget(),depth=0,stack=new Set()){
 visit(b,depth);
 if(v===null||typeof v==="boolean")return v;
 if(typeof v==="number"){if(!Number.isFinite(v))reject("JSON_DOMAIN");return v}
 if(typeof v==="string"){chars(b,v.length);return v}
 if(typeof v!=="object"||stack.has(v))reject("JSON_DOMAIN");
 stack.add(v);
 let out;
 if(Array.isArray(v)){arrayShape(v);out=[];for(let i=0;i<v.length;i++)out.push(clone(member(v,String(i)),b,depth+1,stack));}
 else{dataObject(v);out={};for(const k of Object.keys(v)){chars(b,k.length);assign(out,k,clone(member(v,k),b,depth+1,stack))}}
 stack.delete(v);
 return out;
}
function tokens(path){
 if(typeof path!=="string"||path.length>100000||path!==""&&!path.startsWith("/"))reject("POINTER_SYNTAX");
 if(path==="")return [];
 const a=path.slice(1).split("/");
 if(a.length>128)reject("RESOURCE_LIMIT");
 return a.map(x=>{if(/~(?:[^01]|$)/.test(x))reject("POINTER_SYNTAX");return x.replace(/~1/g,"/").replace(/~0/g,"~")});
}
function idx(k,n,add=false){
 if(add&&k==="-")return n;
 if(!/^(0|[1-9][0-9]*)$/.test(k))reject("ARRAY_INDEX");
 const i=Number(k);
 if(!Number.isSafeInteger(i)||i>n||!add&&i===n)reject("ARRAY_INDEX");
 return i;
}
function get(root,parts){
 let v=root;
 for(const k of parts){
  if(Array.isArray(v))v=v[idx(k,v.length)];
  else if(isObj(v)&&own(v,k))v=v[k];
  else reject("MISSING_TARGET");
 }
 return v;
}
function add(root,parts,value){
 if(!parts.length)return value;
 const parent=get(root,parts.slice(0,-1)),k=parts.at(-1);
 if(Array.isArray(parent))parent.splice(idx(k,parent.length,true),0,value);
 else if(isObj(parent))assign(parent,k,value);
 else reject("MISSING_TARGET");
 return root;
}
function remove(root,parts){
 if(!parts.length)reject("ROOT_REMOVE");
 const parent=get(root,parts.slice(0,-1)),k=parts.at(-1);
 if(Array.isArray(parent))parent.splice(idx(k,parent.length),1);
 else if(isObj(parent)&&own(parent,k))delete parent[k];
 else reject("MISSING_TARGET");
 return root;
}
function same(a,b,budgetState,depth=0){
 visit(budgetState,depth);
 if(a===b)return true;
 if(a===null||b===null||typeof a!==typeof b||typeof a!=="object"||Array.isArray(a)!==Array.isArray(b))return false;
 const ak=Object.keys(a),bk=Object.keys(b);
 return ak.length===bk.length&&ak.every(k=>own(b,k)&&same(a[k],b[k],budgetState,depth+1));
}
function applyPatch(doc,patch){
 const b=budget();let root=clone(doc,b),ops=clone(patch,b);
 if(!Array.isArray(ops))reject("PATCH_SCHEMA");
 if(ops.length>10000)reject("RESOURCE_LIMIT");
 for(let i=0;i<ops.length;i++){
  try{
   const o=ops[i];
   if(!isObj(o)||!own(o,"op")||!own(o,"path")||!["add","remove","replace","move","copy","test"].includes(o.op))reject("PATCH_SCHEMA");
   const path=tokens(o.path);
   if(["add","replace","test"].includes(o.op)&&!own(o,"value"))reject("PATCH_SCHEMA");
   if(o.op==="add")root=add(root,path,clone(o.value,b));
   else if(o.op==="remove")root=remove(root,path);
   else if(o.op==="replace"){get(root,path);root=addReplacement(root,path,clone(o.value,b))}
   else if(o.op==="test"){if(!same(get(root,path),o.value,b))reject("TEST_FAILED")}
   else{
    if(!own(o,"from"))reject("PATCH_SCHEMA");
    const from=tokens(o.from),value=get(root,from);
    if(o.op==="move"){
     if(from.length<path.length&&from.every((x,j)=>x===path[j]))reject("MOVE_DESCENDANT");
     if(from.length===path.length&&from.every((x,j)=>x===path[j]))continue;
     root=remove(root,from);root=add(root,path,value);
    }else root=add(root,path,clone(value,b));
   }
   // Bound post-operation document size/depth and aggregate traversal, including copy amplification.
   root=clone(root,b);
  }catch(e){if(e instanceof BehaviorReject)e.operation=i;throw e}
 }
 return root;
}
function addReplacement(root,parts,value){
 if(!parts.length)return value;
 const parent=get(root,parts.slice(0,-1)),k=parts.at(-1);
 if(Array.isArray(parent))parent[idx(k,parent.length)]=value;
 else assign(parent,k,value);
 return root;
}
function quote(s,b){
 chars(b,s.length);
 for(let i=0;i<s.length;i++){
  const c=s.charCodeAt(i);
  if(c>=0xd800&&c<=0xdbff){const next=s.charCodeAt(++i);if(!(next>=0xdc00&&next<=0xdfff))reject("JCS_UNICODE")}
  else if(c>=0xdc00&&c<=0xdfff)reject("JCS_UNICODE");
 }
 return JSON.stringify(s);
}
function canonicalize(value){
 const b=budget(),v=clone(value,b);
 function encode(x,depth){
  visit(b,depth);
  if(typeof x==="string")return quote(x,b);
  if(x===null||typeof x==="boolean"||typeof x==="number")return JSON.stringify(x);
  if(Array.isArray(x))return "["+x.map(y=>encode(y,depth+1)).join(",")+"]";
  // Emit property pairs directly; inserting integer-looking names into a JS object reorders them.
  const pairs=[];
  for(const k of Object.keys(x).sort())pairs.push(quote(k,b)+":"+encode(x[k],depth+1));
  return "{"+pairs.join(",")+"}";
 }
 const output=encode(v,0);if(output.length>4000000)reject("RESOURCE_LIMIT");
 return output;
}
export {BehaviorReject,codes,applyPatch,canonicalize};
