---
name: falsifier-first-manual
description: Names the cheapest check that would fail if the change were wrong, then runs it. Use before editing or building, when tests get picked only after the build, or asked 'how do we know it works'.
---

# Falsifier first (manual)

A test picked after the build is picked to pass it. Pick the falsifier first: the cheapest check that could
prove the change wrong. Pick an existing check where you can (a test, a script's selftest, a grep, a linter).
For the version that installs a hook which enforces this, use `falsifier-first-hook`.

## Steps

1. Before the first edit, write two lines in your reply:
   ```
   Change: <what changes, one line>
   Falsifier: <command>
   ```
   The falsifier is the cheapest command that FAILS if the change is wrong. One falsifier per change.
2. Run the falsifier on the untouched code. Note the result. If it already fails before any edit, stop and
   say so: the premise is wrong, and no edit is needed yet.
3. Make the change.
4. Run the same falsifier again, the same command, unchanged. Note the exit status and the last lines.
5. Ask one question: would this check have gone red if the change were wrong? If no, the falsifier is too weak.
   Pick a sharper one, run it, and report that one. Do not edit the falsifier to make it pass.
6. End the reply with the falsifier line and its result.

## Report

```
CHANGE:    <one line>
FALSIFIER: <command>
BEFORE:    pass | fail (<last line>)
AFTER:     pass | fail (<last line>)
VERDICT:   held | broke | too weak (<why, and the sharper one>)
```

## Rules

- Name the falsifier before the edit, never after.
- The same command, unchanged, before and after.
- A falsifier that cannot fail proves nothing. Say so instead of reporting a pass.
- Cost: nothing but the command's own run time.

## When

Before a code change, name the cheapest existing check that would fail if the change were wrong, then run it before the reply ends. Use before editing or building anything, when a test is picked only after the build, or when someone asks how we know it works. Writes the Falsifier line by hand; installs nothing.
