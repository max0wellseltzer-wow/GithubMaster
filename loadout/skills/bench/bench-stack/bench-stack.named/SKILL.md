---
name: bench-stack-named
description: Re-proves GithubMaster's named stacks in throwaway repos and reports their forever-costs. Use when a stack's numbers are asked for, after a piece changed, or before recommending a stack. No tokens; rewrites STACKS.md.
---

# Bench stack (named)

Installs each named stack of pieces in a throwaway repo, checks it holds, and measures what a session in it reads
before anyone types and how long its hooks take on every tool call. Those two numbers are the forever-costs.

## Cost and side effect

- No model is used: it installs pieces, it does not start a session.
- It rewrites `workshop/bench/STACKS.md`, a generated file. In a worktree that makes a tracked change: ask the user first, and run it where the change is wanted.

## Steps

1. Ask: "Re-prove the named stacks and rewrite STACKS.md?" Wait for yes.
2. Run the fast path (named stacks only, keeps the grid already in STACKS.md):
   ```bash
   python3 -B {{GHM}}/workshop/bench/benchGHM.py --stacks
   ```
   Each line reads `stack <name> ok` or `stack <name> <verdict> at <piece>`.
3. Read the exit code: 1 means a named stack fails, or an expected cell changed.
4. If you want to see the change: `git -C {{GHM}} diff -- workshop/bench/STACKS.md`. Show it, do not revert it.
5. For a stack you made yourself, use `bench-stack-custom`.

## Report

```
STACKS:   <n> named, <ok> hold
FAILS:    <stack> at <piece>: <verdict>, or none
COSTS:    <session reads, hook time> from STACKS.md for each stack that holds
FILE:     STACKS.md <rewritten | unchanged>
```

## Rules

- The numbers in STACKS.md are generated. Never edit them by hand.
- A stack that fails is not a stack. Say which piece breaks it.

## When

Re-prove GithubMaster's named whole stacks, installing each in a throwaway repo and reporting whether it holds and what its two forever-costs are. Use when a stack's measurements are asked for, after a piece changed, or before recommending a stack. No tokens; rewrites the generated STACKS.md.
