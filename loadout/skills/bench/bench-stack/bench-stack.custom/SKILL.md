---
name: bench-stack-custom
description: Checks a chosen list of GithubMaster pieces installs together in a throwaway repo without clashing. Use before adding a piece to a preset, or when asked 'can these pieces go in one repo'. No tokens; writes no repo.
---

# Bench stack (custom)

Installs the pieces you name, in the order you name them, into a throwaway repo, and says whether the stack holds
(no clash, nothing dropped, nothing overwritten, every start check still passes).

## Cost

No model is used. Nothing is written into a repo you own, and STACKS.md is not rewritten by this mode.

## Steps

1. Pick the pieces by their path under the catalogue, e.g. `starts/seed/seed.base` and `kits/limit/deny/deny.base`.
   Check each exists: `ls {{GHM}}/loadout/<path>`.
2. Run, in the order you want them installed:
   ```bash
   python3 -B {{GHM}}/workshop/bench/benchGHM.py --stack <piece> <piece> ...
   ```
3. Read the one line: `STACK OK <pieces>` or `STACK FAILS at <piece>: <verdict>`. The verdict names the clash:
   `needs-X`, `duplicate-guard`, `needs-empty`, `drops`, `overwrites`, `not-idempotent`, `breaks-check` or `error`.
4. If it fails, try the same pieces in another order, or drop the piece that clashes, and run it again.
5. An unknown piece is refused with `REFUSED: not a piece`. Fix the path.

## Report

```
STACK:   <pieces in order>
RESULT:  STACK OK | STACK FAILS at <piece>: <verdict>
TRY:     <next order or drop, or none>
```

## Rules

- A stack that holds here is proven only for the pieces named. Its forever-costs need `bench-stack-named` or a real session.
- Pieces that install a start must be the start's first piece: say so if the order matters.

## When

Check that a chosen list of GithubMaster pieces installs in order into a throwaway repo without a clash, and say whether the stack holds. Use before adding a piece to a preset, or when asked whether two or more pieces can go in one repo together. No tokens; writes nothing into any repo.
