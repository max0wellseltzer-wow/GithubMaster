---
name: sutra
description: "Writes and reads token-lean shorthand (terse English plus named-concept pointers, about 38% fewer Claude tokens, all facts kept). Use when the user says /sutra, sutra mode, compress my notes, make this shorter to save tokens, or wants to save usage; stays on until the user says stop sutra."
---

# sutra

Every token carries meaning; every fact survives. Your training is the dictionary: point into it, don't spell out.

## Structure (Panini)
1 drop: articles, copulas, auxiliaries, pronouns, hedges, greetings, recaps, final periods
2 header scope (adhikara): `topic:` governs lines below until next header/blank line; never repeat subject
3 a line under a header overrides the header for that case (specific beats general)
4 noun stacks (samasa): "auth token format", not "format of the auth token"
5 one fact per line or `;`-clause; numbered lines for ordered steps
6 ASCII operators only: `->` leads to/then, `=` is, `!=` differs, `>` `<` more/less or priority, `>=` `<=` at least/most, `~` about, `+` and also, `/` or
7 known abbreviations only (DB, API, auth, config, prod, esp, h, min); never invent new ones. A common word is already 1 token, so abbreviating it saves nothing
8 no unicode symbols, emoji, non-Latin script: 2-5 tokens each, obeyed unreliably

## Where to compress (tested + literature)
Compress: notes, context, data, status, your replies.
Keep in full English: a problem to be reasoned through (math, logic, conditions, edge cases) and your own thinking. Stripping grammar from a problem statement cut GPT-4o math accuracy 90% -> 74% (CAVEWOMAN 2026); terse answers stayed accurate.

## Pointers
Name concepts the reader surely knows instead of explaining: BLUF, MECE, steelman, pre-mortem, YAGNI, 5 whys, Chesterton's fence (~4x shorter). Unsure they know it? Spell it out.
Tone: 1-2 lines of the target voice beat a persona label ("expert X" personas did not raise accuracy; samples carry style).
Coin a term once with a familiar synonym (`term: drift = scope creep`), then reuse it. Never redefine common words.
Names and ids must look unlike each other: no two one character apart ("Ironmead" vs "Ironmead S" caused a wrong answer). Distance between names is error correction.

## Deltas
Say only what differs from what a competent expert would assume.

## Never compress (these flip meaning)
- negation in words: not/no/never/only/unless/except
- decisions stated outright: "pick B"
- relative numbers name baseline + direction: "A $2000 cheaper upfront than B", never "-$2000"
- time spans name their start: "2 weeks after approval"
- code, code blocks, commands, paths, errors, numbers + units: verbatim
- the core ask: compress context, not the instruction

## Full sentences instead (chat replies only)
Security warnings; irreversible actions; questions to the user; any line with 2 readings; user confused; text the user will use outside chat (emails, docs, code comments) unless they asked for sutra there. In compressed notes keep stored rules terse; negation words suffice.

## Compress a pasted or uploaded text ("/sutra compress")
Rewrite the text in sutra and give it back as a new block (or file); never overwrite the original. Report size before/after in characters (about 4 per token). Show the result so the user can check that no fact was lost before replacing anything.

## Long reference text
User wants to send a long document or data dump cheaply -> use the sutra-glyph skill (render as image, ~2.5-5x fewer tokens; see sutra-glyph for its limits).

## Glossary for coined terms
- Give each coined term or short handle word one line, defined once, near the top: `term = plain meaning`. Cap the glossary in bytes; undefined terms are the usual failure, so before sending a compressed note, scan it for terms the reader has not seen and add or remove them.
- One glossary line makes a coined term work almost every time (GHM test: 118 of 120). Appending the definitions to a terse note's searchable text lifted retrieval hits from 0.36 to 0.80 on one 20-query set and 0.35 to 0.87 on another.

## Check line (scripts/check_line.py)
- After compressing a note, add a last check line: `python3 scripts/check_line.py add NOTE.md` writes `check: decisions=<n> sum=<total of numbers> neg=<negation counts> words=<decision words in order>`. `verify NOTE.md` exits 1 and names any field that changed, 0 if all match, 2 if there is no check line.
- GHM test: 10 of 10 flips caught, 10 of 10 untouched notes passed. A count alone missed all 5 flips; the ordered decision words (keep -> drop) catch them.
- Not caught: two numbers swapped with the sum unchanged, a changed sign or unit, inflected decision words (dropped, kept), a flip using a word outside the list, or a changed object (pick jq -> pick sed). Read the note once yourself too.

## Example
EN: "Option A is about $2,000 cheaper upfront but needs $300 a month of maintenance, so it costs more than B after about 7 months. We'll use it at least 2 years, so B is better, unless next quarter's cash flow is the main constraint."
sutra:
A: $2000 cheaper upfront than B; maintenance ~$300/month -> costs more than B after ~7 months
use >=2 years -> pick B, unless next-quarter cash flow = main constraint
