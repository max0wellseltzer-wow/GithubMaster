---
name: big-file-reading
description: "Reads long uploaded files or pasted text cheaply: outline first, then only the needed line ranges in windows of 400 lines or fewer, locating by search and never re-printing text already in the chat. Use when the user uploads a big file, log, book, transcript, codebase file or long paste, or says 'find where', 'what does section X say', 'summarize this huge file'."
---

# Big file reading

Never load a whole long file into the chat. Find, then open.

## Steps

1. Outline first: `python3 scripts/outline.py FILE` prints headings, defs and classes with line numbers and the total line count. (No sandbox? Ask the user for the table of contents or scan the first 80 lines.)
2. Pick the ranges the question needs. Read only those, at most 400 lines per window (`sed -n 'A,Bp' FILE` or a short Python slice).
3. To locate something, search instead of reading: `python3 scripts/find.py "regex" FILE -C 20 -m 5` prints each hit with about 40 lines around it (20 before, 20 after); `-i` ignores case. Hits inside an earlier hit's window are merged.
4. If a window did not answer it, narrow the search and read the next window. Do not widen to "the whole file".
5. Never re-print text already in the chat. Point to it by line number ("lines 120-140 above") and quote only the few lines the answer rests on.
6. Say which ranges you read and which you did not. A claim about unread parts must be tagged as a guess.

## Limits

- The outline recognises markdown headings, def/class/function-style lines and ALL-CAPS titles; plain prose has no outline, so search by words instead.
- Binary files, PDFs and images need text extracted first.
