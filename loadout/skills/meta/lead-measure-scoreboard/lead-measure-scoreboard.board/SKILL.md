---
name: lead-measure-scoreboard-board
description: "Prints a repo's lead-measure board: idle skill weight, listing cost and others, and which are unmeasured. Use for a weekly review, or asked 'how are our sessions doing'. Prints only."
---

# Lead measure scoreboard (board)

A board that is printed when asked, and not stored, cannot go stale in a file. This prints the measures the repo can
compute now, and marks the rest.

## Steps

1. Run the skill-usage count for the repo, over 30 days:
   `python3 -B {{GHM}}/loadout/skills/forge/skill-rent/rent.py <repo> --days 30`
   Its first line gives the skills listed, the unused count, and the idle listing cost.
2. Run the listing cost:
   `python3 -B {{GHM}}/loadout/skills/forge/skill-cost/cost.py <repo>`
   Its first line gives the listed skills and their tokens on every request.
3. Add any measure from the owner's recorded list (lead-measure-scoreboard-pick) that has its own command. Run it.
4. Print the board in the shape below. Put `not measured` where no command exists.

## Shape

```
BOARD <date> for <repo>
IDLE WEIGHT:   <n> of <m> skills unused in 30 days; ~<tokens> tokens per request
LISTING COST:  <n> skills, ~<tokens> tokens per request
<measure>:     <value>
<measure>:     not measured (<what would make it measurable>)
```

## Rules

- Print only. Do not write the board to a file.
- Use the numbers as the scripts print them. Do not round them up.
- A measure with no value is shown as not measured, never as zero.

## When

Print the lead-measure board for a repo on command - the idle skill weight from the usage counts and the skill listing cost, plus any other measure that has a command - and say which measures are not yet measured. Use for a weekly review, or when someone asks "how are our sessions doing". Prints only; stores nothing.
