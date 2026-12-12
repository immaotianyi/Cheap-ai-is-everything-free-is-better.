# SIEVE — live agent handoff

Last verified parent: 87d9de67bb2feeaa6aa48170e1487cdbaada6a0c. R12 all seven actual evaluation acquisition pairs combined.

## Goal and invariants
[Goal](experiments/goal-m1-m4-001.json): M1–M4 all VERIFIED on the same accepted complete executable research version. [Snowball](SNOWBALL.md) · [SEP](EVALUATION.md) · [absolute gate](PREPRODUCTION.md). Global Champion DESF 0.3.1-preprod, original subtree 6c4bc2300c2815852d8f3075ec1e806c7aca5eb7. M0 historical native VERIFIED; M1 PARTIAL; M2 PARTIAL_WITH_SCOPED_E4_OWN_CODE; M3 BLOCKED; M4 PARTIAL; M5 NOT_GIVEN; absolute NOT_DEMONSTRATED. No upstream execution/adoption approval. Preserve 70% gate, immutable original evidence and bounded three-round evaluator rule.
- R07: [scoped provenance comparison](experiments/snowball-r07-m4/recorded-results.json) 10/13 wins; [recurrence](experiments/snowball-r07-m4/recurrence-results.json) 5 PASS/1 BLOCKED.
- R08: [provider blocker](experiments/snowball-r08-workflow/provider-blocker-001.json); R09 [native results](experiments/snowball-r09-workflow/recorded-results.json), 4/7 vs 4/7, 0 wins. Retain scoped baseline.
- R10: [results](experiments/snowball-r10-workflow/recorded-results.json) 5/7 vs 3/7, 0 wins/2 losses. [Independent diagnostics](experiments/snowball-r10-workflow/diagnostic-results.json) verified old/new input drift, plural lexical false rejection, identical manifest bytes in distinct repos. [Outcome-only mathematical preflight](evaluation/outcome-headroom/recorded-results.json) qualified, adopted [CLI](sieve_live/preflight.py). R09/R10 win headroom 3/7 and 2/7; old outcomes unchanged.

## R11 scoped actual E4 own-code behavior
[Pilot contract](experiments/snowball-r11-behavior/pilot-contract.json) · [actual discovery](experiments/snowball-r11-behavior/discovery.json) · [source reviews](experiments/snowball-r11-behavior/source-review.json) · [mechanism decision](experiments/snowball-r11-behavior/mechanism-decision.json) · [isolated own implementation](sieve_live/behavior_r11.mjs) · [native judge](experiments/snowball-r11-behavior/evaluate.mjs).
[Native run](https://github.com/immaotianyi/Self-improving-evidence-driven-selection-engine-for-AI-assisted-research-verification-and-bounded/actions/runs/49009095193) · [full recorded result](experiments/snowball-r11-behavior/recorded-results.json) · [Inflection](experiments/snowball-r11-behavior/inflection-001.json). Actual own code: 16/16 development +92/92 evaluation Patch cases, 4 disabled counted, 6/6 external JCS exact bytes, 27/27 controlled checks, inherited 28+20+15 tests; 14 exact pinned native data reads. 12 actual research requests (4 searches, 8 source/metadata reads). No external dependency adopted. Old DESF canonical() matches 4/6 JCS pairs, differs on structures/weird. This is NOT a failure of its frozen historical hash contract. No historical migration or default replacement. Scope parsed JSON, no duplicate key parser or full numeric corpus, no generalized security/adoption claim. R11 is author-built scoped pilot, not matched whole-version competition. M2 now has own-code E4 evidence within narrow task scope only. [Axes checkpoint](experiments/m1-m4-checkpoint-r11.json).

## Next exact action
1. Preserve R11 as development and regression. If diagnosing JCS mismatch, prefreeze exact two input/output pairs and old canonical execution; do not change historical digests.
2. Build common runnable research-to-verification workflow, not merely two isolated utilities. One credible fixed baseline and challenger with bounded actual acquisition, evidence/claim denominator, independent behavior acceptance, review packet and audit/Inflection. New tasks on multiple useful task families, with acceptance artifacts independently pinned before evaluation; alternatives allowed if demonstrably meet purpose. R11 cases are NOT individual independent whole-version tasks. Avoid another identity-only corpus.
3. Freeze meaningful equal-PASS cost win rule before either run if needed to avoid unreachable pure-outcome gate; use qualified outcome preflight when applicable. Complete matched outcomes; no unsupported inference of independent provider or global credit.
4. M4 only after same accepted workflow internalizes an experimentally supported correction and reproduces it on new recurrence. User goal remains joint M1–M4; no fabricated approval. Keep handoff atomic. 

## R11 bounded interoperability diagnosis
[Diagnostic contract](experiments/snowball-r11-behavior/interop-diagnostic-plan.json): four exact data reads for structures/weird only; compare old native canonical and new module, preserve mismatch causes or inconsistency. No change to historical digest contract. Then resume R12 common complete workflow.

## R11 verified interoperability diagnosis
[Result](experiments/snowball-r11-behavior/interop-diagnostic-result.json): 4 exact data re-reads; connector JS and independent local native Python both reproduce original CI. `structures`: 56.0 vs 56; `weird`: Python Unicode codepoint sorting vs UTF-16 ordering for supplementary character. No historical hash contract defect inferred; preserve old digest and new separately scoped mode. Next exact action: R12 complete research-to-verification workflow, new task contracts, fixed baseline and bounded challenger; no more isolated utility optimization. Global axes unchanged.

## Active R12 common runtime research workflow
[Reference plan](experiments/snowball-r12-runtime/reference-plan.json): seven new pinned WPT/Wycheproof artifacts across four task families, no target repo identity, trusted Node API alternatives only; no upstream execution. Next exact action: read seven inert data files, verify bytes and report aggregate schema, preserve all blocked data. Then freeze common executable workflow and independent adjudication before policy runs.

## R12 reference feasibility
[Result](experiments/snowball-r12-runtime/reference-feasibility.json): [{"id":"U01","status":"BOUND_DATA","schema":{"kind":"array","total":1133,"counts":{"comment":146,"keys:base,hash,host,hostname,href,input,origin,password,pathname,port,protocol,search,username":459,"keys:base,hash,host,hostname,href,input,password,pathname,port,protocol,search,username":207,"keys:base,failure,input":286,"failure:true":305,"keys:base,failure,input,relativeTo":18,"keys:base,hash,host,hostname,href,input,origin,password,pathname,port,protocol,search,searchParams,username":9,"keys:base,comment,failure,input":1,"keys:base,comment,hash,host,hostname,href,input,password,pathname,port,protocol,search,username":7}}},{"id":"U02","status":"BOUND_DATA","schema":{"kind":"array","total":93,"counts":{"comment":6,"keys:comment,input,output":19,"output_type:string":68,"keys:input,output":65,"output_type:object:null":19,"keys:input,output,urlStandardOnly":3}}},{"id":"M01","status":"BOUND_DATA","schema":{"kind":"array","total":98,"counts":{"comment":21,"keys:encoding,input,minimizedMIMEType,navigable,output":41,"output_type:string":57,"keys:input,minimizedMIMEType,output":36,"output_type:object:null":20}}},{"id":"H01","status":"BOUND_DATA","schema":{"kind":"testGroups","groups":6,"numberOfTests":174,"counts":{"group_keys:keySize,source,tagSize,tests,type":6,"test_keys:comment,flags,key,msg,result,tag,tcId":174,"result:valid":66,"result:invalid":108},"algorithm":"HMACSHA256","schema":"mac_test_schema_v1.json"}},{"id":"H02","status":"BOUND_DATA","schema":{"kind":"testGroups","groups":6,"numberOfTests":174,"counts":{"group_keys:keySize,source,tagSize,tests,type":6,"test_keys:comment,flags,key,msg,result,tag,tcId":174,"result:valid":66,"result:invalid":108},"algorithm":"HMACSHA512","schema":"mac_test_schema_v1.json"}},{"id":"K01","status":"BOUND_DATA","schema":{"kind":"testGroups","groups":5,"numberOfTests":86,"counts":{"group_keys:keySize,source,tests,type":5,"test_keys:comment,flags,ikm,info,okm,result,salt,size,tcId":86,"result:valid":83,"result:invalid":3},"algorithm":"HKDF-SHA-256","schema":"hkdf_test_schema_v1.json"}},{"id":"K02","status":"BOUND_DATA","schema":{"kind":"testGroups","groups":4,"numberOfTests":83,"counts":{"group_keys:keySize,source,tests,type":4,"test_keys:comment,flags,ikm,info,okm,result,salt,size,tcId":83,"result:valid":80,"result:invalid":3},"algorithm":"HKDF-SHA-512","schema":"hkdf_test_schema_v1.json"}}]. No individual test values exposed. Next: freeze native evaluation and research workflow; any blocked data or unsupported schema stays explicit. No promotion from feasibility.

## R12 executable research contract
[Contract](experiments/snowball-r12-runtime/contract.json), [acquisition module](sieve_live/runtime_research_r12.mjs). Seven behavior artifacts, four separate calibration tasks. Both arms know official hints, fixed search-first vs independently credited direct-first. Equal PASS cost win >=1 and >=25%, candidate all PASS, >=5/7 strict wins, no losses. Initial uncommitted code construction syntax error corrected; three controlled checks passed. Next freeze independent native judge and schedule, then run calibration and freeze credit before eval. Scope known runtime only.

## R12 native judge implementation
[Judge](experiments/snowball-r12-runtime/evaluate.mjs), [runner](experiments/snowball-r12-runtime/run_connector.mjs). Independent reconstruction of actual route trace, source heading and exact pinned docs; separate per-arm native external data reads, all records, typed rejection, complete claims, equal-PASS cost rule. Next freeze exact blobs in schedule; then execute all calibration route pairs. No data values yet seen by selector.

## R12 frozen schedule
[Schedule](experiments/snowball-r12-runtime/schedule.json). Next exact action: run connector calibration, eight actual route executions (4 direct +4 code) with no fallback, native source judge triggered on calibration.json. Freeze credit after native parity. Then three evaluation batches U01/U02/M01, H01/H02, K01/K02. No global release.

## R12 orchestration recovery
[Interruption](experiments/snowball-r12-runtime/calibration-interruption.json). Actual first batch exceeded tool call limit; attempt count UNKNOWN, no successful trace, no evaluation. Split into four independent atomic calibration checkpoints via new runner. Same policy and evaluator frozen, no criteria changes. Next: C01 direct/code, then C02, C03, C04. Aggregate exactly once and trigger native judge. Preserve failed setup overhead.

## R12 actual calibration:C01
[{"id":"C01","policy":"baseline","route":"direct","attempts":1,"selected":"URLSearchParams","source":"doc/api/url.md","errors":[]},{"id":"C01","policy":"baseline","route":"code","attempts":2,"selected":"URLSearchParams","source":"doc/api/url.md","errors":[]}]. Next retrieve native calibration judge, freeze credit only after independent source parity. No evaluation run.

## R12 actual calibration:C02
[{"id":"C02","policy":"baseline","route":"direct","attempts":1,"selected":"TextDecoder","source":"doc/api/util.md","errors":[]},{"id":"C02","policy":"baseline","route":"code","attempts":2,"selected":"TextDecoder","source":"doc/api/util.md","errors":[]}]. Next retrieve native calibration judge, freeze credit only after independent source parity. No evaluation run.

## R12 actual calibration:C03
[{"id":"C03","policy":"baseline","route":"direct","attempts":1,"selected":"createHash","source":"doc/api/crypto.md","errors":[]},{"id":"C03","policy":"baseline","route":"code","attempts":2,"selected":"createHash","source":"doc/api/crypto.md","errors":[]}]. Next retrieve native calibration judge, freeze credit only after independent source parity. No evaluation run.

## R12 actual calibration:C04
[{"id":"C04","policy":"baseline","route":"direct","attempts":1,"selected":"subtle.digest","source":"doc/api/webcrypto.md","errors":[]},{"id":"C04","policy":"baseline","route":"code","attempts":2,"selected":"subtle.digest","source":"doc/api/webcrypto.md","errors":[]}]. Next retrieve native calibration judge, freeze credit only after independent source parity. No evaluation run.

## R12 calibration acquisition complete
8 reports, 4 direct + 4 code routes, 12 recorded calls. Direct selected 4/4, code selected 4/4 provisionally. Original orchestration abort cost remains UNKNOWN. Next: native independent judge must re-read all four docs and validate the frozen source/route gates. Freeze ledger only after actual success. No evaluation started.

## R12 frozen independently adjudicated route credit
[Native calibration result](https://github.com/immaotianyi/Self-improving-evidence-driven-selection-engine-for-AI-assisted-research-verification-and-bounded/actions/runs/49010691079) and [credit ledger](experiments/snowball-r12-runtime/credit-ledger.json). 4/4 for each route, direct 4 calls vs code 8; four pinned independent audit reads; all 63 inherited regression checks passed. Candidate chooses direct-first in this context. Next exact action: execute seven matched policy pairs. Use one task pair per checkpoint to respect actual tool limits; no evaluation behavior data passed to acquisition. Merge all 14 reports once and trigger final native judge. No global promotion.

## R12 actual U01
[{"id":"U01","policy":"baseline","route":"code","attempts":2,"selected":"URL","source":"doc/api/url.md","errors":[]},{"id":"U01","policy":"candidate","route":"direct","attempts":1,"selected":"URL","source":"doc/api/url.md","errors":[]}]. Next execute remaining frozen task pairs, then combine exact reports and run final native judge.

## R12 actual U02
[{"id":"U02","policy":"baseline","route":"code","attempts":2,"selected":"domainToASCII","source":"doc/api/url.md","errors":[]},{"id":"U02","policy":"candidate","route":"direct","attempts":1,"selected":"domainToASCII","source":"doc/api/url.md","errors":[]}]. Next execute remaining frozen task pairs, then combine exact reports and run final native judge.

## R12 actual M01
[{"id":"M01","policy":"baseline","route":"code","attempts":2,"selected":"MIMEType","source":"doc/api/util.md","errors":[]},{"id":"M01","policy":"candidate","route":"direct","attempts":1,"selected":"MIMEType","source":"doc/api/util.md","errors":[]}]. Next execute remaining frozen task pairs, then combine exact reports and run final native judge.

## R12 actual H01
[{"id":"H01","policy":"baseline","route":"code","attempts":2,"selected":"createHmac","source":"doc/api/crypto.md","errors":[]},{"id":"H01","policy":"candidate","route":"direct","attempts":1,"selected":"createHmac","source":"doc/api/crypto.md","errors":[]}]. Next execute remaining frozen task pairs, then combine exact reports and run final native judge.

## R12 actual H02
[{"id":"H02","policy":"baseline","route":"code","attempts":2,"selected":"createHmac","source":"doc/api/crypto.md","errors":[]},{"id":"H02","policy":"candidate","route":"direct","attempts":1,"selected":"createHmac","source":"doc/api/crypto.md","errors":[]}]. Next execute remaining frozen task pairs, then combine exact reports and run final native judge.

## R12 actual K01
[{"id":"K01","policy":"baseline","route":"code","attempts":2,"selected":"hkdfSync","source":"doc/api/crypto.md","errors":[]},{"id":"K01","policy":"candidate","route":"direct","attempts":1,"selected":"hkdfSync","source":"doc/api/crypto.md","errors":[]}]. Next execute remaining frozen task pairs, then combine exact reports and run final native judge.

## R12 actual K02
[{"id":"K02","policy":"baseline","route":"code","attempts":2,"selected":"hkdfSync","source":"doc/api/crypto.md","errors":[]},{"id":"K02","policy":"candidate","route":"direct","attempts":1,"selected":"hkdfSync","source":"doc/api/crypto.md","errors":[]}]. Next execute remaining frozen task pairs, then combine exact reports and run final native judge.

## R12 acquisition complete
All 14 reports combined, source attempts {"baseline":14,"candidate":7}. Same selected APIs provisionally, no data outcomes yet. Next exact action: retrieve final native judge; 14 separate data reads, independent pinned doc audit and source/route/claim/cost adjudication. Equal PASS only can qualify cost wins; never convert failing behavior into cost wins. Preserve all failures and global Champion.
