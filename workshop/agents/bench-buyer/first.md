Settle GHM's open bench questions within the bench cap. Measured now:
{{BEFORE}}

Targets:
{{TARGETS}}
Caps: {{CAPS}}. Report: {{REPORT}}.

Start from `python -B workshop/bench/nextGHM.py`: its first section, "Owed first", lists every owed vow and every
crown line for the default preset with the command that buys it; the risk ranking below it is for what is left.

What I already found, so you do not re-read it:
- Two runs came before you (2026-12-31, 2027-01-01). Both were cut off, the second when the API key ran out of credit. What they settled is in
  workshop/agents/reports/bench-buyer.md. `crownGHM.py missing keel` says what is still to buy: go by it, not by the older list below.
- Long sheets one or two at a time: a hard session takes about 40 minutes and $0.15, a long-cloud one about $1.50.
- Commit your rows as you go, or leave them in the worktree: the workflow saves both. Never delete or move a row.
- The cap covers every paid run, the SWE and memory ones too. "CAP REACHED" or "NO CREDIT" means stop buying. Write the
  report as you go, not at the end: the last run had no time to.
- Stop a bench run by its process id, never with `pkill -f <words>`.
- crownGHM missing keel (11 lines): 6 more each of hard-cloud (haiku) for keel, bone-ledger and spark-long; long-cloud
  (sonnet) for keel and bone-ledger; recall (haiku) for keel and bone-ledger; SWE-bench Verified (swe_arms.py run) for
  keel and bone-ledger; and the three-session exam, 3 more bare and 2 more spark-long.
- tripled spark-long: headroom and recall "TRIPLED, not sure"; long-cloud NOT (17% against 15%, n=6/20); SWE NOT
  (50% against 50%, n=10); hard-cloud, memory and resume2 NOT ENOUGH RUNS.
- Sonnet long-cloud runs cost about $0.2 to $0.5 each, SWE runs more. Cover the haiku panels first, then judge whether
  the sonnet runs still fit the cap.
- Owed (vows.py): subagents.lean, compact.probe, skills.forced, skills.lang, run.long (and factory.actions, not
  bench). budget.fresh has rows, but none where a told session restarts.
- 13 research pages print a verdict table and none carries a pieces_sha stamp (`stampGHM.py check` names them).
- Rows go to workshop/bench/usage.d, one file a row. Never edit or delete an old row.
