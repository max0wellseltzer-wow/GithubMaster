I couldn't do the repo-wide search you asked for. I only have a file-read tool here, with no Grep and no directory listing, so **I ran no searches**. I can't name any function as having "no user at all" across the repo. What I could check is below.

## What's defined in loadout/blessGHM.py

There are no classes. There are 11 functions, plus the module-level `BLESSINGS` list and `UNUSED` constant:

| Name | Defined | Callers inside blessGHM.py |
|---|---|---|
| `shared` | loadout/blessGHM.py:37 | `denied` :45, `envs` :49, `drop_env` :53, `selftest` :159 |
| `denied` | :44 | lambdas in `BLESSINGS` :88, :91 |
| `envs` | :48 | lambdas in `BLESSINGS` :94, :102, :105, :108, :111–112 |
| `drop_env` | :52 | lambdas in `BLESSINGS` :102, :105, :108 |
| `stale_copies` | :59 | `fresh_copies` :70, `BLESSINGS` :118 |
| `fresh_copies` | :69 | `BLESSINGS` :118 (passed as the apply step) |
| `bench_envsafe` | :74 | `BLESSINGS` :121 |
| `bill_right` | :79 | `BLESSINGS` :123 |
| `report` | :127 | `apply` :133, `selftest` :152, :156, `__main__` :176 |
| `apply` | :131 | `selftest` :155, :162, `__main__` :175 |
| `selftest` | :140 | `__main__` :172 |

Every function is called somewhere inside the file. None is dead within the module itself.

## Notes on "used only by its own test"

- No function is used only by `selftest`. `report` and `apply` are also called from the command-line entry point (:175–176). Every other function feeds `BLESSINGS`, and both `report` (:128) and the entry point read that list.
- So whether these functions really have a user depends on whether anything runs `blessGHM.py` or imports it. That is the search I couldn't do.

## The one external file I read

- `.claude/settings.json`: none of its hook commands mention `blessGHM.py` (hooks at .claude/settings.json:168–381). The SessionStart hooks run `doctorGHM.py` (:294) and `readyGHM.py` (:331), not blessGHM. I didn't read either of those files, so whether they import or call blessGHM is **NOT CHECKED**.
- One finding you didn't ask for: the `deny.unused` blessing requires `Workflow` to be denied (loadout/blessGHM.py:34, :88). The deny list in .claude/settings.json:4–154 includes `ListAgents` (:125), `ReadNotifications` (:137) and `ShowOnboardingRolePicker` (:143), but not `Workflow`. So that blessing would report MISSING against this repo.

## NOT CHECKED

- Imports of `blessGHM` or any of its function names from other `.py` files, including `doctorGHM.py`, `readyGHM.py` and the bench at `workshop/bench/benchGHM.py`.
- References in `.claude/settings.local.json` or `.githooks/pre-commit`.
- `.md` command files (`.claude/commands/` or similar) and docs that mention `blessGHM.py`. CLAUDE.md doesn't exist at the repo root.
- Any separate test file for blessGHM.

To finish this, run a search like `grep -rn "blessGHM\|bless_\|stale_copies\|fresh_copies\|bench_envsafe\|bill_right\|drop_env" --include="*.py" --include="*.md" --include="*.json" .` and give me the output.
