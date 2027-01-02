Settle GHM's open bench questions within the bench cap. Measured now:
{{BEFORE}}

Targets:
{{TARGETS}}
Caps: {{CAPS}}. Report: {{REPORT}}.

Start from `python -B workshop/bench/nextGHM.py`: its first section, "Owed first", lists every owed vow and every
crown line for the default preset with the command that buys it; the risk ranking below it is for what is left.

What I already found, so you do not re-read it:
- Two runs came before you (2026-12-31, 2027-01-01). Both were cut off, the second when the API key ran out of credit. What they settled is in
  workshop/agents/reports/bench-buyer.md. `crownGHM.py missing keel` says what is still to buy.
- Buy in this order, as far as the cap and the clock (320 minutes) go: hard-cloud (11 sessions, $0.15 each), SWE (12, $0.10 each), long-cloud
  for keel and bone-ledger in turn (12, $1.50 each), so that a stop leaves both with the same number.
- Run up to four sessions side by side: a hard or a long session of keel takes about 50 minutes, so one by one they do not fit the clock.
- Beside them, once: the recall sheet (haiku) five times each for bare, keel and bone-ledger, about $0.25 in all. Its `where-rule-names` was
  unfair to keel and is reworded. A row of a wrong answer keeps what was `said`: read it, and say whether the key or the arm was at fault.
- Commit your rows as you go, or leave them in the worktree: the workflow saves both. Never delete or move a row.
- The cap covers every paid run, the SWE and memory ones too. "CAP REACHED" or "NO CREDIT" means stop buying. Write the
  report as you go, not at the end: the last run had no time to.
- Stop a bench run by its process id, never with `pkill -f <words>`.
- tripled spark-long: headroom and recall "TRIPLED, not sure"; long-cloud NOT (17% against 15%, n=6/20); SWE NOT
  (50% against 50%, n=10); hard-cloud, memory and resume2 NOT ENOUGH RUNS.
- Owed (vows.py): run.long, and factory.actions, which is not a bench run.
- 9 research pages print a verdict table and do not carry a pieces_sha stamp (`stampGHM.py check` names them).
- Rows go to workshop/bench/usage.d, one file a row. Never edit or delete an old row.
