# DESF 0.3.1 - Human review packet

**Readiness:** `HUMAN_REVIEW_PREPROD` (offline review only)

No candidate is approved for integration, installation, or deployment. Source observations are E2, not runtime tests. The original search overrun is retained.

Candidates: 17 / categories: 5 / pinned code observations: 8 / required claims: 68; statuses: {'VERIFIED': 8, 'UNKNOWN': 60}.

## Source-only review candidates

| Repository | Lane | Star | Priority interval | Scoped source observation |
|---|---|---:|---:|---|
| [promptfoo/promptfoo](https://github.com/promptfoo/promptfoo/blob/9d994e6532876b42343fe778444d183e983cb7d3/src/assertions/index.ts#L127-L161) | community | 28290 | 75.0-100.0 | Trace-aware assertion types include tool sequencing and tool usage; assertionUsesTrace checks nested assertion sets. |
| [shmsw25/FActScore](https://github.com/shmsw25/FActScore/blob/f28272deffcf33efc1f1117d5479c10bb75221a9/factscore/factscorer.py#L65-L81) | community | 466 | 48.33-73.33 | register_knowledge_source binds a named document database and retrieval caches. |
| [ossf/scorecard](https://github.com/ossf/scorecard/blob/315fcf486ec33d15721263037cf7d5394251e386/checks/evaluation/dangerous_workflow.go#L25-L62) | community | 5919 | 50.0-75.0 | DangerousWorkflow rating returns inconclusive if workflows absent, runtime error for invalid probes, min score on detected patterns. |
| [hehao98/StarScout](https://github.com/hehao98/StarScout/blob/a912ed5f3d8601ff35b747a13024aef20eaa7622/scripts/local/sql/dagster/stg_all_repos_with_low_activity_stars.sql#L12-L42) | community | 209 | 0.0-25.0 | SQL identifies low-activity accounts within a time window and counts their stars by repository. |
| [UKGovernmentBEIS/inspect_ai](https://github.com/UKGovernmentBEIS/inspect_ai/blob/41bccc80779ba2d7c9ad32d93f3a02277439989f/src/inspect_ai/_eval/evalset.py#L337-L365) | relevance | 3512 | 5.0-30.0 | eval_set accepts log, retry, sandbox, checkpoint and approval configuration arguments. |
| [gepa-ai/gepa](https://github.com/gepa-ai/gepa/blob/a1c0d0339aaac1b547448c3b7f0aa7eab63ecc47/src/gepa/strategies/acceptance.py#L45-L66) | relevance | 7803 | 37.5-62.5 | StrictImprovementAcceptance compares sums of new and old subsample scores, requiring a strict increase. |
| [google-deepmind/long-form-factuality](https://github.com/google-deepmind/long-form-factuality/blob/9d27158d198ced0a9d8271a80147cae580614601/eval/safe/search_augmented_factuality_eval.py#L145-L186) | relevance | 700 | 75.0-100.0 | SAFE retries individual atomic-fact checks and appends successfully checked statements; exhausted failures may be absent from checked_statements. |
| [asreview/asreview](https://github.com/asreview/asreview/blob/c1d7dee08da4b083c713340127e571fded2046b1/asreview/learner.py#L159-L186) | explore | 1087 | 56.67-81.67 | Learner passes optional balancing weights to classifier fit, and ranks by classifier probabilities through a querier. |

## Unknown / hold candidates

google/osv-scanner, ChaokunHong/MetaScreener, harbor-framework/harbor, som-shahlab/factehr, bwallace/citation-screening, aquasecurity/chain-bench, THUDM/AgentBench, mbzuai-nlp/fire, coleygroup/molpal

## Human handoff

1. Read the actual pinned source and limitations for any selected candidate in `dossier.json`.
2. Confirm the scope of the next validation task. Use `review_receipt_template.json` as a template; choose 1-3 source-only candidates and enter the actual reviewer and purpose.
3. Run `python -m desf draft --run <run-dir> --receipt <receipt.json> --out <new-file.json>` to generate a validation PLAN only.
4. Actual third-party tests, licence checks, independent evaluation and adoption need a separate approved environment. No candidate is automatically installed.

## Inflection and stop

Frozen contract cases: 20/20 (baseline proxy 8/20; regressions 0). This is an author-defined contract test, not a real-world accuracy experiment.
Bounded replay stop: `STOP_BUDGET`, meta stop: `STOP_META_BUDGET`. No further recursive optimization in this run.

## Scope exclusions

- external search completeness
- independently labelled real-world selection superiority
- real upstream install or security scans
- authenticated approval, multi-user security, automated adoption
- full external evidence authenticity from local hashes alone
