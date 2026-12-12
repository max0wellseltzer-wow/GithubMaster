---
name: knuth-plass-split
description: Plan how to cut a long text file (a transcript digest, findings file or JSONL log) into reader chunks the way TeX breaks a paragraph - every line end is a possible break with a penalty (0 before a heading, 10 after a blank line, 40 after a sentence or record end, 200 mid-paragraph), each chunk costs 1000 * squared relative deviation from the target size, chunks over a max are forbidden, and dynamic programming finds the cheapest split overall; the greedy fill-to-target split is scored the same way beside it. Prints line ranges, sizes and first lines; writes nothing. Use this whenever a file is too big for one subagent or one read and must be split for parallel readers, when Max asks to "split this into N parts", before fanning out transcript-miner or deep-mine readers, or when greedy splits cut sections in half. Pairs with transcript-miner, broadcast-spawn and token-thrift.
---

# knuth-plass-split

OUT THERE extra (typesetting).

## The pitch [IMAGINED]

Knuth and Plass made TeX break lines by minimising the "badness" of the whole paragraph at once instead of filling each line greedily. That is why TeX paragraphs look even. Splitting a long file for parallel readers is the same problem at a larger scale.

## The mechanism [REAL]

A 1-D optimal segmentation DP. `best[j] = min_i best[i] + badness(size(i..j)) + penalty(break at j)`, with a max-size window. A real run on 2026-10-16 split CROSS_POLLINATION_SKILLS_2026-10-13.md (285 lines) into 3 chunks of about 12,000 characters. Each chunk starts at a `##` section heading (lines 1, 106, 217). Cost was **4.1, against 245.2 for greedy**, whose cuts land mid-section. On 2026-10-16 the parent session split transcripts for subagents by hand, and readers got sections cut in half.

Closest live skills and why they differ: token-thrift and squash shrink text; they do not partition it. interval-merge works on intervals that already exist. No skill optimises break points. metaphor.py: BUILD.

## Procedure

1. Pick a chunk size your readers can hold, for example 40,000 characters, and a hard max.
2. `python kp_split.py BIG.md --target 40000 --max 60000` prints the plan. Give each reader one line range.
3. If the cost is far below greedy, the DP found the natural seams. If not, the file has no structure; any split will do.

## Tool

```
python kp_split.py FILE [--target 40000] [--max 60000] [--json]
python kp_split.py --selftest
```
Output: `chunk 2  lines 106-216  11583 chars | ## IV. NON-LIFE PHYSICAL ...` and `3 chunks, cost 4.1 (greedy would cost 245.2 in 3 chunks)`.

Selftest: 7 checks (full coverage with no overlap, every cut before a heading, 3 chunks at a third, DP cost <= greedy, greedy cuts mid-section on unequal sections, max size respected, an oversized line gets its own chunk). **Planted 1, caught 1.** Pricing heading breaks like mid-paragraph breaks failed the heading check.

## Limits

Sizes are characters, not tokens (about 4 characters per token for English). The penalties are judgement calls. The DP is O(lines x window), so a 100k-line file with a large max is slow.

Pairs with transcript-miner, broadcast-spawn and token-thrift.

## Provenance

`skill-foundry dry run 2026-10-16: knuth-plass-split: PASSES ALL GATES`. Finder top hit: welford-stats, norm 0.18. It replaced a first extra, change-ringing (plain-hunt test orders), which passed the gate but duplicated the newly built riffle-order in L_code_tests, so it was not built.
