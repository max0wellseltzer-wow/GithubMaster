---
name: assumption-ledger-file
description: Keeps dated premises in ASSUMPTIONS.md marked VERIFIED, ASSUMED or ELIMINATED. Use when asked to record or re-mark assumptions, or a fact proves one wrong. Never deletes, asks before writing.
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

## When

Use when asked to record, keep, update or re-mark premises or assumptions in a project's ASSUMPTIONS.md, or when a fact (a count, a test, a date) proves an assumption wrong - each premise one dated line marked VERIFIED, ASSUMED or ELIMINATED, old lines re-marked, never deleted. Asks before creating or adding to the file.
