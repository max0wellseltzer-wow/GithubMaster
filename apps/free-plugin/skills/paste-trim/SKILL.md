---
name: paste-trim
description: "Shrinks pasted logs, terminal output, stack traces and big JSON before reasoning about them: keeps the failing part, strips ANSI color codes, collapses repeated lines, reduces JSON to its skeleton. Use when the user pastes or uploads a wall of log output, build errors, test results, an API response or a huge JSON blob, or says 'why did this fail', 'what's wrong in this log'."
---

# Paste trim

Reason over the failing part, not the whole dump.

## Steps

1. If the paste is a file in the sandbox, run `python3 scripts/trim.py FILE -C 3`. It strips ANSI codes, collapses identical consecutive lines into `(xN)`, and keeps 3 lines around lines containing error, fail, fatal, exception, traceback, panic, denied, refused, timeout, assert, warn. Add words with `-w word1,word2`. Original line numbers are kept so you can ask for a range.
2. For JSON, run `python3 scripts/json_skeleton.py FILE -d 6`: keys, types, list lengths and one sample item per list. Then read only the paths that matter.
3. No sandbox, pasted inline: do the same by hand. Find the first error (the cause is usually first, later ones are fallout), the last lines, and any line repeated many times; say "repeated N times" once.
4. State what was dropped ("kept 40 of 3,000 lines") and offer to show a skipped range.

## Limits

- The error-word list is a heuristic; a failure with none of those words will fall back to the first and last 10 lines. Ask the user for the exact failing command if so.
- Do not paste the trimmed output back at length; quote only the lines the diagnosis rests on.
