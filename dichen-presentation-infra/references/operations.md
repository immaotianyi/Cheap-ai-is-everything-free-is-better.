# Operational interface (v3)

Use absolute paths. `$S` is this skill directory, `$P` is an independent evidence directory outside the upstream presentation project. Read `editorial.md` and `asset-complexity.md` before defining the plan. The v3 roster locks narrative, style, each output, assets, visual classification and shared dependencies. Do not reuse old state schemas.

## Roster

Example skeleton; use actual approved or delegated decisions, real sources, and actual file paths. Each slide must contain `editorial`, `visuals` and `assets` (empty only if applicable). Use the selected PPT Master authority for authoring; the independent roster is operational evidence, not its replacement.

```json
{
  "mode":"hybrid",
  "approval":"delegated",
  "approval_note":"User explicitly delegates decisions.",
  "style":"Institutional navy with warm white, cyan accent",
  "backend":"ppt-master-native",
  "asset_backend":"actual host image tool label",
  "sample_slide":1,
  "shared_resources":[],
  "editorial":{"audience":"Investment committee","setting":"live","goal":"Review evidence before deciding","before":"Limited context","after":"Clear evidence and decision","opening":"State the question","ending":"State the decision","stance":"Evidence precedes commitment","messages":["One specific conclusion"],"sources":{},"notes_policy":"required","review":{"verdict":"ready","reviewer":"host-editorial","summary":"Specific editorial assessment","spine":"Specific narrative finding","copy":"Specific copy finding","evidence":"Specific evidence finding","delivery":"Specific talk finding"}},
  "slides":[{"id":1,"title":"Example conclusion","output":"/absolute/project/svg_output/01.svg","note":"Actual speaker notes.","editorial":{"job":"State the conclusion","takeaway":"One specific conclusion","onscreen":"Example conclusion","transition":"Proceed to evidence","beat":"opening","message":1,"source_ids":[],"claim_status":"none"},"assets":[{"id":"art","kind":"generated","path":"/absolute/art.png","alpha_required":true}],"visuals":[{"id":"artwork","type":"sticker","route":"generated","asset_id":"art","reason":"Complex organic surface and material","complexity":{"contour":2,"texture_lighting":2,"organic_detail":1,"depth":1}}]}]
}
```

Native mode uses `backend: ppt-master-native`; hybrid also requires an exact asset backend (or `source-only` for originals). Image-only must use exact image backend and `accept_image_only: true` with genuine user consent. Refer to the visual inventory rules. All assets must be mapped to a visual; required source assets are pinned by hash. No automatic fallback to a different backend.

## Execute and record

```bash
python3 "$S/scripts/infra.py" bootstrap --runtime /absolute/private-runtime
python3 "$S/scripts/infra.py" init --project "$P" --plan /absolute/plan.json
python3 "$S/scripts/infra.py" render-source --project "$P" --slide 1
# Open the returned source.png in the actual host image viewer. Record observations.
python3 "$S/scripts/infra.py" review-source --project "$P" --slide 1 --review-file /absolute/page-review.json
python3 "$S/scripts/infra.py" sample --project "$P" --slide 1 --output /absolute/project/svg_output/01.svg --backend ppt-master-native --provenance 'Actual authoring route' --qa 'Actual pixel review observation' --review delegated --receipts /absolute/receipts.json
python3 "$S/scripts/infra.py" dispatch --project "$P" --slide 2 --worker serial-agent
# Author, render-source, open image and review-source for slide 2.
python3 "$S/scripts/infra.py" record --project "$P" --slide 2 --output /absolute/project/svg_output/02.svg --backend ppt-master-native --provenance 'Actual authoring route' --qa 'Actual pixel review observation'
python3 "$S/scripts/infra.py" verify --project "$P"
# Run original PPT Master quality checker, exporter and postflight for this project.
python3 "$S/scripts/infra.py" render-deck --project "$P" --pptx /absolute/deck.pptx
# Open all returned pages and contact sheets; record review with their digests.
python3 "$S/scripts/infra.py" review-deck --project "$P" --review-file /absolute/deck-review.json
python3 "$S/scripts/infra.py" delivery --project "$P" --pptx /absolute/deck.pptx --postflight /absolute/official.report.json
```

For a failed source review, repair and rerender before recording. For recorded pages, `reopen --project "$P" --slide N --reason ...` invalidates the result and final review; dispatch again (or reaccept sample under same style). Use `block` and `retry` for actual blockers. Any shared resource/plan change requires fresh state. If an image route is explicitly authorized, `assemble-image --project "$P" --output /absolute/new.pptx --ratio 16:9` replaces native export only for that route, then render/review/deliver without postflight. It assembles already generated pictures and does not generate them.

## Review contracts

A source review JSON is `{ "render_id": "actual returned id", "page": PAGE }`. Each `PAGE` has `slide` (integer), `image_sha256` (actual returned image digest), `viewed: true`, `verdict` (`pass`, `fail`, `unjudgeable`), `summary`, `checks`, `issues`. `checks` has exactly `readability`, `hierarchy`, `alignment`, `contrast`, `fidelity`, `style`, `density`, `asset_routing`. Each maps to `{ "verdict":"pass|fail|not-applicable", "observation":"Specific pixel observation" }`. Issues are `{ "severity":"blocker|major|minor", "location":"actual page location", "description":"specific problem", "fix":"owning source correction" }`. A pass cannot coexist with a failed check or major/blocker issue. Visually inspect omitted/misclassified complex elements; do not approve merely from declared scores.

Final deck review is `{ "render_id":"actual id", "contact_sha256":["digests in returned order"], "contact_viewed":true, "rhythm_observation":"specific deck-level finding", "verdict":"pass|fail|unjudgeable", "pages":[PAGE, ...] }`. Each PAGE uses the final deck render, not SVG preview. Inspect the actual screenshots before writing these attestations. `delivery` rejects missing or stale renders, invalid reviews and unmatched official postflight. The script checks file integrity and declarations; it cannot determine whether an agent lied about viewing pixels.

## Asset receipts

```json
{
  "figure":{"visible_checked":true},
  "art":{"visible_checked":true,"backend":"actual locked backend","provenance":"actual generation call/job and method","alpha_report":"/absolute/art-alpha.json","alpha_viewed":true,"alpha_observation":"Specific inspection against light/dark grounds","alpha_preview_sha256":"actual report.preview.sha256"}
}
```

Run `asset_gate.py prepare` and inspect the alpha preview before accepting any generated foreground. The receipt must bind the exact approved transparent asset; the SVG must link or embed its exact bytes. Generated background images need provenance but may be opaque. Do not misrepresent synthetic fixtures as generated artwork. Keep report/source/image bytes stable after review. All commands exit nonzero on failed gates; do not override the state or rewrite evidence to hide failures.
