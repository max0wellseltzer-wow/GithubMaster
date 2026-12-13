# Recipe: a source to a stack

**Use it:** a video, article, transcript or a ramble describes a way of working, and you want it as pieces anyone can install with one command.
**Why:** the craft stack (2026-12-02) was built from a video's process by hand: 12 `makeGHM piece` calls, a stack
file written by hand, a family chosen per step by listing folders, and two overlaps (goal.line, recipe.bash) found
only after the twins were built. One plan file does the choosing in one place and shows what is near each line
before anything is written. A new family or group is still Max's call; the plan refuses it until he says yes.

## Steps

1. Distill the source once (recipe distill-source.md), or read it once. List its steps in order, each as what a
   piece would *do*, in one sentence. A step no hook or tool can hold (taste, "ship it") stays words in the
   stack's `#` lines.
2. For each step, look for a piece that already does it: `python -B workshop/build/lookGHM.py what <word>`, then
   `deck x find WORDS`. If a piece does it, name that piece and make nothing. If one half does it, extend it or
   join yours to it. (The `lookGHM.py near` and `makeGHM.py plan` helpers of PR 145 are not on master yet.)
3. Write the plan by hand in `scratch/<name>-plan.txt`: the `#` lines (what the stack is for, the source and its
   date), `stack: <name> | <pick it when>`, and one piece a line, in the source's order. A family is the thing the
   piece acts on (goal, scope, page, decide), not the source.
4. Make each piece with `makeGHM.py piece ...` (a new family or group is Max's call) and write the stack file.
5. Fill each piece (`makeGHM.py steps piece`). Pieces of one stack share code by import, never by copy (the gate
   refuses a copied body). Then, once: `benchGHM.py --map`, `benchGHM.py --stacks --only <name>`, `checkupGHM.py`, a README
   row, the gate.

## Real example

`loadout/stacks/craft.txt`: a video's build process, from "ramble" to "turn it into a skill", as 12 pieces in 8
existing families and one new family Max approved (`page`). `watch.design` imports `index.design`'s colour
reader, and `page.cta` and `page.ship` import `page.stranger`'s page reader. The plan that would remake the
stack: its `#` lines, `stack: craft | ...`, then one line per piece (`kits/limit/goal/goal.four | <sentence> |
UserPromptSubmit`, and so on).
