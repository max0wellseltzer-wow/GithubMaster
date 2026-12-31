---
name: flow-blocks-sop
description: Builds a workflow from flow blocks with a done-test, bounded loops and a price. Use when the user asks for "a new workflow", a new flow, or to turn a routine into blocks.
---

# Building a flow (the SOP)

A flow is built from blocks the library has, in the order below. The runner and the file formats are in the
`flow-blocks` skill. Runner: `python {{GHM}}/loadout/skills/flow/flow-blocks/flow.py`, called `flow.py` here.

## Steps

1. **Goal and done-test.** One line for the goal. One command or look that says it is done ("the selftest prints
   OK", "the README's commands all run"). No done-test, no flow: ask the owner for one.
2. **Search before writing.** `flow.py list`. A flow there already? Run it, or `use` it in yours. Reuse beats new.
3. **Pick blocks.** Think, then do, then play, then decide. Use `first-hand` after any build: the work is not
   seen until it is used for real.
4. **Wire loops.** Every loop gets `max=N` and `until=<decide block>:<exit>`, and that decide block sits inside
   the loop. Name the way out for a dead end too (`until=save-gate:pass|drop`).
5. **A decide block at every exit.** The flow ends in a decide block (`save-gate`), then carry blocks
   (`receipts`, `handoff`). Nothing ends with "done" just because the steps ran out.
6. **Price it.** `flow.py run NAME --dry` prints the plan and its price in turns at every loop's max. Too
   dear? Lower a max or cut a block. Unattended? Put `budget: steps=N` in the flow (`usd=X` too if you want a $ cap).
7. **Check.** `flow.py check NAME` must say ok.
8. **Dry run.** Read the first block's filled text from `--dry`. Does it say what you mean?
9. **Run.** `flow.py run NAME --goal "..."`, then do each block and `flow.py done --note "..."` (decide blocks:
   `--exit`). Unattended: ask the owner every question first (`ask-once`), then `flow.py drive`.
10. **Read the log.** `flow.py log`. Which steps were MISSING their files, which loop hit max, which block
    took longest. Keep the flow, or change it and run again.
11. **Save a new block only when two flows need it.** One use: put the words in the flow's goal or a block's
    argument. Two uses: write `<repo>/.claude/flow/blocks/<name>.md`. The `harvest` block does this at the end.

End every long session with `use finale` (ask-ledger, first-hand, cleanup, retro, harvest, receipts, seeds,
save-gate, handoff), once every other assignment has succeeded.

## Compose in one line

```bash
python {{GHM}}/loadout/skills/flow/flow-blocks/flow.py compose my-flow ask-once --loop "inspire work first-hand save-gate" --max 4 --until "save-gate:pass|drop" --then "receipts handoff"
```

It writes `.claude/flow/flows/my-flow.flow` and checks it. `use:inspire-loop` among the blocks stacks a flow.

## Rules

- Every loop is bounded. Unbounded work is not a flow.
- A block does one thing. Two verbs in `does:`? Two blocks.
- A block's note says what happened, with the command that showed it, in one line.
- Never grade a step by its exit code alone; the evidence is in the note and the run folder.

## When

The standard way to build a workflow out of flow blocks - name the goal and its done-test, reuse library blocks, bound every loop, end at a decide block, price it, check, dry run, run, read the log. Use when the user asks for a new workflow, a new flow, or to turn a routine into blocks.
