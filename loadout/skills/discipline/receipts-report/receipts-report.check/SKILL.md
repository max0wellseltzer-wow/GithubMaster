---
name: receipts-report-check
description: Checks a receipt-backed report against its log, names failing claims and downgrades them. Use before sending a report that claims work was done, or asked 'can you prove that'. Asks before rewriting.
---

# Receipts (check)

A claim is only worth sending if the log backs it. This runs the checker on the report and fixes what fails, so
only claims that stand go out.

## Steps

1. Get the log path and the report path from the user, or from the last `receipts-report-log` run.
2. Run the checker:
   `python3 -B {{GHM}}/workshop/vaults/wayfinder/first-whole-preset/protocol-tripwire/cage.py check <LOG> <REPORT>`
3. Read each line it prints. `CAGED` lines failed. `STANDS` lines match the log. `QUOTED` lines use the log's own words.
4. For each CAGED line, pick one fix and say which:
   - add the right receipt, if a log entry really backs it,
   - change the claim to `recall` (from memory) or `guess` (assumed), with no receipt,
   - drop the claim.
5. Show the new report lines and ask: "Save the fixed report to <path>?" Write only after a yes. Run the check again, and show the verdict line.
6. Send the report with the verdict line. Say which claims are only STANDS and not QUOTED.

## Rules

- A receipted claim that contains `not` fails. Say what you found instead.
- The checker shows a meaning lie can still pass (the wording can keep one true word). Only QUOTED is strong.
- Never add a receipt to a claim to make it pass. The receipt must be the entry that backs the claim.

## When

Check a receipt-backed report against its log - each claim with a receipt number is tested by a script, every failing claim is named, and claims are downgraded to recall or guess where no receipt fits. Use before sending any report that claims work was done, read or found, or when someone asks "can you prove that". Reads the log; asks before rewriting the report.
