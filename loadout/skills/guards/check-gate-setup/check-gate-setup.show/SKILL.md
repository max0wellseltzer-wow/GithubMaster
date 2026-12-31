---
name: check-gate-setup-show
description: Shows what the check gate runs and whether it blocks session end and commit. Use when asked "what checks run here", before blaming a check, or to see if the gate is set up. Read only.
---

# Check gate setup (show)

The gate is a list of commands in `config/checks.txt`. Each must exit 0. The gate runs them when a session tries
to end (the Stop hook) and, when wired, before every commit (the pre-commit hook). This report shows the list and
whether each part is wired. It changes nothing.

## Steps

1. Print the list, without comments and blank lines:
   ```bash
   grep -v '^#' <repo>/config/checks.txt | grep -v '^$'
   ```
   No file: the gate has no list. Say so.
2. Is the session gate wired (the Stop hook)?
   ```bash
   grep -c "check_gate.py" <repo>/.claude/settings.json
   ```
3. Does every commit run it?
   ```bash
   git -C <repo> config core.hooksPath; grep -c "check_gate.py" <repo>/.githooks/pre-commit
   ```
   `core.hooksPath` must be `.githooks` and the second count must be 1.
4. Report in this shape:
   ```
   CHECK GATE: <count> check(s)
   <command>
   stops a session end: yes | no
   runs before a commit: yes | no | a different hooks folder is set (<path>)
   ```

## Rules

- Read only. Do not edit `config/checks.txt`: sessions are denied it, and only an installer adds a line.
- A check that fails is a result to report, not a reason to remove it.
- If a check is missing that the owner expects, say which installer adds it, then ask before running it.

## When

Show what the repo's check gate runs (config/checks.txt), whether it stops a session from ending and whether every commit runs it. Use when someone asks "what checks run here", before a commit or a session end is blamed on a check, or to see if the gate is set up. Reads only; changes nothing.
