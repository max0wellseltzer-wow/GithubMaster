---
name: prove-the-read
description: "Prove a fresh instance read its required context in full - every line, no gaps, each chunk sha-logged with a gist - in the format plans/required_context_check.py checks (lines a-b, sha12, gist), without tripping the auto-mode classifier. prove_read.py plans every chunk prefix of a file in one command and checks a log; the log itself is written with the Write tool after reading each span. Use this whenever a restart prompt, RULES_CARD or RESTART file says read 'in full and sha-logged', at the start of a session that must reach REQUIRED_SET_COMPLETE, after a compaction (re-read and log), and whenever Max asks 'did you actually read it?'. Pairs with autotrade-start, momentum, handoff-pack and read-as-spec."
---
# prove-the-read

## The problem (2026-10-15)
RULES_CARD v2 made required context = the card + the newest RESTART + one capsule (+ `also:` files), "read in full
and sha-logged by the same checker". A fresh instance has to produce `plans/REQUIRED_CONTEXT_READ_<session>_<stem>.md`
logs whose rows the checker re-hashes. The first attempt built the log with a shell `printf ... >` loop over many rows
and was denied by the auto-mode classifier ("[Auto-Mode Bypass]"); the second ran `required_context_check.py chunk`
once per span by hand. Both cost turns before any real work started.

## Procedure
1. **Find the set:** the card, the newest `plans/RESTART_*.md`, the file on its `capsule:` line, and each `also:` file.
2. **Plan the chunks** of each file in one command: `python prove_read.py plan <file>` (<= 48 KB per chunk, so each
   Read stays under the tool's cap).
3. **Read each span** with Read (offset = a, limit = b - a + 1). Never log a span you did not read.
4. **Write the log with the Write tool** (not a shell redirect): one row per chunk, the planned prefix plus a gist of
   at least three words saying what the span holds. Log name: `python prove_read.py logname <session> <file>`.
5. **Check:** `python prove_read.py check <file> <log>` per file, then the repo's own
   `python plans/required_context_check.py set <session>` must print `REQUIRED_SET_COMPLETE` (it also checks the
   capsule's `pin:` lines and the kernel's freshness, which this tool does not).
6. **After a compaction:** re-read the card and the capsule; add rows with a note like `re-read 1-39 after compaction`.

## The tool
```
python prove_read.py plan C:/Autotrade/plans/RULES_CARD.md --max-bytes 3000
lines 1-39 | aec49b81366e |
lines 40-62 | 0f4869cba9a9 |
python prove_read.py check <file> <log>      -> REQUIRED_CONTEXT_COMPLETE, or GAP / SHA_MISMATCH / GIST_MISSING (exit 1)
python prove_read.py logname s9i4y0q plans/RULES_CARD.md   -> plans/REQUIRED_CONTEXT_READ_s9i4y0q_RULES_CARD.md
python prove_read.py --selftest
```
The sha is computed the in-repo way (text mode, so CRLF and LF copies agree). Real check 2026-10-16: the two prefixes
above are byte-identical to `required_context_check.py chunk plans/RULES_CARD.md 1 39` and `40 62`. The tool never
writes a log - the gist must come from reading. Selftest 7/7 (coverage, chunk size, CRLF/LF equality, a complete log,
a gap, a wrong sha plus a one-word gist, a missing log). Planted 1, caught 1 (gap detection switched off).

Pairs with autotrade-start, momentum (re-read after compaction), handoff-pack and read-as-spec.
