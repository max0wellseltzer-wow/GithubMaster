---
name: budget-quote-fork
description: Stops and offers a fork (cheapest slice now, whole job over turns, or another cut). Use when asked to do a big multi-file job 'all in this turn', a migration with tests and docs, or scope is unclear.
---

# Budget quote (fork)

Silently trying a huge request and truncating it is the failure this skill stops. Over-scope is a fork
the user chooses, not a gamble you take. This version stops and asks before doing the work.

## Steps

1. Read the request and estimate its size, as budget-quote-quote does: tool calls, files read, files changed.
2. Decide if it fits one turn. About five tool calls and two files is the rough limit. If it fits, stop here
   and do the work.
3. If it does not fit, find the cheapest slice that gives a real, checkable result this turn. Write it as
   one sentence.
4. Write the fork in the shape below and stop. Do not start any of the options.
5. Wait for the user's choice. If they say a different cut, use theirs.
6. After the choice, do the chosen slice. Name the first cut for it, as budget-quote-quote does.

## Fork shape

```
FORK: this request is about <n> turns of work (~<calls> calls, <reads> reads, <changes> changes).
  A  <the cheapest slice, one sentence>, done this turn. Result: <what you will be able to check>.
  B  the full job, in <n> turns: <turn 1>, <turn 2>, ... .
  C  <another cut, if one makes sense>.
Which one? Or say the cut you want.
```

## Rules

- Give one recommended letter, and say why in five words or fewer.
- A dial the user already set (for example "one gate only") is the answer. Do not ask again.
- Do not start option B while waiting. Starting it is the same gamble.
- If the request is unclear, ask about the scope first, with your best guess in the question.

## When

Use when asked to do a big multi-file job "all in this turn" (a migration, every call site plus tests plus docs, a whole folder rewritten) or when scope is unclear - stop and offer a fork, the cheapest slice you can finish now, the whole job over several turns, or another cut, and let the user choose. Pairs with budget-quote-quote.
