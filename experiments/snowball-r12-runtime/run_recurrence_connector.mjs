// Self-authored connector acquisition entrypoint. No external candidate code execution.
async function execute(tools,repo,base,phase){
 const dir="experiments/snowball-r12-runtime",api="https://api.github.com/repos/"+repo;
 const get=async path=>(await tools.mcp__GitHub__fetch_file({repository_full_name:repo,path,ref:base})).result;
 const [sc,cf,a,b,hand]=await Promise.all([get(dir+"/recurrence-schedule.json"),get(dir+"/recurrence-contract.json"),get("sieve_live/connector_review.mjs"),get("sieve_live/runtime_research_r12.mjs"),get("handoff.md")]);
 const s=JSON.parse(sc.content),c=JSON.parse(cf.content);
 if(s.blobs[dir+"/recurrence-contract.json"]!==cf.sha||s.blobs["sieve_live/connector_review.mjs"]!==a.sha||s.blobs["sieve_live/runtime_research_r12.mjs"]!==b.sha)throw Error("frozen source changed");
 const core=new Function(a.content.replace(/export \{DEFAULT_POLICY,review,run,selfTest,gitBlob\};\n$/,"return {gitBlob};"))();
 const lib=new Function("deps",b.content.replace(/^\/\/[^\n]*\nimport \{gitBlob\} from "\.\/connector_review\.mjs";/,"const {gitBlob}=deps;").replace(/export \{runTask,anchor,chooseRoute\};\n$/,"return {runTask,chooseRoute};"))(core);
 const transport=async (kind,args)=>{
  if(kind==="search_code")return JSON.parse((await tools.mcp__GitHub__fetch({url:"https://api.github.com/search/code?q="+encodeURIComponent(args.query)+"&per_page="+args.per_page})).result.content);
  if(kind==="pinned_doc")return (await tools.mcp__GitHub__fetch_file({repository_full_name:args.repo,path:args.path,ref:args.commit,encoding:"base64"})).result;
  throw Error("invalid transport");
 };
 let rows=[],credit=null;
 if(phase.startsWith("calibration:")){
  const cid=phase.split(":")[1];const selected=c.calibration.filter(t=>t.id===cid);if(selected.length!==1)throw Error("invalid calibration batch");
  for(const t of selected)for(const route of ["direct","code"]){const r=await lib.runTask(t,c.official,transport,{policy:"baseline",calibrationRoute:route});rows.push({...r,module_blob:b.sha,policy_commit:s.policy_commit})}
 }else{
  const f=await get(dir+"/credit-ledger.json");credit=JSON.parse(f.content);
  if(credit.independent!==true||lib.chooseRoute(credit.ledger)!==credit.choice)throw Error("credit unqualified");
  const ids=phase.split(",");
  for(const id of ids){const t=c.tasks.find(x=>x.id===id);if(!t)throw Error("invalid task id");for(const policy of ["baseline","candidate"]){const r=await lib.runTask(t,c.official,transport,{policy,ledger:credit.ledger});rows.push({...r,module_blob:b.sha,policy_commit:s.policy_commit,credit_blob:credit.ledger_blob})}}
 }
 const summary=rows.map(r=>({id:r.id,policy:r.policy,route:r.route,attempts:r.attempts,selected:r.selected?.api??null,source:r.selected?.source?.path??null,errors:r.trace.filter(e=>e.status!=="FETCHED").map(e=>({kind:e.kind,error:e.error}))}));
 const next=hand.content.replace(/Last verified parent: [^\n]+/,"Last verified parent: "+base+". R12 "+phase+" actual acquisition checkpoint.")+"\n## R12 actual "+phase+"\n"+JSON.stringify(summary)+". "+(phase.startsWith("calibration:")?"Next retrieve native calibration judge, freeze credit only after independent source parity. No evaluation run.":"Next execute remaining frozen task pairs, then combine exact reports and run final native judge.")+"\n";
 const file=phase.startsWith("calibration:")?"calibration-batch-"+phase.split(":")[1]+".json":"recurrence-batch-"+phase.replace(/,/g,"-")+".json";
 const g=JSON.parse((await tools.mcp__GitHub__fetch({url:api+"/git/commits/"+base})).result.content);
 const tree=await tools.mcp__GitHub__create_tree({repository_full_name:repo,base_tree_sha:g.tree.sha,tree_elements:[{path:dir+"/"+file,mode:"100644",type:"blob",content:JSON.stringify(rows,null,2)+"\n"},{path:"handoff.md",mode:"100644",type:"blob",content:next}]});
 const co=await tools.mcp__GitHub__create_commit({repository_full_name:repo,parent_sha:base,tree_sha:tree.result.sha,message:"Record actual R12 "+phase+" acquisition and handoff"});
 const u=await tools.mcp__GitHub__update_ref({repository_full_name:repo,branch_name:"main",sha:co.result.sha,expected_sha:base,force:false});
 return {commit:co.result.sha,updated:u.result.success,summary,attempts:rows.reduce((n,x)=>n+x.attempts,0)};
}
export {execute};
