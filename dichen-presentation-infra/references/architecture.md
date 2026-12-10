# Architecture and provenance

## Integration contract

ChatGPT is the orchestrator; PPT Master 6.11.0 is the unmodified native authoring/export runtime. The wrapper is a separate operational layer that can be used with the same tools in Chat where execution is available. It neither installs itself into a user's account nor grants filesystem, image-generation, or subagent capabilities.

| Capability | Implementation decision | Evidence |
|---|---|---|
| Editable text, vector geometry, chart/table, template/masters | Preserve PPT Master and its official route/quality gates; check feature-specific dependencies | https://github.com/hugohe3/ppt-master/blob/main/skills/ppt-master/SKILL.md |
| Sample calibration, backend locking | Adopt in independent wrapper; do not switch mid-run | https://github.com/ningzimu/codex-ppt-skill/blob/781c3cc1a29fe91bda3392b684d104a13342dace/skills/codex-ppt/docs/outline-style-and-sample.md |
| Slide job manifests, dispatch/result, hashes and blockers | Independent job state machine, atomic locked JSON, immutable plan and input/output hashes | https://github.com/ningzimu/codex-ppt-skill/blob/781c3cc1a29fe91bda3392b684d104a13342dace/skills/codex-ppt/scripts/record_slide_result.py |
| Required source asset fidelity | Bind original file and SHA-256 to page; require visual verification of actual use; for native use an actual picture or verified native data | https://github.com/ningzimu/codex-ppt-skill/blob/781c3cc1a29fe91bda3392b684d104a13342dace/skills/codex-ppt/docs/user-supplied-assets.md |
| Backend selection and provenance | Check actual tool availability, lock identity and method; never infer model or silently downgrade | https://github.com/ningzimu/codex-ppt-skill/blob/781c3cc1a29fe91bda3392b684d104a13342dace/skills/codex-ppt/docs/backend-selection.md |
| Visual style library | Use curated independent style directions, not blindly copy another deck | https://github.com/ningzimu/codex-ppt-skill/blob/781c3cc1a29fe91bda3392b684d104a13342dace/skills/codex-ppt/docs/style-library.md |
| Full-slide picture deck | Optional route only; independent local picture assembly, explicit loss of editability | https://github.com/ningzimu/codex-ppt-skill/blob/781c3cc1a29fe91bda3392b684d104a13342dace/skills/codex-ppt/scripts/assemble_ppt.py |

PPT Master archive is sourced from the user's uploaded distribution. The wrapper records its SHA-256; no specific upstream Git commit can be inferred merely from the version string. Official license, sponsor notices and integrity gate remain untouched. Codex PPT source was inspected via GitHub at the fixed commit above; the environment could not fetch the full clone. Its actual backend scripts, chroma-key remover and worker dispatcher are not vendored or executed. Our implementation does not require its runtime, API keys or provider subscriptions.

## Trust boundaries

Source facts and calculations are evidence, not generative art. Use real original figures, charts, screenshots and brand assets. For an AI-generated background use a separate, non-semantic layer and keep content native. If required asset mapping cannot be established, block the affected page. A recorded backend label is a provenance attestation, not cryptographic proof of a provider call. Do not claim automatic subagent concurrency, image generation, exact model or visual quality without direct evidence. No silent fallback to image-only, fake chart data, flattened pages or generated text in quantitative diagrams. Keep private files local unless the user authorizes disclosure to a selected backend.

## Upgrade policy

Freeze bundle versions and hashes for each run. When upstream changes, inspect the diff and license; validate the official integrity guard and rerun native, hybrid, image, negative-state and render tests before adopting. Do not overwrite upstream files to suppress a failure. Keep wrapper version separate from upstream versions. For missing optional dependencies disclose the precise unsupported route; do not treat optional modules as verified.

## Version 3 integration

- `mblode/agent-skills` at `6e591042c56b80dab013822d4d17f4cb0d143dcc`: inspected [narrative](https://github.com/mblode/agent-skills/blob/6e591042c56b80dab013822d4d17f4cb0d143dcc/skills/narrative/SKILL.md), [presentation-creator](https://github.com/mblode/agent-skills/blob/6e591042c56b80dab013822d4d17f4cb0d143dcc/skills/presentation-creator/SKILL.md) and [ghostwriter](https://github.com/mblode/agent-skills/blob/6e591042c56b80dab013822d4d17f4cb0d143dcc/skills/ghostwriter/SKILL.md). Adopt their narrative spine, slide job, speaker notes, reader-specific copy and review ideas, not the Marp/HTML output route. `editorial.py` validates operational contracts; editorial quality is a host judgment.
- `icip-cas/PPTAgent` at `9dacac53ac9ef39346461063df729396551d929e`: inspected [entrypoint](https://github.com/icip-cas/PPTAgent/blob/9dacac53ac9ef39346461063df729396551d929e/skills/pptagent/SKILL.md), [core](https://github.com/icip-cas/PPTAgent/blob/9dacac53ac9ef39346461063df729396551d929e/skills/pptagent/scripts/pptagent_runtime/core.py) and [visual review](https://github.com/icip-cas/PPTAgent/blob/9dacac53ac9ef39346461063df729396551d929e/skills/pptagent/scripts/pptagent_runtime/visual.py). Adapt mandatory source and exported deck pixel-review, source/shared/artifact hash invalidation, severity and review records in `visual_review.py`; retain PPT Master's converter rather than adding the HTML-to-PPTX runtime.
- User-requested visual complexity gate in `asset_gate.py`: enforce native semantic objects, originals for fidelity, generated art for complex decorations, actual alpha validation and light/dark review. The local chroma-key implementation is independent and does not execute upstream Codex PPT scripts. No external image API is bundled or required for deterministic checks.

All three additional upstream projects are MIT; their licenses are included. Only PPT Master is executed as an upstream runtime. All other integrations are independent adaptations based on inspected sources. State schema v3 requires a new plan; old v1/v2 state cannot be treated as v3 delivery evidence. Native rendering in the current wrapper uses CairoSVG for source previews and LibreOffice/PyMuPDF for actual exported PPTX; cross-client PowerPoint pixel equivalence remains unverified.
