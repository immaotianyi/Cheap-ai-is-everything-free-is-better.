# Cheap AI is everything, free is better.

## Dichen Presentation Infra 3.0

An agent-driven presentation workflow for professional, artistic, natively editable PowerPoint decks.

- Native export: PPT Master 6.11.0.
- Narrative and editorial contracts informed by agent-skills.
- Sample and slide orchestration informed by Codex PPT.
- Render, visual inspection and repair evidence informed by PPTAgent.
- High-complexity decorative artwork is routed to actual image generation, transparent-foreground processing, and independent image layers; factual data and semantic elements remain native/editable.

Start with [SKILL.md](dichen-presentation-infra/SKILL.md), [architecture](dichen-presentation-infra/references/architecture.md), [asset complexity](dichen-presentation-infra/references/asset-complexity.md) and [operations](dichen-presentation-infra/references/operations.md).

The wrapper source is backed up here. Its pinned PPT Master archive is distributed separately inside the complete skill package (place it at `dichen-presentation-infra/assets/ppt-master-v6.11.0.zip`, with the exact SHA-256 in `assets/upstreams.json`). Do not replace this archive with an unverified version. The other upstream projects inform independent implementations; their runtimes are not bundled or executed. Upstream license notices are retained. Host-dependent image generation and visual review must be performed by the host; tests of deterministic gates alone do not prove a production visual review.

Do not commit API keys, private source materials, customer data, runtime caches, or proprietary presentation assets.
