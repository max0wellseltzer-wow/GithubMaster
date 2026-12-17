---
name: indra-corpus
description: "Turns a large body of uploaded material (notes, papers, chat exports, drafts) into a tested layered indra memory that fits in a chat, using a bundled script to split, de-duplicate and batch the files. Use when the user uploads long material and wants Claude to remember, carry or work across it."
---

# indra-corpus

Proven on a 627k-token physics corpus (129 documents): full memory 88.6k real Claude tokens answered 40/42 and ~35/36 on two independent quizzes; the 16.4k-token always-loaded core answered ~24/36 and never invented an answer. Budget in real Claude tokens: public tokenizers undercount markdown by ~1.45x. Steps below; each was needed.

Free plan: zip the files (20 files per chat cap), start with `--batch 15000`, keep the quiz small and optional, and expect the job to span several 5-hour sessions.

Chat limits: this is a long job. Work in batches across turns (or across chats, carrying the partial `l2.md`), tell the user how far along you are, and never claim to have read a document you did not read. If the material is under ~100k tokens, skip the script and just read it and write the memory with the indra skill.

## 1 Prepare (script, minutes)
Material is uploaded to the sandbox. Run `python3 scripts/corpus.py OUT FILES... [--split REGEX]`.
It splits files into documents (default separator: "New file" markers; set `--split` for others, or pass one file per document), removes exact duplicates, clusters versions (>=60% overlap; the latest is kept, older ones listed), and writes reading batches of ~34k tokens (`--batch N` to change). Tested: 627k -> 296k tokens with nothing lost (old versions stay in docs/). Without tiktoken it counts about 4 characters per token, so batches come out larger in real tokens; pass a smaller `--batch` (about 20000) in that case.
Tell the user the counts before reading.

## 2 Detail layer L2 (one batch at a time)
Read the batches one after another, in order (no parallel readers). Read every document in the batch manifest fully and write one entry per document:
```
[dNNN] <title> (versions: <ids>)
kind: ... | status: current / superseded by / partly retracted
claims: one terse sutra line each; the document's own labels and verdicts; every number, symbol, equation verbatim
retracted/changed: `X was Y because Z` for every retraction or correction
open: problems it names
```
Size: ~10-20% of source for dense technical text, ~6-8% for prose. When trimming, drop adjectives and secondary numbers, never names or reasons (tested: the only losses were a convention's name and a reason, both cut while trimming). Scripts/code: 2-4 lines each: what it checks, key numbers, asserts that cannot fail.
Append entries to `l2.md` after each batch and give the user the file to keep; do not rewrite earlier entries.

## 3 Core L0 + L1
From all of L2 plus the latest authoritative document, write `hot.md`:
- L0: one line, what it is now
- L1: legend; current state; status of each named claim with its deciding number and doc id; full retraction register; open items; which doc is authoritative where they conflict
- digest: one line per L2 entry with its single most-asked result, number verbatim. This is what makes the core useful: without it a 6.4k core scored 9/36 on held-out questions (corrected key); with it (16.4k) 19/36 strict, ~24/36 hand-checked
- index: topic -> doc ids
Budget: state it in tokens and measure. Current state must be in the core, not L2.

## 4 Prove it (quiz)
Write ~12 questions per 3-4 raw documents, from the raw documents only, as JSON: `{"q","a","must":[[alternatives]...],"source","quote"}` (numbers, verdicts, retractions, why). Include unanswerable ones. Then answer each from the core only, and from the full memory (core + L2 + index), in a fresh chat if the user can (a reader that saw the raw documents is not a fair test). Grade with keyword groups, then hand-check every miss (graders miss correct paraphrases). Report: tokens and score per layer, and what was lost.

## 5 Question time (when files can be searched)
Do not paste memory.md for lookups: build a ~1-2.5k-token context per question from the raw docs + memory with `scripts/focus.py` from the longrun skill (if the longrun skill is loaded, run its scripts/focus.py; otherwise ask Claude to load the longrun skill first) (section search, verbatim). Tested (corrected key): readers 33-35/36 from 0.9-2.4k-token contexts vs 33/36 for the 88.6k full memory (a tie, at ~6-8x lower cost). Keep the core for orientation and cross-document totals.

## 6 Deliver
Give the user to download: `hot.md` (paste or upload in every chat), `memory.md` = hot + L2 + index (for history and exact numbers), the docs/ folder, results. Update later with the indra skill: edit in place, old value into `was`.

## Not for
Images of number-dense or equation-dense material: digits fail first (see sutra-glyph for its limits).

## scripts/corpus.py
`python3 scripts/corpus.py OUTDIR FILE [FILE...] [--split REGEX] [--batch 34000]`. Outputs in OUTDIR: `docs/NNN_slug.(md|py)`, `index.tsv`, `clusters.tsv`, `manifests/batchN_kind.txt`, `stats.txt`.
