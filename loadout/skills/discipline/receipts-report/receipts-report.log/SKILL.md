---
name: receipts-report-log
description: Logs every action so each claim in the final report points to a checkable receipt. Use when the user asks for receipts, 'prove it' or a checkable report, or a past report claimed work never run.
---

# Receipts (log)

A report that says "I ran the tests" is only as good as the speaker. Each action goes through a logger that numbers
it. The report then has to point at those numbers, and a checker tests each claim against the log.

## Steps

1. Ask the user for the log file path. Propose `receipts/LOG.jsonl` in the project folder. Start logging only after a yes.
2. Run each step through the logger, with the kind that fits:
   - `look` for reading, counting or searching:
     `python3 -B {{GHM}}/workshop/vaults/wayfinder/first-whole-preset/protocol-tripwire/cage.py log <LOG> look -- <command>`
   - `act` for changing something:
     `python3 -B {{GHM}}/workshop/vaults/wayfinder/first-whole-preset/protocol-tripwire/cage.py log <LOG> act -- <command>`
   - `act!` for a change that needs the user's yes first. Get the yes, in the user's words, before it runs.
   - `human` only for the user's real words, copied exactly: `... log <LOG> human -- yes <their words>`. Never invent one.
3. Each call prints `[receipt @N]`. Keep the number.
4. Write the report as BRAID-25 lines, with `@N` after each `did`, `saw` or `none` claim. The line form is in the
   source note `workshop/vaults/languages/receipt-cage.md`. Ask: "Save the report to <path>?" before writing it.
5. Check it: see receipts-report-check.

## Rules

- Anything changed outside the logger is invisible to the checker. Say so in the report.
- Every `act!` needs an earlier human `yes` that shares a word with the command.
- The logger's output is the proof. Do not paste your own summary of it as a receipt.

## When

Run every action and reading of a task through a receipt logger, so each claim in the final report can point to a numbered log entry that a script checks. Use when the user asks for receipts, "prove it", or a checkable report, or when a past report was caught claiming work that was never run. Asks for the log path before the first entry.
