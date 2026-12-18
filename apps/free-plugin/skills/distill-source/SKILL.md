---
name: distill-source
description: "Distills a long pasted or uploaded source into at most 10-12 bullets that are verbatim quotes, then checks every quote against the source and drops made-up ones. Use when asked to summarize, extract key points, pull quotes, or 'what does this say' from a long file."
---

# Distill a source into checked quotes

Rule: nothing is paraphrased. Every bullet is a line or sentence copied from the source. A quote not in the source is reported as made up and is not used.

## Steps

1. Get the source as a file (upload, or save the pasted text to `source.txt` in the sandbox). Read it in parts if long.
2. Pick at most 10-12 lines that carry the point. Copy each exactly, one per line, into `quotes.txt`. No ellipses inside a quote, no fixes to spelling.
3. Check them:
   `python3 -I scripts/check_quotes.py source.txt quotes.txt`
   It prints `OK` or `MADE UP` per quote (whitespace and curly quotes are ignored when matching) and exits 1 if any is made up.
4. Drop or re-copy every MADE UP line, re-run until exit 0.
5. Reply with the checked quotes, and say "n of m quotes found verbatim". Add a one-line note of what the source does not cover.

## Limits

- Matching proves the words exist in the source, not that the quote is fair out of context. Keep enough of the sentence.
- If the source is not a file you can read (a page you only remember), say so; do not quote it.
