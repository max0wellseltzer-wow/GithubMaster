---
name: keystone-cycle-cycle
description: "Runs one build cycle: pick one target, failing proof first, smallest change, attack it, report numbers. Use for a feature or fix that must show progress, or on 'one target at a time' or 'prove it first'."
---

# Keystone cycle (cycle)

Specs grow and progress does not. A cycle works one target at a time, and the proof is written before the code,
so the build can be checked. Each cycle ends with a report that a script can back up.

## Steps

1. Name the progress measure for this project, in one line. If there is none, run keystone-cycle-baseline first.
2. List the candidate targets (at most five). For each, score it: expected progress units divided by cost
   (cost = calls and files, from budget-quote-quote). Show the ranking and the arithmetic.
3. Pick the top one. It must be the smallest change that moves the measure. Only one target at a time.
4. Write the proof first, as a check you can run. It has three parts:
   - positive: the target works on a good input,
   - planted failure: a bad input is refused,
   - null: random or empty input does not pass.
5. Run the proof now. It must FAIL, and the failure must be the reason you stated. A check that has never
   failed proves nothing.
6. Build the minimum that turns the proof green. Anything else goes on a "later" list, unbuilt.
7. Attack it. Write the strongest reason it might be wrong, then run the check that would show that.
8. Report in the shape below. Put the numbers from the script output, not from memory.
9. Stop rule: if two cycles in a row add zero progress units, stop building. Write the reason (wrong measure,
   blocked input, or target too big) and ask the user one question.

## Report shape

```
TARGET: <name> - chosen because <score arithmetic>
PROOF:  <check name> failed first with: <the failure line>
BUILT:  <files changed, one line each>
ATTACKS: <the reason it might be wrong> -> <what the check showed>
PROGRESS: +<units> this cycle, <running total> total
NEXT:   <next target and its score>
```

## Rules

- One target per cycle. Do not start a second until the first is done or reverted.
- The proof is written before the code, and it has to fail first.
- Every number in the report comes from a script run this cycle.
- Do not write the cycle report to a file unless the user asks. Ask first if they want it saved.

## When

Run one build cycle the keystone way - pick one target by progress per cost, write its failing proof first, build the smallest change, attack it, then report with numbers from a script. Use for a feature, fix or piece where you must show real progress, or when someone says "one target at a time" or "prove it first". Needs a progress measure; for setting one up use keystone-cycle-baseline.
