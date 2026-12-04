# Self-autopsy: where one real session's tokens went (2026-12-04)

What this page holds: one Claude Code cloud session (the "neural lace" session) measured on its own transcript, and
the one finding that is new to this repo. Tool: `roundtrips.py` in this folder (standard library only):
`python -I -B roundtrips.py <session>.jsonl --read-weight 0.05`.

For a session's bill turn by turn (token kinds, cache breaks, hook bytes, dollars) use the existing
`loadout/kits/limit/budget/budget.bill/bill.py --turns`. `roundtrips.py` adds only what that does not: whether each call
was finding, acting, waiting or talking, and whether a find call was chained to the one before or free to batch.

## Numbers (from the transcript's own `usage` fields)

| What | Value |
|---|---|
| Context before the session's first word (call 1: cache write + cache read) | 83,056 tokens |
| Same, `claude -p "say ok"` in `workshop/bench` (headless) | 28,538 tokens |
| Biggest attachment the harness added: the skill listing | 31,489 characters (about 8k tokens, estimate) |
| Model calls in the first 27 calls | 27; cache-read 2,985,230 tokens; output about 20k |
| Calls 1-13, spent finding out what already exists | 1,241,662 cache-read tokens, 6,736 output |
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
| 7 (look for transcripts) after 6 (settings, CLAUDE.md sizes) | truly mergeable: neither needed the other |
| 18 (grep usageGHM for cache reads) after 17 (my token totals) | decision-dependent: I asked only because 17 showed re-reads dominate |
| 20 (search for batching pieces) after 19 (read budget_meter) | decision-dependent: I searched because 19 showed the idea existed |

The heuristic sees data dependence, not decision dependence. So its count is an upper bound, and here the real count was 1 of 27.

**Finding.** In exploratory work the expensive round trips are the ones where the next question depends on the last
answer. Advice like "batch your commands" cannot remove them. Only knowing the answer earlier can: a map of what
already exists, loaded before the first call. In this session, 13 calls (1.24M cache-read tokens) went on finding
out that the bench, the research folder, `budget.meter`, `fresh_start` and `lean_p` exist. That is the cost the
"lace" idea (teach Claude what to focus on immediately) should be judged against. [IMAGINED] A prior-art card for
the cost domain of a few hundred tokens might have saved most of those 13 calls. That is unmeasured, and it is the
test to run next.

## The discovery tax, over 18 transcripts

`python -I -B roundtrips.py --tax ~/.claude/projects/` scores every transcript on this machine: this session, 13
helper agents of the job-1 workflow (measuring, ranking, verifying) and 4 one-call headless probes. Each model call is
`find` (only reads), `act` (writes, runs, spawns), `wait` or `talk`, and priced in fresh-input tokens (the formula is
in the script's docstring). Hand-checked on a sample of 18 calls from two agents. Two kinds of label were wrong, and
both are fixed and covered by the selftest: shell builtins such as `set -u` and `ps`, and `Monitor` waits.

| Measure | Value |
|---|---|
| Discovery tax (find calls' share of priced cost, weighted by session cost) | **55%** |
| Share that was batchable (FREE: a find call after a find call, not naming its result), upper bound | **7.6%** |
| Find calls that named something the call before had just shown (CHAINED) | 120 of 175 |
| Verifier agents (asked to refute a claim) | 73-93% find |

So more than half of what these sessions spent went on learning what is there, and at most a seventh of that could
have been saved by batching. The rest is chained: each answer decides the next question. Only knowing more before
the first call can shrink it. That is the test the "map before the first call" experiment (task #1) runs.

## Found on the way: agents that share a machine must not kill by pattern

The commit of this folder failed twice with `pre-commit died of signal 15`. The cause was in a job-1 helper agent's
transcript (`agent-a7f913d1…`): at 05:19:01 it ran `pkill -f "check_gate.py"` and `kill -TERM` on every
`claude -p`, to stop its own measurement sessions. Those sessions were firing GithubMaster's 6-minute Stop gate. The
patterns matched this session's commit gate as well. Rule for every later workflow brief: kill only the process IDs
you started yourself, never by name.

## Limits

- One session, one model. The read weight (0.05 for 5.5 models, from `loadout/usageGHM.py`) is GithubMaster's
  figure, not Anthropic's. How subscription usage limits weigh cache reads is not published here.
- The read-only test is a regex over Bash commands. It is checked only against this session's 27 calls.
