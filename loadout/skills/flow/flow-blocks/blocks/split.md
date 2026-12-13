---
name: split
kind: do
does: Cut the ask into 3-7 one-subject blocks in .flow/plan.md, each with out, check and effort; no other work.
in: goal
out:
cost: 2
---
Goal: {goal}.

This block only splits. Edit no file but .flow/plan.md (the flow.split hook refuses other writes while a split
is open). Read and search first: a good split knows where things are.
1. `python -B {{GHM}}/loadout/kits/guide/flow/flow.split/flow_split.py --lessons`: what past runs taught. Blocks that were sent back or ran slow were too big: cut finer there.
2. Write .flow/plan.md: `# Flow: <the ask in one line>`, then 3-7 blocks, each
   `## B<n> <one subject>` with `out:`, `check:`, `effort: high | low`. One subject a burst can hold whole.
   Each block's out feeds the next, and no out forbids what an earlier one uses. A check can fail, and an outside
   judge who may write nothing runs it: plain commands on files the repo has (a test file, a script, the tool
   on its own README), no file to make first, no quoted code like `python -c "..."`. effort high where taste or deep thought decides.
3. `python -B {{GHM}}/loadout/kits/guide/flow/flow.split/flow_split.py --check` must print OK. Already a plan for this goal that passes? Keep it.
4. Tell the owner the blocks, one line each.
The note you pass to `done`: the block count and B1's subject.
