---
name: keystone-cycle-baseline
description: "Sets a project's progress measure: countable units, the user's yes, the starting numbers. Use when a long project starts, or asked 'how do we measure progress' or 'what counts as done'."
---

# Keystone cycle (baseline)

A cycle needs a measure to score against. Without one, every session looks like progress. This sets the
measure once, with the user's yes, and records the starting point. It runs before any build.

## Steps

1. Ask the user what the project's outcome is, in one sentence. Use the goal-anchor words if they exist.
2. Propose 3 to 5 progress units. A unit is something a script can count, for example:
   - a check that was failing and now passes, and that can fail on purpose,
   - a capability the user can run end to end from one command,
   - a defect that is closed and has a test that now catches it.
   Not progress: lines of code, documents written, or tests that never failed.
3. For each unit, give one example of how it would be counted, with a command.
4. Ask: "Are these the units? Change any you do not want." Wait for the answer.
5. Count the starting numbers now, with real commands: how many checks run and pass, how many capabilities
   work end to end. Show the exact output of each command.
6. Ask: "Save the measure and the baseline to <path>?" Propose the path, for example `progress/METRIC.md`.
   Write it only after a yes.

## Baseline shape

```
UNITS:    <the agreed units, numbered>
COUNTED BY: <one command per unit>
BASELINE: <unit 1>: <n> | <unit 2>: <n> | ...   (date <today>)
OWNER CHOICE: <the user's yes, and any change they made, verbatim>
```

## Rules

- The user agrees to the units. Do not decide them alone.
- A unit must be countable by a command that someone else can run.
- Record the baseline with its date. Later numbers are compared to this line only.
- If the count shows no units at all, say so and ask the user one question about the goal.

## When

Set up the progress measure for a project before any build - list the progress units a script can count, get the user's yes, and record the starting numbers so later cycles can be compared. Use at the start of a long project, or when someone asks "how do we measure progress" or "what counts as done".
