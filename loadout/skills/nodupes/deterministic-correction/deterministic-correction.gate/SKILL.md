---
name: deterministic-correction-gate
description: Turns a repeated correction into a gate check that fails while the banned pattern exists. Use after deterministic-correction-scan shows the pattern and the owner says yes. Asks first.
---

# Deterministic correction (gate)

This writes the check. It is a small script that exits 1 naming each line that matches the banned pattern, and
it is added to the gate's list through the one sanctioned route, so a session cannot end while the mistake is in
the files. Nothing is written until the owner has seen the scan and said yes.

## Steps

1. Confirm the pattern, the glob and the reason with the owner. Show the scan result from `deterministic-correction-scan`.
   Ask for a yes in one line: "Write a check that fails on <pattern> in <glob> and add it to the session gate?"
   Wait for the yes.
2. Write the check and add it to the gate. Name it in kebab-case, for example `no-eval-on-input`:
   ```bash
   python3 -S -B {{GHM}}/loadout/skills/nodupes/deterministic-correction/correction_check.py <repo> --write <name> '<pattern>' --glob '<glob>' --why "<why>"
   ```
   It writes `<repo>/.claude/hooks/<file>` and adds one line to `config/checks.txt`. `<file>` is the name with each `-`
   turned into `_`, plus `_check.py`: `no-eval-on-input` writes `no_eval_on_input_check.py`.
3. Run the written check now, on the repo, and read its result:
   ```bash
   python3 -S -B <repo>/.claude/hooks/<file> <repo>
   ```
   Exit 1 lists the matches: the owner fixes them, or the check stays red and the session will say so.
4. Report in this shape:
   ```
   CORRECTION CHECK WRITTEN: <name>
   file:   .claude/hooks/<file>
   gate:   added to config/checks.txt
   now:    pass | fail (<count> match(es): <path>:<line>, ...)
   ```

## Rules

- Never edit `config/checks.txt` by hand. Sessions are denied it, and the writer above is the only route.
- The check is only as good as its pattern. A pattern that flags allowed uses fails the gate for nothing: narrow it first.
- Do not remove a check to get a pass. If it is wrong, say so and let the owner change it.

## When

Turn a repeated correction into a check the gate runs - a script that fails while the banned pattern is in the repo, added to the gate's list so a session cannot end with it. Use after deterministic-correction-scan shows the pattern and the owner has said yes. Writes a file and changes the gate's list, so ask first.
