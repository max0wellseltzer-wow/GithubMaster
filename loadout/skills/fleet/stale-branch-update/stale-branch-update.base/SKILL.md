---
name: stale-branch-update
description: Brings a stale PR branch up to date without losing anything, and pushes a fast-forward. Use when asked to update or rescue stale or conflicting PRs, or 'in case we left anything of value behind'.
---

# Update a stale branch, keep its value

Never rebase or force-push a pushed branch. Never edit in the main checkout. One worktree per branch:

```
git fetch origin <base> <branch>
git worktree add -B upd-<n> /tmp/wt/<n> origin/<branch>
git -C /tmp/wt/<n> merge --no-edit origin/<base>
git -C /tmp/wt/<n> diff --name-only --diff-filter=U        # the conflicts, one per line
```

## Before you start: is someone else on it?

Read the branch tip's age (`gh api repos/O/R/commits/<branch> --jq .commit.committer.date`). A tip from the last
hour or two means a live session: leave the branch to it. On 2026-12-15 two of seven "stale" branches were being
updated by their own sessions at the same moment; pushing would only have collided.

## Resolve by kind

| Conflict | Resolve |
|---|---|
| append-only log (rounds, notes, rename lists) | keep both sides, see `union-log-merge` |
| generated file (maps, canvases, indexes) | take the base's, then regenerate with the repo's generator |
| code both sides changed | keep the base's behaviour and port the branch's additions onto it; say what was dropped and why |
| the base already holds the same fix | take the base's side of that file (`git checkout --theirs FILE`) |
| an installed copy of a piece (`.claude/hooks/x.py`) | resolve the piece, then copy it over its installed twin |

Then: commit the merge (the gate runs), run the repo's whole check (here `python -B workshop/bench/verifyGHM.py`),
and push `git -C /tmp/wt/<n> push origin upd-<n>:<branch>`. Rejected because the branch moved? Fetch it and look:
if its own session merged the base in, abort yours and leave it.

## Report

Per branch: pushed sha, or why not; what was kept from the branch; what was dropped and why; the check's result.

## When

Bring a stale pull request branch up to date with its base without losing anything of value - merge the base in a separate worktree, resolve each conflict keeping both sides' worth, run the repo's gate, and push as a plain fast-forward. Use when the owner asks to update, refresh or rescue stale or conflicting PRs, or "in case we left anything of value behind".
