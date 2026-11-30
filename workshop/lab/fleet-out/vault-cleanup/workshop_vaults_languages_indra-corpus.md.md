I found no broken links and no tag problems. The note has four claims that don't match the repo, and several passages repeat other notes. The diff is at the end.

## Links (every reference checked)
| Reference in note | Target | Status |
|---|---|---|
| "longrun skill's focus.py" (indra-corpus.md:39) | `workshop/vaults/languages/longrun.md` has the script under `## scripts/focus.py` (longrun.md:52). There is no `scripts/focus.py` file in this folder, so the script exists only inside that note (longrun.md:53 says "Write this to `focus.py`"). | OK, works as written |
| "the indra skill" (:42) | `workshop/vaults/languages/indra.md` | OK |
| "sutra-glyph limits" (:45) | `workshop/vaults/languages/sutra-glyph.md`, `## Limits` at :25 | OK |

I could not list the folder, so I checked by opening each linked file directly. There may be other notes in the folder that I did not see (NOT CHECKED).

## Tags
The note has no tags, only `name` and `description` in its frontmatter (:1-4). The three notes in the folder that I read are the same: indra.md:1-4, longrun.md:1-4, sutra-glyph.md:1-4. Nothing to fix.

## Text that repeats another note
- **Tokenizer sentence (:8)** repeats longrun.md:38 ("Count with the free count_tokens endpoint… markdown x1.5"). The diff replaces it with a pointer to longrun.
- **Digest results (:31)** repeat indra.md:32 and longrun.md:21. The numbers also disagree: this note says the core without the digest scored **9/36**, but indra.md:32 says **8/36**. I couldn't tell which is right (NOT CHECKED), so the diff keeps this note's figure and adds a pointer to indra.
- **"Current state must be in the core, not L2" (:33)** repeats indra.md:31. The diff replaces it with a pointer.
- **Step 5 (:39)** repeats longrun.md:17. The diff shortens it to a pointer with the repo's numbers.

## Claims that no longer match the repo
1. **Tokenizer ratio (:8): "~1.45x".** The repo says x1.5 (longrun.md:38), ~1.47x (sutra-glyph.md:9) and uses `* 1.5` in focus.py (longrun.md:70).
2. **focus.py results (:39): "readers 33-35/36 from 0.9-2.4k-token contexts".** The repo says 33/36 at ~1.1k and 34/36 at ~2.6k (longrun.md:17, :57-58). Note that these repo figures measure whether the answer is in the context; only the 88.6k full memory is reported as "with readers". The "~6-8x lower cost" claim does not appear anywhere I read (NOT CHECKED).
3. **"the latest is kept" (:12, :51).** The script keeps `max(m)`, the highest document number (:93, :98, :106), not the newest by date. longrun.md:20 warns that "File numbers are not dates".
4. **Docstring output name (:54): `manifests/batchN.txt`.** The script actually writes `manifests/batch{i}_{kind}.txt` (:108).

Two more numbers I could not verify: "627k -> 296k" (:12) and "~6-8%/10-20%" (:24) (NOT CHECKED). Also, the script's `--batch` is counted with o200k or len/4 (:61-62), not real Claude tokens, so a 34k batch is roughly 50k real tokens if the ~1.5x ratio holds. I left that unchanged.

## Diff
```diff
--- a/workshop/vaults/languages/indra-corpus.md
+++ b/workshop/vaults/languages/indra-corpus.md
@@ -5,11 +5,11 @@
 
 # indra-corpus
 
-Proven on a 627k-token physics corpus (129 documents): full memory 88.6k real Claude tokens answered 40/42 and ~35/36 on two independent quizzes; the 16.4k-token always-loaded core answered ~24/36 and never invented an answer. Budget in real Claude tokens: public tokenizers undercount markdown by ~1.45x (count_tokens API is free). Steps below; each was needed.
+Proven on a 627k-token physics corpus (129 documents): full memory 88.6k real Claude tokens answered 40/42 and ~35/36 on two independent quizzes; the 16.4k-token always-loaded core answered ~24/36 and never invented an answer. Budget in real Claude tokens (how to count: longrun, "Measure honestly"). Steps below; each was needed.
 
 ## 1 Prepare (script, minutes)
 Write the script at the end to `corpus.py`; run `python3 corpus.py OUT FILES... [--split REGEX]`.
-It splits files into documents (default separator: "New file" markers; set `--split` for others, or pass one file per document), removes exact duplicates, clusters versions (>=60% overlap; the latest is kept, older ones listed), and writes reading batches of ~34k tokens. Tested: 627k -> 296k tokens with nothing lost (old versions stay in docs/).
+It splits files into documents (default separator: "New file" markers; set `--split` for others, or pass one file per document), removes exact duplicates, clusters versions (>=60% overlap; the highest-numbered document is kept, others listed - file numbers are not dates, so check which version is current), and writes reading batches of ~34k o200k-estimated tokens. Tested: 627k -> 296k tokens with nothing lost (old versions stay in docs/).
 Tell the user the counts before reading.
 
 ## 2 Detail layer L2 (parallel readers)
@@ -28,15 +28,15 @@
 From all of L2 plus the latest authoritative document, write `hot.md`:
 - L0: one line, what it is now
 - L1: legend; current state; status of each named claim with its deciding number and doc id; full retraction register; open items; which doc is authoritative where they conflict
-- digest: one line per L2 entry with its single most-asked result, number verbatim. This is what makes the core useful: without it a 6.4k core scored 9/36 on held-out questions (corrected key); with it (16.4k) 19/36 strict, ~24/36 hand-checked
+- digest: one line per L2 entry with its single most-asked result, number verbatim. This is what makes the core useful: without it a 6.4k core scored 9/36 on held-out questions (corrected key); with it (16.4k) 19/36 strict, ~24/36 hand-checked (format: indra, "Big memories")
 - index: topic -> doc ids
-Budget: state it in tokens and measure. Current state must be in the core, not L2.
+Budget: state it in tokens and measure. Current state goes in the core (indra, "Big memories").
 
 ## 4 Prove it (independent quiz)
 Quiz-makers who never see the memory each read 3-4 raw documents and write ~12 questions as JSON: `{"q","a","must":[[alternatives]...],"source","quote"}` (numbers, verdicts, retractions, why). Fresh readers answer from: core only; full memory (core + L2 + index). Grade with keyword groups, then hand-check every miss (graders miss correct paraphrases). Report: tokens and score per layer, and what was lost.
 
 ## 5 Question time (when files can be searched)
-Do not attach memory.md for lookups: build a ~1-2.5k-token context per question from the raw docs + memory with the longrun skill's focus.py (section search, verbatim). Tested (corrected key): readers 33-35/36 from 0.9-2.4k-token contexts vs 33/36 for the 88.6k full memory (a tie, at ~6-8x lower cost even with caching). Keep the core for orientation and cross-document totals.
+Do not attach memory.md for lookups: build a ~1-2.5k-token context per question from the raw docs + memory with the longrun skill's focus.py (usage and results: longrun, section 2; answer key in context 33/36 at ~1.1k, 34/36 at ~2.6k vs 33/36 for the 88.6k full memory). Keep the core for orientation and cross-document totals.
 
 ## 6 Deliver
 `hot.md` (attach every session), `memory.md` = hot + L2 + index (attach for history and exact numbers), the docs/ folder, results. Ask before saving anything as the user's memory. Update later with the indra skill: edit in place, old value into `was`.
@@ -48,10 +48,10 @@
 ```python
 #!/usr/bin/env python3
 """corpus.py: prepare a large text corpus for an indra memory build.
-Splits files into documents, removes exact duplicates, clusters versions (>=60% 5-word-shingle overlap; latest = representative),
+Splits files into documents, removes exact duplicates, clusters versions (>=60% 5-word-shingle overlap; highest id = representative),
 and writes reading batches sized for parallel readers.
 Usage: python3 corpus.py OUTDIR FILE [FILE...] [--split REGEX] [--batch 34000]
-Outputs in OUTDIR: docs/NNN_slug.(md|py), index.tsv, clusters.tsv, manifests/batchN.txt, stats.txt"""
+Outputs in OUTDIR: docs/NNN_slug.(md|py), index.tsv, clusters.tsv, manifests/batchN_(md|py).txt, stats.txt"""
 import argparse, os, re, hashlib
```
