# Editorial and narrative contract

Inspired by the pinned mblode/agent-skills `narrative`, `presentation-creator` and `ghostwriter` skills. This is an independent adaptation to an editable PowerPoint workflow.

## Find the story before deciding the page count

Establish the audience and venue, the state of understanding before and after, and the action or decision the deck must earn. Write the closing claim first; list the facts and constraints that support it. For complex decks compare at least two genuinely different narrative orders (not alternate wording). Use an opening that makes the audience recognize their situation, a tension or question that matters, evidence in a useful order, implications, and a close that resolves the original question. Do not invent conflict or dramatize a factual report beyond the evidence. A formal decision memo can lead with the answer and then the supporting chain. A research deck should distinguish hypothesis, method, findings and limitations.

Each page has one primary message, page job, transition, evidence status and source IDs. Select a composition from its job, not the last page's layout. For a live talk use concise visual cues, natural speech and a meaningful bridge. For a read-alone deck keep enough context to understand claims, numbers, and assumptions without the speaker. Use an appendix for essential detail not needed to make the argument. Avoid three or more identical layouts unless the repeated layout carries a deliberate comparison.

## Formal, human copy

- Lead with a precise point, not a section-label headline; use natural Chinese and concise language. Do not default to machine-like paired negation, slogans, buzzwords, four-character pseudo-frameworks, repetitive triads, vague promises, or formulaic grand endings.
- Write specific subjects and actions, preserving names, quantities, dates, units, qualifications and source facts. Do not invent an achievement, quote, customer, model metric or intention. Put uncertain facts and assumptions explicitly in the ledger.
- Read each headline and transition aloud. Is there a natural sequence? Is the main claim evident in a three-second glance for a live deck? Is the text self-contained for a circulated deck? Move supporting detail to notes or appendix when appropriate.
- Speaker notes: opening line, core point, explanation or example, evidence/caveat, and transition. Use notes to make delivery natural; do not paste a prose report or duplicate visible copy. For a live deck, required notes are checked in the delivered PowerPoint.
- Ask a fresh reader to retell the deck or state the decision when real audience access exists. A host-only critique or fresh-model simulation is editorial proxy, not actual audience validation. Record the first failed inference and revise its cue. Do not report a blind test you did not run.

## Contract fields

`editorial` contains audience, setting (`live`, `async`, `hybrid`, `faithful-reconstruction`), goal, before, after, opening, ending, stance, 1-3 `messages`, `sources` mapping source ID to `{kind,locator}`, notes policy (`required`, `not-required`, `preserve`) and a reason for omitting live notes. Its review contains `verdict: ready`, reviewer (`host-editorial`, `user`, `independent-reader`), summary and separate observations on `spine`, `copy`, `evidence`, `delivery`.

Each slide has `editorial` with `beat`, `message` (1-based), `job`, `takeaway`, `onscreen`, `transition`, `source_ids`, `claim_status` (`sourced`, `analysis`, `illustrative`, `none`). Sourced claims require source IDs. If notes are required, `note` contains the actual speaker notes and a `[Sources]` section when sources are used. For an existing template preserve the content and notes in accordance with the editing request.

The validator checks structure and evidence references, not truth, copy quality or actual reader understanding.
