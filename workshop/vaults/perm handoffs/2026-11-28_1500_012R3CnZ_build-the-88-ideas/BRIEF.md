# Shared brief for every helper building GithubMaster pieces

Work ONLY in `<WORKTREE>` (the lead session replaces this with its worktree's absolute path and branch).
Never cd to /home/user/GithubMaster itself. Never commit, never push, never `git add`. Other helpers write other
folders at the same time: touch ONLY the folders your task names. Do not edit README.md, PIECES.md, stacks, presets,
settings_merge.py, hookkit.py, config/. If you think a shared file needs a change, say so in your report.

## What a piece is
`loadout/<kind>/<thing>/<thing>.<variant>/` for guards and checks; kits sit one deeper:
`loadout/kits/<group>/<thing>/<thing>.<variant>/`. Each piece folder = `install.py` + one script (snake_case name,
unique across the repo, e.g. `mood_watch.py`, never generic like `main.py`).

COPY THE SHAPE OF THE EXEMPLAR EXACTLY:
- `loadout/kits/watch/watch/watch.since/install.py`
- `loadout/kits/watch/watch/watch.since/watch_since.py`
- shared helpers: `loadout/kits/hookkit.py` (read its docstring: event, run, root, home, git, load, save, context,
  deny, block, replace, prompt, command, sandbox, report). `settings_merge.kit(HERE, repo, script, {event: matcher})`
  is the whole install for a hook kit. For an on-demand tool with no hook, use
  `settings_merge.place(HERE, repo, script)` + `settings_merge.place(settings_merge.LOADOUT / "kits", repo, "hookkit.py")`.
- A check (kind `checks/`, run by the gate before session end and commit): install with
  `settings_merge.place(...)` then `settings_merge.check(repo, ['python -S -B .claude/hooks/<script> '])`.
  Look at `loadout/checks/rebuild/rebuild.island/install.py` for a check's install.

## Hard rules (the repo's gate refuses otherwise)
1. Every .py file starts with a docstring: first line = what it does in plain words; then usage lines
   (`python <GithubMaster>/loadout/.../install.py <repo>` in install.py; the hook/tool commands + `--selftest` in
   the script). The docstring is the only documentation.
2. Scripts: standard library only, run as `python -S -B`. Import hookkit via the exemplar's two lines
   (`HERE = ...`; `sys.path[:0] = [str(HERE)] + [str(p) for p in HERE.parents if p.name == "kits"][:1]`).
   Guards/checks are not under kits/: for them use
   `sys.path[:0] = [str(HERE)] + [str(p / "kits") for p in HERE.parents if p.name == "loadout"][:1]`.
3. Every script has `def selftest() -> int` that builds its own temp data (kit.sandbox()), tests the real logic
   (both the case it acts on and the case it must stay silent on), and returns kit.report("NAME", bad).
   `__main__`: `--selftest` runs it; otherwise `kit.run(reply)` for a hook, or argparse for a tool.
   install.py must NOT define selftest unless it really tests something.
4. NO duplicates: never define a function name of two+ words (e.g. `read_log`) that exists anywhere else in the
   repo, and never copy a function body from another file (same AST = refused, whatever the names). Prefer one-word
   function names. Reuse hookkit instead of re-writing git/stdin/json helpers. If several of YOUR pieces need the
   same helper, put it in one script and have the others import it from there (and copy it in install.py).
5. A hook never breaks a session: reply() returns None when it has nothing to say; kit.run swallows errors.
   Hook output must be short (a few lines). Refusals say why AND what to do instead.
6. Small: a script is ~60-150 lines incl. selftest. No network. No model calls.

## Verify before you report (run from the worktree root)
    python -S -B <each script> --selftest           # each prints "<NAME> OK"
    python -B <piece>/install.py $(mktemp -d)       # installs into a temp folder without error
    python -S -B loadout/checks/dupes/dupes.clones/dupes_check.py --all     # must print nothing, exit 0
    python -S -B loadout/checks/rebuild/rebuild.island/island_check.py --strict   # exit 0
Fix until all pass. Dupes check failures that name ANOTHER helper's new folder: rename your function.

## Report back (short)
One line per piece: path | what it does | selftest OK. Then any problem or shared-file change you need.
