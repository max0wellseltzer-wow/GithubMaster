---
name: guard-authoring-guard
description: Scaffolds a new guard (PreToolUse hook that refuses a call), with script, selftest and installer. Use when asked for a new guard, a hook that blocks a command, or 'make a guard for X'. Refuses nothing until set.
---

# Guard authoring (guard)

GithubMaster's guards share one shape: a script that reads the tool call on stdin and refuses with exit 2, a
`--selftest`, and an `install.py` that copies the script into a repo and wires it. This scaffold makes that
shape in one step, so a new guard starts in the same layout as the rest.

## Steps

1. Ask the owner for two things: the name (kebab-case, for example `no-lockfile-edit`) and the variant
   (`base` unless he wants a second version of the same idea). Ask what the guard should refuse, in one line.
   Check that no folder already holds the name:
   ```bash
   ls {{GHM}}/loadout/guards/ | grep -x "<name>"
   ```
2. Write the folder. This creates new files in GithubMaster, so only after the owner's yes:
   ```bash
   python3 -S -B {{GHM}}/loadout/skills/guards/guard-authoring/scaffold_guard.py <name> <variant> --kind guard
   ```
   It refuses a folder that exists, and a name that is not kebab-case.
3. Set the pattern in the new script: the `PATTERN` line, and the `decide` function for anything more than a text
   match. Then run its selftest: it must print `<NAME> OK`.
4. Run the duplicate check on GithubMaster so the new folder adds no twin:
   ```bash
   python3 -S -B {{GHM}}/loadout/checks/dupes/dupes.clones/dupes_check.py --all
   ```
5. Report in this shape:
   ```
   GUARD SCAFFOLDED: loadout/guards/<name>/<name>.<variant>/
   files:   <name>_guard.py (edit), install.py (ready)
   selftest: PASS | FAIL (line)
   still to do: set PATTERN, write its selftest cases, then install with install.py
   ```

## Rules

- Only write after the owner's yes on the name and the purpose. Never pick a name for him.
- The scaffold does nothing until edited: a guard with an empty pattern refuses nothing. Say so in the report.
- A new guard touches the shared gate only through its installer. Do not edit the other guards.

## When

Scaffold a new guard (a PreToolUse hook that refuses a call) in GithubMaster's layout, with its script, its --selftest and its installer, ready to edit. Use when someone asks for a new guard, a hook that blocks a command or edit, or "make a guard for X" in this repo. Writes one new folder; the guard refuses nothing until its pattern is set.
