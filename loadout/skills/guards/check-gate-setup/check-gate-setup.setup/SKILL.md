---
name: check-gate-setup-setup
description: Installs the check gate so a session cannot end, or commit, while a check fails. Use when a repo needs tests or lints to block session end or commits, or the owner asks for the gate. Asks first.
---

# Check gate setup (setup)

This installs the gate: a list of commands that must pass, run when a session tries to end, and with `--commits`,
before each commit made by any route. It adds one command per `--check`, and nothing else.

## Steps

1. Ask the owner before anything is written. Ask two things in one message:
   - "Which commands must pass? For example the repo's test command." Get each one exactly as it is typed.
   - "Should every commit run them too (not only the session end)?"
   Wait for both answers. A commit-time gate changes `core.hooksPath`: say so.
2. Install, with one `--check` per command. Add `--commits` only if the owner said yes:
   ```bash
   python3 -S -B {{GHM}}/loadout/checks/gate/gate.base/install.py <repo> --check "<command>" [--check "<command>" ...] [--commits]
   ```
   It refuses a repo that already uses another hooks folder, or has its own pre-commit hook. Report that refusal as it is.
3. Check the list the installed copy holds:
   ```bash
   python3 -S -B <repo>/.claude/hooks/check_gate.py --list
   ```
4. Ask before running the list. `--run` executes the owner's checks, which may be slow:
   ```bash
   python3 -S -B <repo>/.claude/hooks/check_gate.py --run
   ```
5. Report in this shape:
   ```
   CHECK GATE INSTALLED in <repo>: <count> check(s)
   stops a session end: yes
   runs before a commit: yes | no
   last run: pass | fail (<check>, first line of output) | not run yet
   ```

## Rules

- Do not install without the owner's yes, and only the commands he names. Do not invent a check.
- Never add `--no-verify` or change `core.hooksPath` by hand. The installer does the one allowed change.
- A failing check is reported with its first line of output. Never remove the check to get a pass.

## When

Install the check gate in a repo with the commands the owner names, so a session cannot end and (optionally) a commit cannot be made while a check fails. Use when a repo needs its tests or lints to block a session end or a commit, or after the owner asks for the gate. Changes settings, hooks and git config, so ask the owner first.
