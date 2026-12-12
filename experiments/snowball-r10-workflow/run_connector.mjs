// Self-authored R10 connector harness; no upstream code execution.
async function runCheckpoint(tools,repo,base,id,policy){
 const dir="experiments/snowball-r10-workflow",api="https://api.github.com/repos/"+repo;
 if(!/^[0-9a-f]{40}$/.test(base)||!/^T0[1-7]$/.test(id)||!["baseline","candidate"].includes(policy))throw Error("invalid checkpoint");
 const get=async(path,ref=base)=>(await tools.mcp__GitHub__fetch_file({repository_full_name:repo,path,ref})).result;
 const [sfile,task,a,b,credit,hand]=await Promise.all([get(dir+"/schedule.json"),get(dir+"/tasks.json"),get("sieve_live/connector_review.mjs"),get("sieve_live/research_workflow_r"+(policy==="baseline"?"09":"10")+".mjs"),get("experiments/snowball-r09-workflow/credit-ledger.json"),get("handoff.md")]);
 const s=JSON.parse(sfile.content);
 if(task.sha!==s.blobs.tasks||a.sha!==s.blobs.provenance||b.sha!==s.blobs[policy]||credit.sha!==s.blobs.credit)throw Error("frozen blob mismatch");
 const core=new Function(a.content.replace(/export \{DEFAULT_POLICY,review,run,selfTest,gitBlob\};\n$/,"return {review,gitBlob};"))();
 const lib=new Function("deps",b.content.replace(/^import \{review as verifyProvenance,gitBlob\} from "\.\/connector_review\.mjs";/,"const {review:verifyProvenance,gitBlob}=deps;").replace(/export \{DEFAULT_POLICY,parseAction,readManifest,runTask,makeLedger,gradeCandidate,selfTest(?:,groupMatch,purposeSignal,discoverOrder)?\};\n$/,"return {runTask};"))(core);
 const t=JSON.parse(task.content).tasks.find(x=>x.id===id);
 async function actual(k,x){
  if(k==="search_repo")return (await tools.mcp__GitHub__search_repositories(x)).result;
  if(k==="search_code")return JSON.parse((await tools.mcp__GitHub__fetch({url:"https://api.github.com/search/code?q="+encodeURIComponent(x.query)+"&per_page="+x.per_page})).result.content);
  if(k==="metadata_by_name")return JSON.parse((await tools.mcp__GitHub__fetch({url:"https://api.github.com/repos/"+x.repo})).result.content);
  if(k==="metadata_by_id")return (await tools.mcp__GitHub__get_repo({repository_id:x.id})).result;
  if(k==="branch")return JSON.parse((await tools.mcp__GitHub__fetch({url:"https://api.github.com/repos/"+x.repo+"/branches/"+encodeURIComponent(x.branch)})).result.content);
  if(k==="pinned_file")return (await tools.mcp__GitHub__fetch_file({repository_full_name:x.repo,path:x.path,ref:x.commit,encoding:"base64"})).result;
  throw Error("invalid transport");
 }
 const r=await lib.runTask(t,actual,JSON.parse(credit.content),policy);
 Object.assign(r,{executed_source_match:true,module_blob:b.sha,provenance_blob:a.sha,policy_commit:s.policy_commit,ledger_blob:credit.sha});
 const summary={id,policy,attempts:r.attempts,third:r.third_channel,selected:r.selected_dossier?.canonical_repo??null,stop:r.stop_reason??null,reviewed:r.reviewed.map(x=>({repo:x.canonical_repo,reason:x.reason,purpose:x.purpose?.matches??null})),searches:r.searches.map(x=>({channel:x.channel,variant:x.variant,status:x.status,returned:x.returned,valid:x.valid,short:x.short.map(y=>y.repo)})),errors:r.trace.filter(x=>x.status!=="FETCHED").map(x=>({kind:x.kind,error:x.error}))};
 const next=policy==="baseline"?id+" candidate":id==="T07"?"retrieve independent native judge":("T0"+(Number(id.slice(1))+1)+" baseline");
 const newHand=hand.content.replace(/Last verified parent: [^\n]+/, "Last verified parent: "+base+". R10 actual "+id+" "+policy+" checkpoint.")+"\n## R10 "+id+" "+policy+"\n"+JSON.stringify(summary)+". Next exact action: "+next+". Same frozen contract, no reference labels in policy, no promotion before judge.\n";
 const g=JSON.parse((await tools.mcp__GitHub__fetch({url:api+"/git/commits/"+base})).result.content);
 const entries=[{path:dir+"/evaluation-"+id+"-"+policy+".json",content:JSON.stringify(r,null,2)+"\n"},{path:"handoff.md",content:newHand}].map(x=>({...x,mode:"100644",type:"blob"}));
 const tree=await tools.mcp__GitHub__create_tree({repository_full_name:repo,base_tree_sha:g.tree.sha,tree_elements:entries});
 const c=await tools.mcp__GitHub__create_commit({repository_full_name:repo,parent_sha:base,tree_sha:tree.result.sha,message:"Record actual R10 "+id+" "+policy+" and handoff"});
 const u=await tools.mcp__GitHub__update_ref({repository_full_name:repo,branch_name:"main",sha:c.result.sha,expected_sha:base,force:false});
 return {commit:c.result.sha,updated:u.result.success,summary};
}
export {runCheckpoint};
