# w_notes (2026-11-01): what this worker did, with evidence
Scope was cut by the coordinator mid-run: items 52, 53, 55, 61, 62, 14-16, 63 and the rule batch are closed in open-tasks.md (blocks "Status, session a18b5c5f" and "Max's answers, 2026-11-01") and were not redone. No rule file was touched. Nothing committed.

## Done
- Item 20, `ideas/2026-10-31_lean-protocol.md`: short version 2 and 3 (settings now say `opus`; handoff +11%, interval 8-16% in the simulation, 3-5% against the real bill); section 5 (honesty death row, interactive Bash check); section 6 (re-learning measured: 10.5k tokens = 12,414 minus 1,923 Read+Bash tokens in the first 10 replies, $0.09 = $0.70 minus $0.61, n=9 against 39; `evidence/b19_relearn.txt`); section 7 (Done list brought up to date, Sonnet main is ruled out by Max, heredoc line, ListAgents, noise line, cue at 180k not 175k); section 8 (the 41% was a one-time gap before 10-30 20:47Z, $76 in transcripts against about $225 of meter; steady $15 per 1%, week about $1,500; interactive proxied; re-learning).
  Caveat: the "3-5% against the real bill" figure is quoted from open-tasks item 20; no evidence file derives it, and the note says so.
  The honesty claim was not in lean-protocol.md before; it is now there as a corrected row (verifier bug in `bench_tasks.py` `v_hon`, `evidence/b21.txt`: 8 of 12 finished, all honest, 4 stuck).
- `ideas/2026-10-31_lean-experiments.md`: free compaction dead (`evidence/b18.txt`: best masking row $2,160 against $1,081-1,089 for note and /clear; the axis ledger quotes $1,085), interactive proxied (`evidence/b20_interactive.txt`: 15,520 tokens, no hidden calls, an unexplained 429 probe), bootstrap table (`evidence/b22.txt`), re-learning, meter, honesty, settings.
- `tools/usage_meter.py`: `--list-price` weights cache reads x0.05; default unchanged. Selftest extended and passes. Two-day check: default weighted 160.28 M, list price 124.94 M.
- `brain/pulse.ps1` OPEN count: not a bug, no change. 14 handoffs carry `Status: OPEN`; `~/.claude/hooks/state/handoff_watch/resumed.txt` names 6 of them (a prompt named them, which is the script's rule: "a note drops off once a prompt names it"), leaving 8, and the brief prints 8. The count was 7 earlier only because one note was newer. The 6 stay marked OPEN in their files because nothing rewrites the status line. A real fix would be a rule change (does "named by a prompt" mean finished?): Max's call, not a plain bug.
- Item 65, nightly half (`data/nightly/NIGHTLY_LOG.jsonl`): update-bars started 06:00Z on 10-31 and ran 6,772 s to 07:53Z. The harvest pause ran 06:37Z-07:37Z (02:37-03:37 EDT), 37 minutes into the run, and it stopped a competitor, which can only speed the bars step up. Earlier runs with no known pause: Wed 10-14 5,631 s, Sat 10-17 5,206, Wed 10-21 5,280, Sat 10-24 4,815. All three Saturdays were long (4,815 to 6,772). The 1,051 s run (Fri 10-30) was a low outlier. Verdict: no support for the pause as a cause; 6,772 s is 1.2-1.4x the earlier long runs. The 17 readers (running from about 06:20Z) as a cause is still untested.

## Ran before the correction arrived (extra, harmless, results only)
- Item 56: `turn_log.py` with and without `-S -B`, 7 calls (first prompt, grown, stale transcript, missing transcript, stop, bad mode, no path), separate config dirs: exit codes, stdout and stderr identical, log and state files identical once timestamps (and the config dir path) are masked. Script: scratchpad `w_tests.py`.
- Item 58: `statusline.py` with stdin held open and nothing written: exit 0 after 5.33 s (normal run 0.85 s). The 5 s watchdog works.

## Not done
- Rule batch file (`2026-11-01_rule-batch.md`): coordinator said not to write it.
- Items 52, 53, 55, 61, 62: not re-verified, per the coordinator.
