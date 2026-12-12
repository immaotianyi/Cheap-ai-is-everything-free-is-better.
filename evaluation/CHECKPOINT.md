# SEP qualification checkpoint — 8d3c8cd

**Status: first optional metric family closed after three attempts.** See [decision record](decisions/SEP-DECISION-001.json), [R01](eval-r01/recorded-results.json), [R02](eval-r02/recorded-results.json), [R03](eval-r03/recorded-results.json). These are evaluator qualification experiments, not full-system Snowball R02. Champion remains DESF 0.3.1-preprod.

| Check | Outcome | Next action |
|---|---|---|
| Full quote binding, controlled | R01 detected 24/24 inserted errors; 8/8 semantic reversals still bound | Retain narrow diagnostic, never infer semantics |
| Reachability / line bounds, natural | 24 attempts, 22 resolved, 2 UNKNOWN (404), 0 confirmed out-of-range | Retire optional universal full-pool audit/scoring after 3 attempts |
| External human relevance | R02: 0/12 qualified; R03: 7/12 qualified; 17/22 resolved candidates irrelevant | Use task-specific external labels as scoped feasibility, no general adoption |
| Selector comparison | R02 0 wins/0 losses/4 ties; R03 0 wins/1 loss/3 ties | Reject path-token challenger, retain comparison proxy |
| Selected-only audit | R03 counterfactual: 4 vs 12 reads, all selected resolved; 8 unselected incl. 2 UNKNOWN | Not a live comparison; no general safety or cost claim |

Preserve frozen R01–R03. Do not reset the three-attempt family by renaming. No changes to frozen DESF runtime, mandatory gates, actual Champion, production or human approval. The source check on the natural cases was narrower than R01 (no expected quote/blob supplied), so no claim that the full binding check was invalidated. A 404 is UNKNOWN, not evidence of falsity.

## Resume here

Read [SEP](../EVALUATION.md), [the decision](decisions/SEP-DECISION-001.json), and [Snowball](../SNOWBALL.md). The reusable zero-dependency evaluator is [sep.mjs](sep.mjs); self-tests were executed in the connector-side JS environment with exact committed source matched. The original DESF Python runtime has not been independently rerun in this session (container GitHub DNS failure). To rerun the evaluator self-tests locally: `node --input-type=module -e "import {selfTest} from './evaluation/sep.mjs'; const r=selfTest(); console.log(r); if(r.some(x=>!x.pass)) process.exit(1)"`. This command is a suggested local reproduction, not a claim of a Node execution in this session. Result artifacts contain all fixed samples, labels, source-read dispositions, snapshots' metadata, cost counts and negative results; no full third-party source copied.

Next bounded task: freeze a complete real matched selection experiment against independently observable outcome/acceptance reference with permissions and costs. Use flat Outcome/Gate/Cost; don't add a metric without a concrete decision and marginal-benefit test. New optional hypotheses receive at most three bounded evidence rounds. Don't turn these small diagnostic samples into a release evaluation. Stop if a scope-critical reference is missing rather than inventing a label or replacing samples.
