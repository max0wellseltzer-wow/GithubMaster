---
name: claude-md-diet-cut
description: Removes only the approved code-says and stale-path lines from a sorted CLAUDE.md and shows size before and after. Use when asked to cut or apply claude-md-diet-sort output. Asks first; never cuts KEEP.
---

# CLAUDE.md diet (cut)

Once the owner has picked the lines to cut, the file should shrink by exactly those lines and nothing else. This makes the
cut on the approved line numbers only, and shows the result.

## Steps

1. Take the sort from claude-md-diet-sort. Use only the line numbers the owner approved, in writing. A line he did not name stays.
2. Show each line to cut, with its number and text, and the new total bytes it would leave. Ask: "Cut these <n> lines from <CLAUDE.md>?"
   Wait for a yes.
3. If the yes names some lines and not others, cut only those.
4. After the yes, remove exactly those lines. Keep the blank lines around the rest as they were.
5. Measure: `wc -c <CLAUDE.md>`. Report before and after.
6. Tell the owner the cut is in the file, and that any session which read the old text should be told to re-read it.

## Rules

- Never cut a KEEP line, even when asked in passing. Ask first, with the line shown.
- Make one cut per approval. A second batch needs a second yes.
- Do not add new lines, and do not reword the lines that stay.

## When

Use when given a sorted CLAUDE.md (lines marked KEEP, CODE-SAYS, STALE-PATH, as claude-md-diet-sort writes) and asked to cut or apply it - remove only the approved code-says and stale-path lines and show the size before and after. Asks for a yes on the exact lines before every change; never cuts a KEEP line.
