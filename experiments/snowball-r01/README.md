# R01 — bounded synthetic competition and channel-credit experiment

**Experiment only; actual champion 0.3.1-preprod unchanged.** Original offline baseline rerun: 28 tests and 20 frozen cases passed; 17 real repository candidates, 60 unknown claim cells, unchanged limited scope. R01 reuses DESF Budget and normalize_claims in an offline synthetic envelope. Contract and generator were frozen before candidate evaluation. 60 tasks; 6 simulated queries × 5 returned-item opportunities per task and policy. All labels and channels are simulated. C0 uniform is a comparison proxy, not historical behavior of 0.3.1, which had no allocator.

| Policy | Qualified unique records | Wins/60 vs C0 | Ties | Losses | Decision |
|---|---:|---:|---:|---:|---|
| C0 uniform | 523 | — | — | — | comparison proxy |
| C1 pooled precision | 696 | 36 | 2 | 22 | RETAIN_CHAMPION |
| C2 contextual recent yield + probe | 925 | 58 | 1 | 1 | ELIGIBLE_SIMULATION_ONLY |

360 calls each. C1 positive average gain did not meet the 70% win threshold. C2 was authored after C1 errors on the same development set. No independent empirical superiority, real channel blacklist, external adoption or live preproduction. The entire system has not been evaluated end-to-end.

## Actual Inflections

- I001: C1 lost 9/10 context-shift cases. Hypothesis: unrelated pooled history overrides context. C2 prioritizes contextual history with a limited pooled fallback in sparse settings.
- I002: C1 lost 10/10 drift cases. Hypothesis: stale preference and repeated exploitation. C2 reserves a different-channel probe and prioritizes recent distinct qualified yield. C2 won 9/10 drift cases. T023 remains: C0 12, C1 4, C2 9. This correction bundle is not an ablation; individual causal effects remain unknown.
- I003: 58/60 is not independent confirmation. Author-designed labels, context/group correlation, repeated development-set use, descriptive Wilson limits, and missing real costs and downstream usefulness limit inference. Retain actual champion; next round requires independent prospective data. Broader premise is not tested or falsified by this replay.

## Research evidence (manual research, not autonomous SIEVE discovery)

- [GEPA, ICLR 2026](https://proceedings.iclr.cc/paper_files/paper/2026/hash/0e9e708b6f48e14fd0ac29e167413f76-Abstract-Conference.html): reflective candidate search; prior pinned [acceptance logic](https://github.com/gepa-ai/gepa/blob/a1c0d0339aaac1b547448c3b7f0aa7eab63ecc47/src/gepa/strategies/acceptance.py) motivates competitive evaluation, not integration.
- [Contextual Bayesian bandits](https://www.jmlr.org/beta/papers/v13/may12a.html); pinned [MABWiser Thompson code](https://github.com/fidelity/mabwiser/blob/b104071351d532aae977955d19b83872a9c1b1e3/mabwiser/thompson.py#L15-L96), blob 04d47bd724d199113db12967cbcccd69c830dfaa: success/failure counts and Beta sampling; pinned [UCB code](https://github.com/fidelity/mabwiser/blob/b104071351d532aae977955d19b83872a9c1b1e3/mabwiser/ucb.py#L86-L107), blob 548ea5bc3a9bba4203bf1a56b1f612b280bc91f1: empirical mean and exploration bonus. Neither algorithm is implemented or library installed; C2 is a simpler authored heuristic.
- [NIST Wilson intervals](https://www.itl.nist.gov/div898/handbook/prc/section2/prc241.htm): descriptive uncertainty guard; real query cluster dependence needs additional modeling.
- [Off-policy evaluation in contextual bandits](https://proceedings.mlr.press/v70/wang17a.html), [Adaptive data analysis and holdout reuse](https://arxiv.org/abs/1506.02629): selection bias and adaptive overfitting.
- [SAFE procedure](https://doi.org/10.1186/s13643-024-02502-7): bounded screening must account for missed evidence and review cost.

## Reproduce

Recorded Python 3.13.5. From repository root:

```sh
cd experiments/snowball-r01
python -B generate.py
sha256sum -c frozen.sha256
PYTHONPATH=../../desf-preprod python -B -m unittest -v test_protocol
PYTHONPATH=../../desf-preprod python -B run.py --out /tmp/sieve-r01-fresh
```

The fresh output directory contains full trace JSON and cycle report. All inputs and fixture hash are recorded. [recorded-summary.json](recorded-summary.json) is the compact record of actual local outputs including both 60-task score vectors and raw trace hashes; generator recreates the frozen fixture. Seven source/config/test/log files and this summary were byte-checked by Git blob SHA against local files. 20 new tests passed. Runtime timings may differ.

Stop: STOP_ROUND_BUDGET. Real preproduction NOT_DEMONSTRATED; real falsification NOT_TESTED. Preserve actual champion, original run1 and complete negative evidence. Continue only in a newly bounded round with independent real-world evidence.
