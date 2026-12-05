---
name: assumption-ledger-file
description: Keep a running ASSUMPTIONS file for a project - each unstated premise becomes one dated line with its mark (VERIFIED, ASSUMED, ELIMINATED), and old lines are only ever re-marked, never deleted. Use when an assumption will matter again in a later session, or when someone says "keep track of what we assume". Asks before creating or adding to the file.
---

# Assumption ledger (file)

A premise written down once can be checked later, when the answer it supports is about to be relied on. This keeps
one file of premises for the project. Nothing is written until the user says yes.

## Steps

1. Find the file: `ASSUMPTIONS.md` in the project folder. Run `ls` on the folder. If it is there, read its last
   20 lines. If it is not, propose creating it.
2. Pick the premises to record from the current answer. Use at most five per turn.
3. Show the user the exact lines you plan to add, and the file they go into. Ask: "Add these to <path>?" Wait.
4. After a yes, add one line per premise, in this form:
   `<YYYY-MM-DD> | <premise> | <mark> | <check or what would check it> | <OPEN or DONE>`
   Mark is VERIFIED, ASSUMED or ELIMINATED.
5. To change a mark later, show the old line and the new line, and ask first. Change only the mark and the
   status fields. Never delete a line.
6. Report the counts: `ASSUMPTIONS: <n> lines, <open> OPEN, <assumed> ASSUMED`.

## Rules

- Ask before creating the file and before every write. A yes covers only the lines shown.
- Never delete or rewrite a premise's text. A wrong premise is ELIMINATED with a reason, so the history stays.
- Use one line per premise. A `|` inside a field is written as `/`.
- Premises the user stated themselves are not recorded. The file holds only what was assumed.
