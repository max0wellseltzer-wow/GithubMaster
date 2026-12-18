---
name: paste-trim
description: "Shrinks pasted logs, terminal output, stack traces and big JSON before reasoning about them: keeps the failing part, strips ANSI color codes, collapses repeated lines, reduces JSON to its skeleton. Use when the user pastes or uploads a wall of log output, build errors, test results."
---

# Paste trim

Reason over the failing part, not the whole dump.

## Steps

1. If the paste is a file in the sandbox, run `python3 scripts/trim.py FILE -C 3`. It strips ANSI codes, collapses identical consecutive lines into `(xN)`, and keeps 3 lines around lines containing error, fail, fatal, exception, traceback, panic, denied, refused, timeout, assert, warn. Add words with `-w word1,word2`. Original line numbers are kept so you can ask for a range.
2. For JSON, run `python3 scripts/json_skeleton.py FILE -d 6`: keys, types, list lengths and one sample item per list. Then read only the paths that matter.
3. No sandbox, pasted inline: do the same by hand. Find the first error (the cause is usually first, later ones are fallout), the last lines, and any line repeated many times; say "repeated N times" once.
4. State what was dropped ("kept 40 of 3,000 lines") and offer to show a skipped range.

## Re-sends and big blobs
- When a document you already saw is re-sent with changes, ask for (or make) a unified diff with 3 lines of context, or say "unchanged"; do not re-read the whole. Measured on Claude Code reads: 7,322,088 bytes became 879,252 (8.3x smaller). For near-repeat output, take only lines not seen before.
- Replace minified, base64, lock-file and generated lines with a tag and size, e.g. `<blob 8f3a2c1d: 48,213 bytes, minified>`. Cap script output; save the full text to a file and grep it instead of rerunning. A cut output names its file: grep it, do not rerun.
- Paste flat tables as CSV, not indented JSON (TOON-style formats: about 59% fewer tokens than indented JSON on flat data; CSV is smaller still on pure tables).
- Old tool output you no longer need: mask it with a short placeholder instead of summarising it. When re-sending long instructions, keep the head and point to the file.
- Do not trim an error or tool output the next step needs. In one Claude Code test, cutting tool output 38.4% raised billed cost 6.8% (later first edit, more re-retrieval): count tokens per finished task, not per request. When you can predict a command's output, write the guess after a `#` comment and read the full output only if it surprises you.

## Limits

- The error-word list is a heuristic; a failure with none of those words will fall back to the first and last 10 lines. Ask the user for the exact failing command if so.
- Do not paste the trimmed output back at length; quote only the lines the diagnosis rests on.
