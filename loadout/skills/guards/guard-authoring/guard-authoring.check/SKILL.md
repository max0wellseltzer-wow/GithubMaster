---
name: guard-authoring-check
description: Scaffolds a new check the gate runs, with script, selftest and installer. Use when asked for a new check or enforced verdict, or 'make a check for X'. Writes one folder; finds nothing until faults() is written.
---

# Guard authoring (check)

A check gives a verdict: it exits 0 or it does not, and it names each fault. The gate runs each check listed in a
repo's `config/checks.txt`. This scaffold makes a check in the same shape as the repo's own checks, ready to edit.

## Steps

1. Ask the owner for the name (kebab-case, for example `no-stray-logs`), the variant (`base` unless he wants a
   second version), and in one line what the check must verify.
   Check that no folder already holds the name:
   ```bash
   ls {{GHM}}/loadout/checks/ | grep -x "<name>"
   ```
2. Write the folder. This creates new files in GithubMaster, so only after the owner's yes:
   ```bash
   python3 -S -B {{GHM}}/loadout/skills/guards/guard-authoring/scaffold_guard.py <name> <variant> --kind check
   ```
   It refuses a folder that exists, and a name that is not kebab-case.
3. Write `faults(root)` in the new script: return a list of strings, one per fault. Then run its selftest; it
   must print `<NAME> OK`.
4. Run the duplicate check on GithubMaster so the new folder adds no twin:
   ```bash
   python3 -S -B {{GHM}}/loadout/checks/dupes/dupes.clones/dupes_check.py --all
   ```
5. Report in this shape:
   ```
   CHECK SCAFFOLDED: loadout/checks/<name>/<name>.<variant>/
   files:    <name>_check.py (edit), install.py (ready)
   selftest: PASS | FAIL (line)
   dupes:    clean | <pair>
   still to do: write faults(), its selftest cases, then install with install.py
   ```

## Rules

- Write only after the owner's yes on the name and the purpose. Never pick a name for him.
- A check that finds nothing passes: the scaffold passes by design, so say that it proves nothing until faults() is real.
- Do not edit the gate or the other checks from here.

## When

Scaffold a new check (a command the gate runs that must exit 0, naming each fault) in GithubMaster's layout, with its script, its --selftest and its installer, ready to edit. Use when someone asks for a new check, a verdict the gate should enforce, or "make a check for X" in this repo. Writes one new folder; the check finds no fault until its faults() is written.
