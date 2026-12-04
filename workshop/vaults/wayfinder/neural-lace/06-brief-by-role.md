type: research
status: open
blocked-by: none

## Question

Does a SubagentStart brief chosen by agent_type (only the focus card, not the full root card) cut a subagent's start and requests?

Answered by the session ledger before and after: a subagent's first-request size and its request count. Where to
look first: research notes `hooks-plumbing.md` (gap G3: every subagent gets the full root card; SubagentStart runs the
SessionStart hooks in series) and `session-ledger.md` (a default workflow agent started at about 68,000 tokens, the
lean agent types under 9,000, cloud session 2026-12-04). Made 2026-12-04 by makeGHM.py.
