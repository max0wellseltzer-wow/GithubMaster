---
name: notes-pack
description: "Answers a question from a big uploaded notes file by packing the best ~1,500 tokens of sections, chosen by heading and word match, instead of reading everything. Use when the user uploads a long notes, wiki, docs, journal or markdown file and asks 'what did I write about X', 'find my notes on', 'according to my notes', or a question the file should answer."
---

# Notes pack

Answer from the few sections that matter, and show where they came from.

## Steps

1. Run `python3 scripts/pack.py NOTES.md "the user's question" -t 1500`. It splits on markdown headings (or blocks when there are none), scores sections by question words (heading hits count triple), and prints the best ones in file order with their starting line numbers, up to the token budget.
2. Answer from the packed text only. Cite the line number of each section used.
3. If it prints "no section matches", try synonyms or other words from the question once; if still nothing, say the notes do not seem to cover it. Do not fill the gap from memory without saying so.
4. If the answer looks cut off, raise the budget once (`-t 3000`) or read the neighbouring line range; do not read the whole file.
5. Tag what you say: [CHECKED] if a packed section states it, [GUESS] if you are filling in.

## Limits

- Scoring is word overlap, not meaning; a section phrased with different words can be missed.
- Without a sandbox, ask the user to paste the relevant headings and pick sections by title by hand.
