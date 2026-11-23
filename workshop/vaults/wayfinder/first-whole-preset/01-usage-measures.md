type: research
status: closed
blocked-by: none

## Question

Every way to measure the Claude usage a task takes, beyond the token count of one session. For each measure:
what it counts, how it is read (console, API, `claude -p` output, telemetry, transcripts, the subscription's
usage meter, a clock, a person), whether it works on Max's subscription on this PC, and how exact it is.
Include at least: input, output, cache-read and cache-write tokens; cost; the subscription's usage share;
turns and tool calls; wall time; compactions and context fill; subagent spend; re-reads and redone work;
Max's prompts per finished task; whether the task was finished right.

## Resolution

2026-11-22. Detail in `01-usage-measures.findings.md`. One `claude -p --output-format json` run gives four token
kinds per model, list-price cost, turns, subagent stats and timings; transcripts hold the same plus compactions,
hook data and which skill, plugin or tool spent it. On the subscription a dollar figure is a list price; plan use
is the status line's `rate_limits` percentages. Correction to the findings: `~/.claude/statusline.py` does record
them, one line per change in `~/.claude/mods-data/limit_log.jsonl` (437 lines on 2026-11-22), and `limit_fit.py`
exists only in old job folders under `~/.claude/jobs/`. OpenTelemetry is off and there is no Admin key. Re-reads,
redone work and Max's prompts per task can be counted from transcripts but nothing counts them yet.
