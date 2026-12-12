# SIEVE — bounded path to preproduction

## Goal

The user defines the target as “最初生产级（即有充分完整的实质性证据证明可以开始人工介入生成的预生产版本）”. SIEVE should reach an explicitly bounded human-supervised preproduction workflow, not a fully autonomous production system.

The current 0.3.1-preprod label means offline human-review dossier and validation-plan drafting only. It is a useful starting point, but **the broader user-defined preproduction goal is not yet demonstrated**. This roadmap is a proposed development plan, not a release certificate or permission to run external code. Exact task-specific budgets and thresholds must be frozen before each phase.

## Stages and evidence gates

| Stage | Deliverable | Required evidence | Current status |
|---|---|---|---|
| M0 — preserve baseline | Reproducible offline package and historical review dossier | 28 local tests; 20 frozen contract cases; deterministic replay; 17 real repository candidates and explicit unknowns | Recorded pass, limited offline scope |
| M1 — prospective acquisition | Real discovery adapter with pre-call accounting and resumable evidence capture | Real requests, normalized deduplication, pagination/retry semantics, budget reservation, failure records, restart and concurrency tests; no hidden overrun | Open |
| M2 — substantive evidence | Generalized atomic requirement and claim ledger, exact source retrieval and test execution path | Full pinned sources, source identity, positive and negative claims, authorization and isolation, actual E4 logs where required, explicit licence/security/integration findings | Open |
| M3 — independent selection benchmark | Frozen realistic task pool and incumbent comparison | Independent ground truth and review; equal budgets; B0/B1/B2 paired comparisons; uncertainty, failures, cost, regression and ablation evidence | Open |
| M4 — controlled Inflection | Evidence-backed improvements that change later behavior | Actual discrepancy → cause hypothesis → compared corrective candidates → verified behavior change → regression and recurrence evaluation; versioned acceptance and rollback | Partial: deterministic replay and contract tests only |
| M5 — human-supervised pilot | A real end-to-end selection task and safe human intervention/decision handoff | Reproducible live acquisition through review, clear permissions, real reviewer confirmation, blocked unauthorized actions, independently reviewed outputs, documented recovery | Open |
| Release gate | Explicit, human-reviewed preproduction scope | All mandatory scope-specific acceptance checks satisfied with evidence; remaining exclusions and unknowns visible; no autonomous production adoption | Not demonstrated |

## Work sequence

**Next task: M1.** First reproduce the original baseline and document the environment. Then choose a single authorized acquisition adapter and freeze the prospective validation contract. Do not rebuild the entire framework or import all researched libraries. The adapter must reserve each actual external request before execution, account for failures and retries, and save provenance with result/failure state. Define pagination, caching and crash recovery semantics before the test. The earlier 13-call / 12-unique-query violation must remain historical evidence; a new passing replay does not erase it.

After M1, select a narrow domain task with the user and define concrete mandatory atomic requirements. Retrieve and verify full pinned sources; do not upgrade source snippets to runtime results. Evaluate candidate mechanisms in an approved isolated environment with no secrets. Use evidence from this task to guide M2, not speculative architecture.

M3 should compare the previous practical approach with candidate mechanisms under the same task pool, compute actual selection metrics, and estimate uncertainty. A suitable comparison is B0 (keywords/Star/README), B1 (Star and substantive source investigation), B2 (SIEVE). If B1 cannot be reproduced directly, label it a proxy. Reserve disjoint calibration, validation and final evaluation data; do not train or adjust acceptance thresholds on the held-out set.

M4 must demonstrate marginal gains and recurrence reduction rather than simply generate reflection text. Use candidate changes that can be accepted, rejected or rolled back. Require evidence that an added module earns its integration and maintenance cost.

M5 requires actual human review and agreement on the pilot scope. The existing unauthenticated ALLOW_DRAFT_ONLY receipt is not sufficient authorization for third-party execution or adoption. Record genuine approval through an agreed review process. Demonstrate recoverable failures, verified permission boundaries and meaningful intervention.

## Evaluation contract principles

- Define precision, recall against a labelled candidate pool, false acceptance, evidence coverage, time/cost per qualified candidate, reproducibility, integration success, and regressions with explicit denominators. No claim of whole-internet recall.
- Evaluate the mechanism's own behavior with discrepancy detection, validated causes, correction success, recurrence, internalization, regressions and improvement cost. Separate reading an improvement from actually changing behavior.
- Hard gates (truthfulness, critical capability, required license/security, permissions, essential regression checks) are never traded for a higher popularity or aggregate score.
- Relevance, channel weights and priority intervals are proposed heuristics until calibrated. Keep low-popularity and random exploration channels; sample excluded candidates when estimating missed opportunities.
- Predefine the minimum meaningful improvement, allowable cost, maximum iterations and stop rules for each run. If there is no clear gain, preserve the incumbent. Stop at the agreed budget or human-review gate; carry unresolved work forward as explicit blockers, not endless meta-recursion.

## Preservation and release practice

The original baseline is [0.3.1-preprod at 9b032128](https://github.com/immaotianyi/Cheap-ai-is-everything-free-is-better./tree/9b032128a6a610d53c6a76e7f84ddba8a7055da7/desf-preprod). Its recorded runs, source observations and hashes remain intact. Every new version must have a distinct contract and evidence directory when inputs change, a before/after comparison, a regression report, and a new handoff when significant decisions change. The existing version number is not increased by documentation or repository reorganization.

No external candidate is adopted by the current package. Upstream libraries such as ASReview, SAFE, Scorecard, Inspect AI and GEPA remain candidates to validate, not bundled or integrated components. Review [handoff.md](desf-preprod/handoff.md) and [the original audit](desf-preprod/results/run1/audit.json) for the exact source-level observations and limitations.

The PPT Infra backup lives separately on [presentation-infra](https://github.com/immaotianyi/Cheap-ai-is-everything-free-is-better./tree/presentation-infra). Do not merge its legacy recovery workflow into SIEVE without a separate task.

**Exit criterion:** the agreed human-supervised workflow can be reproduced, inspected and safely handed to a real human, with sufficient substantive evidence for the authorized scope. If a required gate fails, report BLOCKED and the precise missing evidence. Do not label a prototype as production ready.
