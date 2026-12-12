# remaining.md rows 4-7 (worker B), 2026-11-01

## Row 4 - escape-proof message
- Edited only `skill-library/escape-proof/scripts/escape_check.py`: both messages now say "next step - save the script with the Write tool to <scratchpad>/x.py (not a heredoc), then run it with `python -B <scratchpad>/x.py`". Detection untouched; `--selftest` 7/7 PASS; `--check` on a planted doubled backslash still refuses.
- `~/.claude/skills/escape-proof/scripts` does not exist now. `settings.json` line 115 runs `python -S -B C:/Autotrade/skill-library/escape-proof/scripts/escape_check.py`, so hooks run the skill-library file. The goal_75 failures that name `C:/Users/Max/.claude/skills/escape-proof/...` are from an older hook path; nothing to report or edit there.

## Row 5 - scripts (tools/)
- `post_issue.py <issue> <file|->`: refuses text matching tools/secretscan.py patterns, else `gh issue comment --body-file -`. Selftest PASS (planted secret refused, plain note passes; nothing posted, gh not called).
- `quick_check.py <project> [test id part]`: first matching tests.json test (or tests/test_<stem>.py of each changed file) plus ruff on changed .py files; prints only failures. Selftest PASS; real run `quick_check.py tv-core test_time_format` -> pytest ok.
- Cannot be a script: Agent fan-out loop. Which agents to spawn, with what prompt, and what to do with their answers is a judgement made per task; the tools that spawn agents are the model's own. Only the collect step (reading batches2.json) is mechanical and is already one python call. Grep-then-sed is also weak: what to show depends on what the grep found (not built; `tools/multigrep.py` and `kw.py` exist).
- ruff clean on all new files.

## Row 6 - stuck_check.py
- `stuck_check.py <transcript>` / `--days N` / `--selftest` (PASS). Read only. Same tool + same input (digits masked) failing (is_error) 3+ times in one transcript fires once.
- Last 14 days (all 650 transcripts incl. subagents): fired 18 times in 11 transcripts; at one extra turn each, 18 x $0.106 = about $1.91 (turn price = goal_75's $162.12 / 1530 failed calls). Small: repeats are mostly not exact-input repeats.

## Row 7 - output size
- Largest own-tool output in 14 days of transcripts (chars/4): `tools/plant.py` 85.6k tokens (266 calls), `tools/nightly.py` 68.3k (102), maestro.py 44.7k (43). `gh issue view` (87.9k) is not ours.
- plant.py changed: only non-KILLED cases print in full; killed cases print as one line `KILLED   #1,2,...` (number = place in cases.json, so no fact lost). Real run on a scratch project (8 cases, 1 survivor): 299 chars (75 tokens) -> 133 chars (33 tokens), -56%; larger all-killed runs save more. experiments/test_plant.py 10 passed; ruff clean.
- nightly.py: its own lines are only ~213 tokens for a 28-step run; a shorter format saved 28 tokens (13%), not worth a change; reverted to the original text (the rest of its output is the child steps). maestro.py `score` output is already 653 chars; nothing to cut. So only 1 of the top 2 was shortened. Row 7 stays open.
- Disclosures: I ran `nightly.py --dry-run` once to look at its output; it appended dry-run lines to data/nightly/NIGHTLY_LOG.jsonl (dry_run true). experiments/test_nightly.py has 2 failures (step lists differ: factory-feedback vs bus-react), unrelated to the format; they exist with the original print line. A broad `grep -r` I started ran in the background and finished with no effect.
