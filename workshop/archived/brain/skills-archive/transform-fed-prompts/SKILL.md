---
name: transform-fed-prompts
description: Turn a document Max feeds in (an idea list, a pasted article, a cross-pollination catalogue, a transcript digest) into ranked, competing candidates - split it into bullet, numbered and paragraph items with their heading, collapse near-duplicates by word-shingle Jaccard, then score each on concreteness (numbers, file names, identifiers, quoted strings), action (a build or measure verb, a stated outcome) and novelty (1 - TF-IDF cosine to the closest skill name and description in the library, which is named), ranked by the sum of z-scores. Use this whenever Max pastes or points at a document and says "make skills from this", "what is worth doing in here", "turn this into prompts or candidates", or a long idea list must be triaged before building. Pairs with fascination-forge, skill-foundry, novelty-meter and effort-relief.
---

# transform-fed-prompts

Catalogue name: `transform-fed-prompts` (#28; #27 in the 2026-10-13 doc, "your CROSS_POLLINATION_PROMPTS method, as a skill").

## The problem

CATALOG_JUDGED.md row 28 (2026-10-16) is PARTIAL. effort-relief, living-prompt and fascination-forge work on one ask at a time. Nothing ingests a whole fed document and makes its items compete. On 2026-10-16 the parent session judged a 168-row catalogue by hand. The real run on that day over CROSS_POLLINATION_SKILLS_2026-10-13.md, with the live library as reference, gave **166 candidates after merging**, and the top item was `gated-divergence` (concreteness 3.0, novelty 0.88, closest skill candidate-then-gate). That is the same item the human judgement marked "Medium value". Items whose closest skill is the item itself (for example time-loop-self-consistency) score low novelty and sink.

## Procedure

1. Run on the document with the library for novelty: `python fed_candidates.py DOC.md --library C:\Users\Max\.claude\skills --top 20`.
2. Take the top items to skill-foundry (dry run) or fascination-forge. Items marked `xN` were said N times in the document.
3. Low-novelty items: read the named closest skill before building anything.

## Tool

```
python fed_candidates.py DOC.md [--library SKILLS_ROOT] [--top 15] [--json]
python fed_candidates.py --selftest
```
Output: `1. +8.01 C3.0 A0.7 N0.88  13. gated-divergence (P6) ...  [closest: candidate-then-gate]`.

Selftest: 8 checks (items split and a short line dropped, a near-duplicate with Jaccard 0.62 collapsed, the concrete item first, the library duplicate last, the vague item last without a library, low novelty names its skill, heading kept, no library gives novelty 1). **Planted 1, caught 1 after one fix.** The first sweep's plant (dedupe threshold 0.5 raised to 0.99) SURVIVED, because the fixture's duplicate was word-identical. The fixture now has a near-duplicate, and the plant is caught.

## Limits

The scores are lexical. A clever item written in plain words scores low on concreteness. The weights are equal z-scores, a judgement call.

Pairs with fascination-forge, skill-foundry, novelty-meter and effort-relief.

## Provenance

`skill-foundry dry run 2026-10-16: transform-fed-prompts: PASSES ALL GATES`. Finder top hit: novelty-meter, norm 0.41.
