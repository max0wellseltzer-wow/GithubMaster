---
name: lead-measure-scoreboard-pick
description: Proposes 3 to 5 computable lead measures for a repo's sessions. Use when asked 'what should we measure', or before setting up a weekly review of session quality. Records nothing without a yes.
---

# Lead measure scoreboard (pick)

A lag measure (the bill, the finished count) comes too late to steer by. A lead measure is a number you can see during the
work that predicts the result. This picks a few, and only those the repo can compute today.

## Steps

1. Ask the owner what a good session looks like here, in one sentence. Use it to pick measures.
2. Offer candidates from these families, and keep those that fit the repo:
   - goal kept: share of sessions with exactly one goal written,
   - shutdown kept: share of sessions that end with a next step written,
   - cost of context: tool-result share of the context, or bytes of the start context,
   - idle weight: skills listed and never used in 30 days.
3. For each candidate, give the command that prints it now. If no command exists, mark it `not measured` and say what would
   make it measurable. Do not invent a number.
4. Pick three to five. Show the table in the shape below.
5. Ask: "Record these measures in <path>?" Propose a path. Write only after a yes.

## Shape

```
LEAD MEASURE  | WHAT IT PREDICTS      | COMMAND                                  | NOW
<name>        | <the result it leads> | <command>                                | <value or not measured>
```

## Rules

- Three to five measures. More than five cannot be watched.
- A measure with no command is not a measure yet. Mark it so.
- Do not record anything before the yes.

## When

Choose three to five lead measures for a repo's sessions - numbers that predict whether a session goes well, each with the command that prints it - and check that each one can actually be computed here. Use when someone asks "what should we measure", or before setting up a weekly review of session quality. Proposes only; records nothing until the owner says yes.
