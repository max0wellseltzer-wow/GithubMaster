---
name: transcript-grep
description: Regex search over Claude Code session transcripts, main and subagent, streamed line by line so 100+ MB files are fine - full tool inputs, tool errors, tool results, assistant text or typed prompts, chosen per channel - printing session, line, channel and a masked excerpt, per-session counts, and an --at mode showing the whole record. Key shapes, e-mail addresses and the values of KEY/SECRET/TOKEN/PASSWORD assignments are always masked; personal-notes records are skipped and only counted. Use this whenever Max or a session asks "when did we run X", "which session stopped the task", "how often did we hand-write Y", mines transcripts for repeated work, investigates a past error, or is about to write another json-streaming loop over the projects folder. Pairs with transcript-miner, session-ledger and prompt-genealogy.
---
# transcript-grep

## The problem
Every forensic or mining pass rewrote the same streaming loop. The unnamed-skill mining run of 2026-10-16
(unbuilt/UNNAMED_FOUND.md #4) counted 11 hand-written transcript scanners in session 4443f5bc alone (`find_text.py`,
`ts_at.py`, `who_stopped.py`, `keycheck2/3.py`, `qc_count.py`, `mine\ctx.py`, `span.py`, `tx_mine.py`,
`cost_mine.py`, `errata_mine.py`), more in 085faced and e4e41a0f, and three more for that run (`grepcmd.py`, `at.py`,
`mine_tx.py`). transcript-miner's `digest.py` cuts each tool call to its one-line description, skips subagent
transcripts and drops errors, so it cannot answer "which call ran `schtasks /end`".

## Procedure
1. Pick the channels: `use` (whole tool inputs), `err`, `result`, `text`, `user`. Default `use,err,text`.
2. Run with `--root` = the projects folder; add `--sub` for subagent transcripts, `--session PREFIX` to narrow,
   `--counts` for counts only.
3. Read the hit lines `session line channel tool excerpt`; open any one with `--at SESSION LINE`.
4. Quote counts as "regex hits", not as events: one call can hit twice (input and error).
5. Nothing secret prints: masks are `<masked N>`; a record matching `--exclude` (default personal-notes paths) is
   never shown.

## Tool
```
python transcript_grep.py "schtasks[^\n]*/(end|change|create)" --root C:\Users\Max\.claude\projects\C--Users-Max --in use --max 4
  085faced 5878 use Write ... `schtasks /Query /TN \"Autotrade\\tv-forward-1h\" /V /FO LIST` ...
  # 10 hits in 3 of 8 transcripts; 0 skipped by --exclude
    085faced                 use=4
    d7d9593f                 use=3
    e4e41a0f                 use=3
python transcript_grep.py "is not a git repository" --root ROOT --sub --in err --counts
python transcript_grep.py --at 085faced 5878 --root ROOT              # the whole record, masked
python transcript_grep.py --selftest                                    # 13 PASS lines, SELFTEST OK
```
The real search above took 17 s over 8 main transcripts. Exit 0 hits, 1 none, 2 bad args.

## Proof
Selftest 13/13. Planted 9, caught 9 (key mask off; NAME=value mask off - first run SURVIVED because the test
value was also key-shaped, a plain-password case was added; exclude ignored; errors counted as results; subagents
never added; 0-based line numbers; typed string prompts dropped; no-hit exit 0; --at unmasked).

## Provenance
skill-foundry dry run 2026-10-16: `transcript-grep: PASSES ALL GATES (dry run - nothing created)` (top finder hit
prompt-genealogy norm 0.23). [REAL: unbuilt/UNNAMED_FOUND.md #4 - at least 14 hand-written scanners in 3 sessions]

Pairs with transcript-miner, session-ledger, prompt-genealogy, scheduled-run-forensics, key-hit-triage.
