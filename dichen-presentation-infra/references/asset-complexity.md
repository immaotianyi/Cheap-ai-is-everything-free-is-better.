# Visual complexity and transparent sticker gate

Use the real image tool available in the host; the user's phrase Imagen means the desired image-generation approach, not proof of a particular provider or model. Do not introduce outside image services without permission. Keep text, precise charts, evidence, financial formulas, workflow arrows and meaningful geometry editable. Decorative complexity is not a reason to rasterize data.

## Classify before drawing

For each visual group in each slide, record `type` and `complexity` scores for `contour`, `texture_lighting`, `organic_detail`, `depth`: 0 simple/absent, 1 moderate, 2 complex. Any 2 or total >=3 is high complexity. A simple icon, rectangle, arrow, native chart, text or diagram can stay native. Complex freeform ornament, human/animal, product-like imaginary 3D form, material, soft shadow, natural texture, multi-layer artwork, intricate silhouette or editorial illustration should be actual generated imagery if not a real source asset. Do not use low-quality SVG paths to fake these. Judge semantically; a data-heavy diagram can be complex and still must remain native. Exact logo, research figure, screenshot, real product photo or other evidence must use a real authorized source, never a similar generated picture. Select low complexity decorative visuals case by case. Full-bleed decorative backgrounds may remain opaque but separate from native content. Generated foreground illustrations and stickers require transparent alpha.

Example roster for a hybrid page:

```json
{"assets":[{"id":"hero","kind":"generated","path":"/absolute/art.png","alpha_required":true}],"visuals":[{"id":"heading","type":"text","route":"native","reason":"Editable conclusion","complexity":{"contour":0,"texture_lighting":0,"organic_detail":0,"depth":0}},{"id":"hero-art","type":"sticker","route":"generated","asset_id":"hero","reason":"Complex reflective 3D material","complexity":{"contour":2,"texture_lighting":2,"organic_detail":0,"depth":2}}]}
```

Types: `text`, `data`, `diagram`, `simple_geometry`, `factual_asset`, `illustration`, `sticker`, `background`. Routes: `native`, `original`, `generated`, `full-slide-image` (last only for explicit image-only route). Every planned asset is mapped to the visual inventory. Image-only mode requires the explicit editability waiver. The software validates declared scores and required routes, not the model's subjective classification. Review actual image and slide to catch omitted or mislabeled elements.

## Generate, extract and inspect

Use actual image generation with transparent background if the host supports it; request isolated subject, no text, no watermark, controlled lighting, perspective, style, and safe margins. When native transparency is unavailable, explicitly request a solid saturated chroma key absent from the subject (e.g. #00FF00 or #FF00FF). Use approved reference images to constrain style; do not generate factual evidence. Save original bytes. Crop actual alpha or remove the chosen chroma key, using the helper:

```bash
python3 "$S/scripts/asset_gate.py" prepare --input /absolute/raw.png --output /absolute/art.png --report /absolute/art-alpha.json --method native-alpha
# alternative for a deliberate saturated key, not arbitrary white backgrounds
python3 "$S/scripts/asset_gate.py" prepare --input /absolute/raw-key.png --output /absolute/art.png --report /absolute/art-alpha.json --method chroma-key --key '#00FF00'
```

The helper creates a cropped, padded alpha PNG and a separate light/dark composite inspection image, plus hashes and alpha statistics. It does not create art. It rejects fully opaque/empty images, no alpha, and insufficient visible/transparent pixels. Chroma extraction is conservative; visually inspect edges, hair, shadows, holes, halo, color spill, remaining key patches and cropping. If the result fails, regenerate or use a proper authorized editing/matting tool and re-run native-alpha preparation. Never treat an opaque white picture or a transparent PNG container with opaque pixels as a cutout. Do not sacrifice meaningful semitransparency or remove subject colors. Avoid unnecessary upscaling.

Bind the alpha report, its preview digest, the actual viewed result and a specific visual observation in the per-asset receipt. Place the exact accepted PNG as an independent image in SVG (local link or embedded identical bytes); the gate verifies placement reference and file digest. Native text and quantitative marks remain separate; visual inspection ensures correct appearance. If upstream postprocessing changes image bytes, reroute through an explicit new plan/receipt and validate fidelity rather than bypass. Full background images do not require alpha. Original user assets should remain unchanged unless an authorized crop is separately recorded.
