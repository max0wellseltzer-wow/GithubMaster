# How to land a code change (for a session that has only the brain)

Taken from Max's rules (`global-CLAUDE.md`, `root-CLAUDE.md`) and the land-a-change skill (a full copy is in
`land-a-change-SKILL.md`; that copy also covers racing another session and merge conflicts). Checked on 2026-10-27.

## The steps, in order
1. Work in the project's folder, e.g. `C:\Autotrade\tv-core`, on its main branch unless the task names another.
   First read that project's rules: `_me/projects/<name>-CLAUDE.md`.
2. Run the tests the change touches, and keep their output short: `python -m pytest <test files> -q`. If a test is new,
   plant one bug and watch it go red.
3. `ruff check <paths>`: it must be clean.
4. Register every new test id in `<project>/tests.json`, then run that project's `tests/test_tests_json.py`.
5. `python C:/Autotrade/tools/precheck.py <the paths you changed>`: everything compiles and nothing is stray.
6. Run the full project check in PowerShell: `.\check.bat` inside the project (never bare `check.bat`). Do this before
   the first push of a session and after any change to shared code (tv-core). It passes when it exits 0 AND prints
   CHECK PASSED. Every project has its own `check.bat`. The full workspace check is `.\check_all.bat` in the root:
   it takes about 3 hours, it is a heavy job, and before it you run `Remove-Item Env:NoDefaultCurrentDirectoryInExePath`.
   Which check a tv-core change needs (D161 part 5): `.\check.bat` in each project that uses what changed;
   `.\check_all.bat` only for a contract change. (The land-a-change description's "check_all until CHECK_ALL PASSED"
   is older than D161; DECISIONS.md wins.)
   Before committing on a shared repo, take the writer-pen: `python -m tv_core.writer claim "<label>"` (the label is
   positional; keep the claim id it prints), land, push, then `python -m tv_core.writer release <claim-id>` within
   minutes. Look first with `python skill-library/writer-pen/pen_history.py --last 10`. Never force-release.
7. Commit in the project: `git add <files by name>` (never `-A`), and end the message with the Co-Authored-By line.
   Then `git push`. Never force-push.
8. If it is a submodule: in `C:\Autotrade`, `git add <project folder>` (that is the pointer) on main, commit, push.
   A plain root folder (tv-lens, tv-forge, tv-desk, tv-exec, brain, living_prompts) is committed in the root directly.
9. Post on #41 what changed and the commit shas (see `autotrade.md`).

The commit message ends with the attribution line the session's system reminder gives (on 2026-10-27:
`Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`).

## Limits
- The RAM limit (one heavy job at a time) is in `global-CLAUDE.md`, under "This PC".
- If another session is committing to the same repo, use the skill's `land.py` (see `land-a-change-SKILL.md`).
