type: task
status: closed 2026-12-04
blocked-by: none

## Question

usageGHM.py and benchGHM.py helper_transcripts look one folder deep: do they miss every workflow subagent, and does recursing under subagents/ fix the count?

Answered by a count: on a session that ran workflows, `python -B loadout/usageGHM.py` must list its subagents.
Evidence it misses them today: research note `session-ledger.md` (2026-12-04): `loadout/usageGHM.py` (line 161) and
`workshop/bench/benchGHM.py` (line 1105) reported `helpers 0 (0)` for a main session with 22 transcripts under
`subagents/workflows/`. The change is to an existing tool, so it wants a bet first (recipe bet-then-settle).
Made 2026-12-04 by makeGHM.py.

## Resolution

Half right. `loadout/usageGHM.py` read only `subagents/*.jsonl`, so every helper a workflow started (kept in
`subagents/workflows/<run>/agent-*.jsonl`) was missed. It now reads `agent-*.jsonl` at any depth and skips a
workflow's `journal.jsonl`. Proof: `python -B loadout/usageGHM.py --selftest` has a nested helper and a journal and
prints USAGE OK (it wanted 2 helpers, 2,026 tokens); on the session that made this map the count went from 3 helpers
to 38, 94,825,224 helper tokens of all kinds. `workshop/bench/benchGHM.py` needed no change: `helper_transcripts`
lists whole sessions on purpose, and their subagents are billed by `budget.bill`, which already reads
`subagents/**/agent-*.jsonl`. No bet was made: the change is a wider glob with its own selftest case.
