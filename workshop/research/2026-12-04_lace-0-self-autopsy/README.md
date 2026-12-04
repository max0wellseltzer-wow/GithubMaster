# Self-autopsy: where one real session's tokens went (2026-12-04)

What this page holds: one Claude Code cloud session (the "neural lace" session) measured on its own transcript, and
the one finding that is new to this repo. Tool: `roundtrips.py` in this folder (standard library only):
`python -I -B roundtrips.py <session>.jsonl --read-weight 0.05`.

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

## Limits

- One session, one model. The read weight (0.05 for 5.5 models, from `loadout/usageGHM.py`) is GithubMaster's
  figure, not Anthropic's. How subscription usage limits weigh cache reads is not published here.
- The read-only test is a regex over Bash commands. It is checked only against this session's 27 calls.
