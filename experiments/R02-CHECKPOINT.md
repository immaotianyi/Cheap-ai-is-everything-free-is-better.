# Snowball R02 — native replay and bounded real-task correction checkpoint

Status: **RETAIN_CHAMPION; scope-specific positive evidence, no full-system promotion.**
Original Champion: DESF 0.3.1-preprod. SEP decision 001 remains closed; this experiment is a new selection hypothesis, not a restart of the retired universal locator metric.

## Reproducible native baseline
- Container Git clone: DNS resolution failed. Alternate actual execution: [GitHub Actions run 48999206065](https://github.com/immaotianyi/Self-improving-evidence-driven-selection-engine-for-AI-assisted-research-verification-and-bounded/actions/runs/48999206065), job 150711609065, checked out exact 74f3b8a040420ed754c1175ebd5553b0539e18d9. Python 3.14.4; 28 DESF tests, original run1 verify, fresh run + verify, 20/20 cases, frozen R01 fixture hashes and 20 Snowball tests passed; R01 523/696/925 qualified counts and 60%/96.7% win rates reproduced. Historical readiness is offline only.
- Workflow [.github/workflows/sieve-pinned-replay.yml](../.github/workflows/sieve-pinned-replay.yml). Actual log excerpts preserved in [pilot result](snowball-r02-pilot/recorded-results.json).

## Pilot 01: actual acquisition failure
[Contract](snowball-r02-pilot/contract.json), [search snapshot](snowball-r02-pilot/search-snapshot.json), [result](snowball-r02-pilot/recorded-results.json).
8 real GitHub connector searches, 80 candidates; no stars/forks/subscribers in normalized results. Canonical PyPI upstream was first result in 7/8; missing metric tie-breaking destroyed this useful order. Both frozen ranking proxies picked wrong identity in all eight tasks. INVALID_BASELINE_DEGRADED. Planned source checks NOT_RUN (known identity already fails; explicit early stop). Do not treat this as evidence comparing complete systems.

## Correction 01: actual native rank and source verification
[Contract](snowball-r02-correction/contract.json), [Python runner](snowball-r02-correction/native_pilot.py), [search snapshot](snowball-r02-correction/search-snapshot.json), [recorded native result](snowball-r02-correction/recorded-results.json), [Actions run 48999558535](https://github.com/immaotianyi/Self-improving-evidence-driven-selection-engine-for-AI-assisted-research-verification-and-bounded/actions/runs/48999558535).

New disjoint convenient real tasks. Independent reference frozen from maintainer-provided PyPI source links or publishing attestations. Both selectors use original core priority/review_queue and mandatory claims; challenger differs only in all-community-metrics-missing condition: preserve provider order as provisional, flag rank UNKNOWN. Shared connector retrieval, actual native Python source checks (GitHub API, pinned commit, complete Git blob hash verification, stdlib TOML name). No package executed, installed, or adopted.

| Measure | Baseline | Challenger |
|---|---:|---:|
| Official repository identity | 2/8 | 8/8 |
| Full frozen task PASS | 2/8 | 7/8 |
| FAIL | 6/8 | 0/8 |
| UNKNOWN | 0/8 | 1/8 |
| Logical source requests | 16 | 16 |

5 wins / 0 losses / 3 ties = 62.5%, below frozen 70% gate. PyYAML correct identity but UNKNOWN name in pinned pyproject.toml. No post-hoc reading of setup.py or rule changes. Native 8 selftests pass, no critical gate regression, all 64 required claim cells (8 tasks x 2 versions x 4) UNKNOWN; all adoption blocked. 8 shared connector searches + 28 native source API attempts (23 FETCHED, 5 UNKNOWN/404); 32 logical source calls, 4 cache hits; actual native run elapsed 7.714s, not whole research time. Underlying HTTP, tokens, money, human effort not measured. Actual original Python case-sensitive tie-break differs from JS casefold proxy; use native results, never the proxy diagnostic as native score.

## Inflection and stop
- Failure I-R02-01: missing normalized community metadata caused lexicographic ranking without a real quality signal. Candidate correction had positive scoped effect on a new small sample; **not promoted** because win rate insufficient and one unresolved outcome. Alternatives: use raw metadata endpoint under a bounded budget; abstain from ranking; preserve provider order only as tentative acquisition priority.
- Failure I-R02-02: repository identity != package-manifest proof; PyYAML legacy or alternative packaging format is a plausible explanation, not proven by this run. No extra retrieval after the gate was frozen. New contract may test a bounded static name parser for legacy setup.cfg or setup.py (no execution) and cost trade-off on new real tasks; do not use old cases as independent evaluation.
- Failure I-R02-03: provider ordering worked here for well-known packages, but the first pilot missed python-dateutil entirely. Do not infer global channel reputation, full discovery coverage, or general correctness from these tasks.

## Whole-version axes
M0 verified historical native execution. M1 actual bounded acquisition and source reads, but no general channel allocation and stripped metadata. M2 pinned identity evidence, not actual feature/security/licence/integration validation. M3 narrow paired real tasks, not complete independent full-system competition. M4 observed failure, competing correction, measured result, retain incumbent. M5 human pilot/approval NOT_GIVEN; preproduction NOT_DEMONSTRATED. Original DESF subtree unchanged.

## Resume
Read [SEP](../EVALUATION.md), [SEP decision checkpoint](../evaluation/CHECKPOINT.md), [Snowball](../SNOWBALL.md), and both pilot results above. The next bounded round must freeze a new task population and comparison, preferably move beyond canonical package identity toward actual capability selection with independent observable acceptance; fix acquisition field availability or explicitly use a scoped fallback. Keep 70% as frozen initial hypothesis, not post-hoc relaxation. Maintain append-only evidence and verified GitHub checkpoints. No actual Champion change; no claim of autonomous evolution or preproduction.
