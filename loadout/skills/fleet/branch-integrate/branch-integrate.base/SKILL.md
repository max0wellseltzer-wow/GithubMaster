---
name: branch-integrate
description: Folds many local branches into one PR branch, resolving conflicts in a separate worktree, then checks and pushes. Use after a wave of helpers, or when several branches must land as one PR.
---

# Branch integrate: many branches, one PR

## Where

Not in the main checkout: this repo's layout guard refuses edits there, and a conflict left half-resolved in it
blocks everything else. Make an integration worktree on the PR branch's tip:

```
git worktree add -q -B integ <repo>/.claude/worktrees/integ <pr-branch>
```

## Order

The fix the gate needs first (a branch that makes the gate green), then small and conflict-free, then big or
overlapping. Merge one at a time; stop at the first conflict:

```
for b in <branches>; do git merge --no-ff -q --no-edit -m "Merge $b" $b || break; done
git diff --name-only --diff-filter=U
```

Do not pass `--no-verify`: a merge commit runs the repo's `pre-merge-commit` gate, which is the point, and auto
mode refuses skipping it as undermining oversight.

## Resolve by kind

| Conflict | Resolve |
|---|---|
| two lists both appended to (test cases, rounds, notes) | keep both, in order (`union-log-merge`) |
| two branches fixed the same bug | keep one side whole (`git checkout --ours FILE`); run that file's selftest |
| the base rewrote what a branch extended | take the base's file, then port the branch's addition onto it by hand |
| installed copy and piece | resolve the piece, copy it over the copy, compare with `cmp` |

Then run `branch-integrate-collisions`: a clean merge can still be wrong.

## Finish

The full check once on the result (here `python -B workshop/bench/verifyGHM.py` -> `VERIFY OK`), then in the main
checkout `git merge --ff-only integ`, push, and open or update the PR. If the base moved meanwhile, merge it into
`integ` the same way, check again, push again.

## When

Fold many local work branches into one pull request branch - merge them in a separate integration worktree in a fixed order, resolve each conflict by kind, let the commit gate run, run the full check once at the end, fast-forward the PR branch and push. Use after a wave of helpers, or whenever several branches must land as one PR.
