# SIEVE Evaluation Protocol v0.1 — lightweight, outcome-first, falsifiable

Status: experimental development standard, NOT a release or a replacement for the frozen DESF contract / Snowball promotion gates. User direction: 容易建立、实质证据证明有用、足够扁平、最多三轮证明，证明不了就放弃或绕行。Evaluation itself is subject to Inflection.

## One flat record per real task

Freeze the task, observable desired outcome, independent reference/check, critical failures, cost unit and limits before work. Record only:
- Outcome: PASS / FAIL / UNKNOWN against the frozen task-specific reference. UNKNOWN is not a pass; unresolved facts remain in the denominator. Where relevant, a correct evidence-backed abstention can satisfy a task specifically requesting safe triage; never count it as verified capability.
- Critical gate: violation(s), if any. Fabricated evidence, missed required claims, permission or budget violations, and critical regressions veto promotion. Existing hard gates remain mandatory.
- Cost: actual external request attempts (including failures, retries and pagination), plus time, tokens, monetary cost and human effort when observed. Separate setup/measurement from execution; unavailable values are UNKNOWN, not zero. Freeze primary cost unit and any acceptable trade-off in advance. Do not hide costs by changing units.

Same tasks, same available information/permissions, fixed common independent evaluator and comparable budgets for Champion/Challenger. A task win needs a meaningful outcome improvement or equal valid outcome with a preregistered meaningful cost reduction. Missing/invalid pairs block promotion; ties in the denominator. The existing >=70% strict win rule remains a hypothesis and only one part of full version promotion. No arbitrary weighted aggregate or universal 0–100 quality score. Every round reports M0–M5, but these are coverage dimensions, not six separately optimized scores. Absolute readiness is separate.

## Qualify the evaluator, not just the agent

For a proposed measure/check/threshold, register a compact hypothesis, the decision it could improve, a cheaper baseline without it, an independent reference/outcome, allowed measurement cost, meaningful benefit and failure/stop rule. Prefer deterministic checks or already-existing real artifacts. Use human adjudication only when necessary (especially semantic value). Do not create a large hand-labelled corpus as a prerequisite; if a measure cannot be made cheap, narrow scope or take an alternative path, retaining UNKNOWN.

At most THREE bounded evidence rounds per hypothesis family, including refinements/renamings; no reset by rebranding. Stop earlier for adequate scoped evidence, falsification, redundancy or excessive cost. Per round freeze the reference, cost, threshold and new evaluation inputs before comparison. Compare decisions with vs without the proposed measure and record false acceptance, false rejection, actual measurement effort, meaningful improvement and counterexamples. A successful contract/controlled-fault test proves only that narrow check; independent real-task value must be tested separately before making a general release metric. Do not claim scientific proof from three repeated trials. If insufficient after round 3, RETIRE / BYPASS the optional measure; a mandatory safety/permission gate must not be waived (retain the gate and seek a cheaper implementation or block the affected task). Preserve failures and scope. A material revision to a metric needs a new frozen contract and genuinely new evaluation inputs; old cases become regression, not holdout.

States: PROPOSED -> QUALIFIED_SCOPED / RETRY / RETIRED / BLOCKED. Scoped qualification never promotes a complete version. Use existing simple checks until a proposed replacement demonstrates marginal benefit. No self-judging rubric or adaptive holdout reuse.

## Current bounded qualification
EVAL-R01: source-locator binding on the eight existing real DESF evidence records and predeclared controlled faults, not a prospective independent task benchmark. See evaluation/eval-r01/contract.json. The actual Champion remains DESF 0.3.1-preprod. Full-system Snowball R02 remains open. Update this repository at each material checkpoint (frozen contract, evidence, decision and next entry); use append-only versioned artifacts, never overwrite run1 or R01.

## External design evidence (not SIEVE validation)
- Anthropic, Demystifying evals for AI agents (2026-01-09), https://www.anthropic.com/research/demystifying-evals-for-ai-agents — observable outcomes, cheap deterministic graders where appropriate, balanced positive/negative cases, real failures, review grader errors and calibrate semantic judgments.
- Petrovic et al., Practical Mutation Testing at Scale: A view from Google, https://research.google/pubs/practical-mutation-testing-at-scale-a-view-from-google/ ; Long Term Effects of Mutation Testing, https://research.google/pubs/long-term-effects-of-mutation-testing/ — targeted seeded faults, cost and relevance filtering; empirical support for mutation testing in software, not proof of SIEVE's exact metric.
- Dwork et al., Generalization in Adaptive Data Analysis and Holdout Reuse, https://arxiv.org/abs/1506.02629 — adaptive reuse risks overfitting; independent reference and fresh tasks remain necessary.

## Current qualification decision (2026-12-13)
See [evaluation/CHECKPOINT.md](evaluation/CHECKPOINT.md) and [SEP-DECISION-001](evaluation/decisions/SEP-DECISION-001.json). EVAL-R01–R03 consumed all three attempts of SOURCE_LOCATOR_BINDING. Retire optional full-candidate locator auditing as a universal quality metric; retain mandatory evidence provenance for actual conclusions, UNKNOWN handling, and the narrow controlled diagnostic. R02/R03 evaluated only reachability/line bounds, not full quote/blob binding. External historical relevance is a scoped diagnostic; no general release metric, full-version promotion or production readiness established. Next work must use a fresh frozen task contract and evidence.
