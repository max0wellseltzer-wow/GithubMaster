---
name: fail-prefetch-session
description: Installs a start hook giving each session the failing test lines and source files. Use when a repo often starts sessions with a red suite. Asks first; runs tests at every fresh start.
---

# Fail prefetch (every session)

Installs a SessionStart hook in the repo. At each fresh start (not resume, not after a compaction) the tests run,
and failing lines plus imported source files are handed to the session. Measured on GithubMaster's bench
(workshop/research/2026-11-25_harness-stacking; the numbers are in loadout/kits/test/tests/tests.prefetch/install.py): about -40% tokens on one-shot fix
sessions, about zero on long multi-step sessions.

## Cost and effect (say this, then ask)

- Every fresh session start runs the repo's tests, capped at 60 seconds (`GHM_TESTS_SECONDS`).
- When all tests pass, the hook says nothing and costs no tokens.
- Ask: "Install the start-of-session test hook into <repo>? Every fresh start runs its tests first." Wait for yes.

## Steps

1. Confirm the repo has a `tests/` folder and pytest runs: `python3 -m pytest -q --tb=line -p no:cacheprovider`.
2. Install (writes into the repo only):
   ```bash
   python3 -B {{GHM}}/loadout/kits/test/tests/tests.prefetch/install.py <repo>
   ```
   It is safe to run again: the hook is added once.
3. Run the installer's test:
   ```bash
   python3 -B {{GHM}}/loadout/kits/test/tests/tests.prefetch/install.py --selftest
   ```
4. Check `.claude/settings.json` names `tests_hook.py` under `SessionStart`.
5. Report the install and the selftest line.

## Undo (print it, do not run it)

- remove the SessionStart entry that names `tests_hook.py` from `<repo>/.claude/settings.json`
- delete `<repo>/.claude/hooks/tests_hook.py`

## Rules

- Ask before installing. Never install into a repo the user did not name.
- Not worth it for a session that only works through a long multi-step plan: it helps when work starts from a red suite.

## When

Install a start-of-session hook that runs the repo's tests and hands any failing lines and their source files to each new session. Use when a repo often starts sessions with a red suite and every bug-fix session should start from the failing code. Asks first - runs tests at every fresh start.
