---
name: hook-qa-suite-static
description: "Runs GithubMaster's sessionless hook checks: hostile input, armed-and-starved, selftests, worktree and hook meter. Use after editing a hook, before installing hooks, or when a hook may slow tool calls. No tokens."
---

# Hook QA suite (static)

Five checks that never start a session. Each one asks every hook a hard question and reports what it did.

## Cost

None. The worktree check takes minutes; the others take seconds to about half a minute.

## Steps

1. Hostile input: every hook is fed hostile input and a damaged workspace.
   ```bash
   python3 -B {{GHM}}/workshop/bench/benchGHM.py --hostile
   ```
   Reads `HOSTILE OK (<n> runs, 0 findings)` or lists the findings. Measured once here, on 2026-11-28: 443 runs, 0 findings, about 28 seconds (your run may differ).
2. Armed and starved: each saver is handed a planted waste it must act on, and a quiet case it must not act on.
   ```bash
   python3 -B {{GHM}}/workshop/bench/benchGHM.py --armer
   ```
   Each line reads `ARMED: acted on <n> of <n> planted wastes, quiet on <n> of <n>`.
3. Worktree: every hook asked the same things in a checkout and in a git worktree of it (takes minutes).
   ```bash
   python3 -B {{GHM}}/workshop/bench/benchGHM.py --worktree
   ```
4. Self-tests of every piece, in seconds:
   ```bash
   python3 -B {{GHM}}/workshop/bench/benchGHM.py --selftests
   ```
5. Hook meter for one repo: each hook the repo has, timed alone in a throwaway worktree. Prints a table, writes nothing.
   ```bash
   python3 -B {{GHM}}/workshop/bench/benchGHM.py --meter <repo>
   ```
6. Report each check's line. A finding is a fault to fix in the hook, then run the check again.

## Report

```
HOSTILE:   <runs>, <findings>
ARMER:     <savers armed and quiet>, <faults>
WORKTREE:  <things asked>, <findings>
SELFTESTS: ok | <failed pieces>
METER:     <slowest hook and its time>
```

## Rules

- A check that passes is not a proof that a hook is safe in every session. It tests what the bench asks.
- The armer names the savers it cannot test with a planted waste: they are not checked, and the report says so.

## When

Run GithubMaster's hook checks that need no session - hostile input to every hook, the armed-and-starved check, the self-tests, the worktree check and the hook meter for one repo. Use after editing a hook, before installing hooks in a repo, or when a hook may slow every tool call. No tokens; the worktree check takes minutes.
