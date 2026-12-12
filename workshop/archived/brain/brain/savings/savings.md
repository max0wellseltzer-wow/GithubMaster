# Savings notes (Max's rule-edit lock does not cover this folder: Max, 2026-10-31)
Dated lessons from sessions about spending fewer tokens. A lesson here is not a rule; a rule needs Max. Add a line with
the date, the session and the evidence. More notes can be separate files in this folder. Full numbers and the audit:
brain/ideas/2026-10-29_token-cuts.md.
The rule over all of this is D202, frugal, not careless: a saving that drops a check or loses a task is not a saving.

- 2026-10-31 (0219dacf) Fixed start context is about 6% of weekly spend at list price. Model choice, context length,
  thinking and fan-out jobs are the rest: look there first.
- 2026-10-31 (0219dacf) Cache reads cost 5% of input on Opus 5.5 and Sonnet 5.5; tools/usage_meter.py weighs them at 10%.
- 2026-10-31 (0219dacf) In Git Bash, `claude -p "/usage"` becomes a paid prompt; prefix `MSYS_NO_PATHCONV=1`.
- 2026-10-31 (0219dacf) `CLAUDE_CODE_SUBAGENT_MODEL=sonnet` is set; a test general-purpose subagent ran on Sonnet. Pass
  `model: opus` on the Agent call for hard analysis.
- 2026-10-31 (0219dacf) Fable 5.1 costs 2.5x Opus per token; a session at 190k+ context re-reads all of it every turn,
  and auto-compact is off, so `/clear` between jobs.
- 2026-10-31 (0219dacf) lean-main (measured on a copy): about 4k less per reply, no web tools, plan mode or Monitor.
