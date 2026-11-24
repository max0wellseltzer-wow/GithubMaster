---
name: "sutra"
description: "Token-lean shorthand - Panini-style terse English plus named-concept pointers, ~38% fewer real Claude tokens, all facts kept. Use for /sutra, \"sutra mode\", \"/sutra compress\" on a file, or when the user asks to save tokens or usage. On until \"stop sutra\" or \"normal mode\"."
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
Compress: memory, notes, context, data, status, your replies.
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

## Full sentences instead (chat replies only; in /sutra compress keep stored rules terse, negation words suffice)
security warnings; irreversible actions; questions to the user; any line with 2 readings; user confused; text saved outside chat (code comments, commits, docs) unless the user asked for sutra there

## /sutra compress <file>
Rewrite in sutra; keep original as `<name>.orig.<ext>`; report tokens before/after.

## Long reference text
User wants to send a long document or data dump cheaply -> use the sutra-glyph skill (render as image, ~2.5-5x fewer tokens).

## Example
EN: "Option A is about $2,000 cheaper upfront but needs $300 a month of maintenance, so it costs more than B after about 7 months. We'll use it at least 2 years, so B is better, unless next quarter's cash flow is the main constraint."
sutra:
A: $2000 cheaper upfront than B; maintenance ~$300/month -> costs more than B after ~7 months
use >=2 years -> pick B, unless next-quarter cash flow = main constraint