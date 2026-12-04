# Recipe: ramble-forge (a spoken idea to one proven piece)

**Use it:** you have a loose idea, said out loud, for a guard, check or tool, and want it narrowed, checked against what exists, planned, built small and walked by strangers.
**Why:** an idea typed as one prompt gets built as its first guess. Four things make it land: the four questions
(outcome, output, done, good enough), the one thing it should do well, references before building, and a plan read
before tokens go into building.

## Steps

0. No idea yet? `python -B workshop/build/forge/forgeGHM.py well` lists what Max already asked for, unanswered first.
1. `python -B workshop/build/forge/forgeGHM.py args "<idea>"` (or `args well:<n>`). Read anything it says sounds close.
2. Run the workflow `ramble-forge` with those args. It stops after the bet and the plan.
3. Revise with `--notes`, then build with `--profile build`. The work lands on a `forge-<slug>` worktree branch.
4. `forgeGHM.py record <result.json>`. Merge the branch yourself after reading it.
5. `forgeGHM.py life` says how far each forged idea got (merged, in a stack, measured) and which have stalled.

The whole page: `workshop/build/forge/README.md`.

## Real example

`forgeGHM.py args "a guard that stops a session rebuilding a file that already exists"` lists `guards/loop/loop.cycle`
and `guards/rules/rules.base` before any agent runs. That is find-before-build at zero tokens.
