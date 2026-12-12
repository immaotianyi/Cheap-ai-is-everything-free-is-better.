function normalizeName(name) {return String(name).toLowerCase().replace(/[-_.]+/g,"-")}

function known(v) {return typeof v==="number"&&Number.isFinite(v)&&v>=0?v:null}

function candidateMeta(x,index) {
 const repo=typeof x.full_name==="string"?x.full_name:typeof x.repository_full_name==="string"?x.repository_full_name:null;
 if(!repo||! /^[A-Za-z0-9_.-]+\/[A-Za-z0-9_.-]+$/.test(repo))return null;
 return {repo,source_index:index,stars:known(x.stargazers_count??x.stars),forks:known(x.forks_count??x.forks),subscribers:known(x.subscribers_count),default_branch:typeof x.default_branch==="string"?x.default_branch:null,archived:typeof x.archived==="boolean"?x.archived:null,fork:typeof x.fork==="boolean"?x.fork:null,description:typeof x.description==="string"?x.description.slice(0,500):null}
}

function percentile(values,v) {if(v===null)return null;const a=values.filter(x=>x!==null);if(a.length===1)return .5;return (a.filter(x=>x<v).length+(a.filter(x=>x===v).length-1)/2)/(a.length-1)}

function rankTask(packageName,candidates) {
 const weights={stars:.5,forks:.15,subscribers:.1,maintained:.15,adoption:.1};
 const rows=candidates.map(x=>{let low=0,unknown=0;for(const [k,w] of Object.entries(weights)){const p=percentile(candidates.map(z=>z[k]??null),x[k]??null);if(p===null)unknown+=w;else low+=w*p}
 return {...x,priority_interval:[Math.round(low*10000)/100,Math.round((low+unknown)*10000)/100],exact_name:normalizeName(x.repo.split("/")[1])===normalizeName(packageName)}});
 const cmp=(a,b)=>b.priority_interval[0]-a.priority_interval[0]||(a.repo.toLowerCase()<b.repo.toLowerCase()?-1:a.repo.toLowerCase()>b.repo.toLowerCase()?1:0);
 const baseline=[...rows].sort(cmp),challenger=[...rows].sort((a,b)=>Number(b.exact_name)-Number(a.exact_name)||cmp(a,b));
 return {candidates:rows,baseline_order:baseline.map(x=>x.repo),challenger_order:challenger.map(x=>x.repo),baseline:baseline[0]??null,challenger:challenger[0]??null}
}

function selfTest() {
 const a=[{repo:"a/not-click",stars:100,forks:10,subscribers:null},{repo:"b/click",stars:5,forks:1,subscribers:null}];
 const r=rankTask("click",a);
 return [{name:"normalization",pass:normalizeName("A_b.C")==="a-b-c"},{name:"unknown not zero",pass:known(undefined)===null&&known(0)===0},{name:"percentile ties",pass:percentile([1,1,2],1)===.25},{name:"baseline star wins",pass:r.baseline.repo==="a/not-click"},{name:"exact-name challenger wins",pass:r.challenger.repo==="b/click"},{name:"unknown retained",pass:r.candidates[0].priority_interval[1]-r.candidates[0].priority_interval[0]===35},{name:"empty",pass:rankTask("x",[]).baseline===null}];
}

export {normalizeName,candidateMeta,rankTask,selfTest};
