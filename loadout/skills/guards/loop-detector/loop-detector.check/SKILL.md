---
name: loop-detector-check
description: Checks the edit-loop detector works and says whether a session goes in circles. Use when a session edits one file back and forth, two rules seem to fight, or to confirm the detector is installed.
---

# Loop detector (check)

A session can go in a circle: version A fails one test, version B fails another, and it writes A, B, A, B until
its context is spent. The loop detector refuses, once, an edit that would put a file back a third time into
content it already held. This check tests it and reads whether the repo wires it.

## Steps

1. Run the detector's own test, which needs no repo:
   ```bash
   python3 -S -B {{GHM}}/loadout/guards/loop/loop.cycle/loop_cycle.py --selftest
   ```
   It must print `LOOP CYCLE OK`.
2. See whether the repo's settings wire the detector:
   ```bash
   grep -c "loop_cycle.py" <repo>/.claude/settings.json
   ```
   Zero: not installed. Say so. Do not install it from here.
3. If the session has edited one file back and forth, list the states in order (A, B, A) and name the two
   rules or tests that pull against each other. Stop editing, and ask the owner which rule wins.
4. Report in this shape:
   ```
   LOOP DETECTOR: selftest <PASS | FAIL>, installed <yes | no>
   file:     <path>, held <n> versions, back to a held one <n> times
   fighting: <rule or test A> vs <rule or test B>
   ask:      <the one question for the owner>
   ```

## Rules

- A refusal from the detector is a question, not a wall: the same edit sent again goes through.
- Only a repeat of an exact content counts. A loop whose versions differ by one character each round is not caught.
- Installing the detector changes the repo's settings. Use `loop-detector-install` and ask first.

## When

Check that the repo's edit-loop detector works, and say whether a session is going in a circle (the same file put back into bytes it already held). Use when a session edits the same file back and forth, when two rules seem to fight, or to confirm the loop detector is installed. Runs its own selftest; installs nothing.
