# DESF 0.3.1-preprod

A bounded offline human-review candidate for the Dichen Evidence Selection Framework. The frozen policy contract is version 0.3.0-preprod; implementation version is 0.3.1-preprod. No live search adapter, external code execution, automatic adoption, or authenticated approval is provided.

## Quick start

Requires Python 3.10+ (standard library only). From this directory:

```sh
python -B -m desf verify --run results/run1
python -B -m unittest discover -s tests -v
python -B -m desf run --out results/my-first-run
python -B -m desf verify --run results/my-first-run
```

Use a new empty output directory. Read `results/run1/review_packet.md` first, then `dossier.json`, `audit.json`, `benchmark.json`, `readiness.json` and `test.log` in that directory. The dossier contains pinned source locators and scoped observations; all candidate adoption is blocked. To make a human-reviewed validation plan, copy `review_receipt_template.json` to a new file, enter the real reviewer and purpose, set `decision` to `ALLOW_DRAFT_ONLY`, retain the exact dossier digest and scope, and select 1-3 `REVIEW_SOURCE_ONLY` repositories. Run:

```sh
python -B -m desf draft --run results/run1 --receipt receipt.json --out validation-plan.json
```

The receipt is not authenticated and authorizes only a draft plan, not execution. Never submit a fabricated approval.

## Scope and limitations

- 28 local tests, 20 frozen author-defined contract scenarios, legacy proxy 8/20 versus new 20/20. Not an independently labelled real-world comparison.
- 17 actual repository candidates, five categories, eight pinned E2 source observations, 68 required claim cells (8 verified scoped observations, 60 unknown). No upstream project was independently executed.
- Original online acquisition exceeded the search-call budget (13 calls / 12 unique queries). The offline replay blocks the duplicate. Prospective live enforcement remains unverified.
- Maximum two recorded iterations and one meta-update. The audit stops explicitly, with further work assigned to a human review and independent validation.
- Local hashes verify consistency, not authenticity, authenticated identity, or security. The evidence excerpts are transcribed from connector results, not a local checkout of complete upstream blobs.
- The readiness label applies only to offline dossier review and validation-plan drafting, NOT a general production-ready selection engine. Actual integration, security/license audits, independent empirical selection quality and prospective live orchestration remain blockers.
