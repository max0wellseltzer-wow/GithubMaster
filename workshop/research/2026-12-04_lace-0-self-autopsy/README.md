# Self-autopsy: where one real session's tokens went (2026-12-04)

What this page holds: one Claude Code cloud session (the "neural lace" session) measured on its own transcript, and
the one finding that is new to this repo. Tool: `roundtrips.py` in this folder (standard library plus that one helper):
`python -I -B roundtrips.py <session>.jsonl --read-weight 0.05`. It also imports three names from `loadout/usageGHM.py`.

For a session's bill turn by turn (token kinds, cache breaks, hook bytes, dollars) use the existing
`loadout/kits/limit/budget/budget.bill/bill.py --turns`. `roundtrips.py` adds only what that does not: whether each call
was finding, acting, waiting or talking, and whether a find call was chained to the one before or free to batch.

## Numbers (from the transcript's own `usage` fields)

| What | Value |
|---|---|
| Context before the session's first word (call 1: cache write + cache read) | 83,056 tokens |
| Same, `claude -p "say ok"` in `workshop/bench` (headless) | 28,538 tokens on opus (probe 433a5ab2); 21,013 on haiku (probe db1bdf19) |
| The skill listing attachment | 31,489 characters as serialized JSON, 28,617 of listing text (about 7k tokens, estimate); the `prompt_snapshot` attachments are larger (about 287k characters each) |
| Model calls in the first 27 calls | 27; cache-read 2,985,230 tokens; output about 20k |
| Calls 1-13, spent finding out what already exists (bench, research folder) | 1,241,662 cache-read tokens, 6,736 output |
| Largest single tool result | 6,013 characters (about 1.5k tokens) |

Each call re-read about 85-135k tokens of context. So one extra round trip cost more than any tool output in the
session. The repo already knows this: `loadout/kits/limit/budget/budget.meter/budget_meter.py` prices the next turn,
`budget.fresh/fresh_start.py` says when a fresh session is cheaper (ski rental), and `budget.lean/lean_p.py` tells
Claude to batch independent commands. None of those is new here.

## What is new: most round trips cannot be batched

`roundtrips.py` marks a call MERGEABLE when it and the call before made only read-only tool calls and its input names
nothing from the previous result (8+ character names, paths split at `/`). On this session: 3 of 27 calls.
Checked by hand:

| Call | Verdict by hand |
|---|---|
| 7 (look for transcripts) after 6 (settings, CLAUDE.md sizes) | truly mergeable: call 7's input names nothing from call 6's result |
| 18 (grep usageGHM for cache reads) after 17 (my token totals) | decision-dependent (my reading; the transcript keeps no reasoning, and the grep term `cache_read` is in 17's result) |
| 20 (search for batching pieces) after 19 (read budget_meter) | decision-dependent (my reading only: 19's result has no batching or round-trip text, and none of 20's search terms appear in any earlier result) |

The heuristic sees data dependence, not decision dependence. So its count is an upper bound. By hand I counted 1 of 27, but that rests on my reading of calls 18 and 20, which the transcript cannot confirm. Read it as 1 to 3 of 27 depending on the test.

**Finding.** In exploratory work the expensive round trips are the ones where the next question depends on the last
answer. Advice like "batch your commands" cannot remove them. Only knowing the answer earlier can: a map of what
already exists, loaded before the first call. In this session, 13 calls (1.24M cache-read tokens) went on finding
out that the bench and the research folder exist. `budget.meter`, `fresh_start` and `lean_p` were first found later, in calls 18-21. That is the cost the
"lace" idea (teach Claude what to focus on immediately) should be judged against. [IMAGINED] A prior-art card for
the cost domain of a few hundred tokens might have saved some of those calls. That is unmeasured, and it is the
test to run next.

## The discovery tax, over 18 transcripts

`python -I -B roundtrips.py --tax ~/.claude/projects/` scores every transcript on this machine. The 18 scored at the time of the run were this session, 13
helper agents of the job-1 workflow (measuring, ranking, verifying) and 4 one-call headless probes (disputed: the job-1 folder now holds 23 agent files and only 3 probes were found by name; the folder has since grown to hundreds of transcripts). Each model call is
`find` (only reads), `act` (writes, runs, spawns), `wait` or `talk`, and priced in fresh-input tokens (the formula is
in the script's docstring). Hand-checked on a sample of 18 calls from two agents. Two kinds of label were wrong, and
both are fixed and covered by the selftest: shell builtins such as `set -u` and `ps`, and `Monitor` waits.
Later checks found more: `python3` runners that launch `claude -p` read as find, and `for` polling loops read as act.

| Measure | Value |
|---|---|
| Discovery tax (find calls' share of priced cost, weighted by session cost) | **55%** |
| Share that was batchable (FREE: a find call after a find call, not naming its result), upper bound | **7.6%** |
| Find calls that named something the call before had just shown (CHAINED) | 120 of 175 |
| Verifier agents (asked to refute a claim) | 73-93% find in the first sample; recomputed over the 18 job-1 verifiers it is 12-93% (priced-weighted 67%) |

So more than half of what these sessions spent went on learning what is there, and at most a seventh of that could
have been saved by batching. The rest is chained: each answer decides the next question. Only knowing more before
the first call can shrink it. That is the test the "map before the first call" experiment (task #1) runs.

## Found on the way: agents that share a machine must not kill by pattern

The commit of this folder failed twice with `pre-commit died of signal 15`. The cause was in a job-1 helper agent's
transcript (`agent-a7f913d1…`): at 05:19:01 it ran `pkill -f "check_gate.py"` and `kill -TERM` on every
`claude -p`, to stop its own measurement sessions. Those sessions were firing GithubMaster's Stop gate (its configured hook timeout is 30 minutes; the 6 minutes is not in the config). The
patterns matched this session's commit gate as well. Rule for every later workflow brief: kill only the process IDs
you started yourself, never by name.

## Limits

- One session, one model. The read weight (0.05 for 5.5 models, from `loadout/usageGHM.py`) is GithubMaster's
  figure, not Anthropic's. How subscription usage limits weigh cache reads is not published here.
- The read-only test is a regex over Bash commands. It was checked against this session's 27 calls, an 18-call sample and a 10-case selftest. It is not write-safe: any `python3` command, `find -delete` and `sort -o` read as read-only.
