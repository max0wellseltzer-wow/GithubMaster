---
name: budget-quote-quote
description: Opens a multi-step job with one line quoting its size and what gets cut first. Use when starting a rename, refactor or change plus tests, or asked 'how big is this'. Skip for quick questions and one-line fixes.
---

# Budget quote (quote)

A long turn that runs out of room cuts whatever came last, by accident. Quoting the size first, and naming
the planned cut, makes the cut a choice. This version only quotes; it does not stop the work.
For a turn that is too big for one go, use budget-quote-fork.

## Steps

1. Decide if the turn needs a quote. Skip it for a plain question, a one-line answer, or an edit to one
   file. Quote when the turn will likely need more than about five tool calls or more than two files.
2. Estimate the size from the request, in these three numbers:
   - tool calls: a rough count of the steps you expect,
   - files read: how many files you expect to open,
   - files changed: how many files you expect to edit.
3. Name the first cut. It is always commentary or extra prose, never a result, a check or a saved file.
4. Write the quote as one line, in this shape:
   `BUDGET: ~<calls> calls, <reads> reads, <changes> changes. First cut if it binds: <commentary>.`
5. Do the work. If a number grows past double its quote, say so in one line and carry on.
6. End the turn with the same numbers as actually used: `USED: <calls> calls, <reads> reads, <changes> changes.`

## Rules

- One quote line, at the top. Not a plan, not a table.
- The quote is an estimate. Label it with the word "~".
- If the user says "one gate only" or "survey, don't execute", that setting wins over your estimate.
- Never shorten a result, a check or a saved file to fit the budget. Cut prose first.

## When

Use at the start of any multi-step job (a rename across folders, a refactor, a change plus its tests) and when asked how big a job is - open with one line quoting its size (tool calls, files read and changed) and what gets cut first if the budget runs out. Skipped for quick questions and one-line fixes.
