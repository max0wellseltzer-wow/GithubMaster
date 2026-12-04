## Fact-check of `commit-history/1bdc3df8.md`

I opened every file the answer cites: `union_logs.py`, `queue_status.py`, `.github/workflows/ci.yml` and `SKILL.md`. Almost every path:line says what the answer claims. One claim is partly false and two have nothing behind them.

### False or unsupported claims

1. **Wrong: "Rows whose text starts with `--` or `++` are lost … (`:25`)"** (answer line 17). The filter is `line.startswith(sign) and not line.startswith(sign * 3)` (`union_logs.py:25`). An added row whose text starts with `--` shows up in the diff as `+--…`. That does not start with `+++`, so the row is kept. Only added rows starting with `++` are dropped, because they show up as `+++…`. The real effect on the `--` side is different. A *removed* row starting with `--` shows up as `---…` and gets filtered out. So the "branch removed rows" refusal (`union_logs.py:30-31`) can miss it, and the row is also left out of the `have` set (`:33`). The answer names the right line but gets the effect wrong.

2. **Unsupported: "Why: on 2026-11-30, `exams.txt` and `usage.txt` re-conflicted on the waiting PRs after nearly every merge"** (answer line 4). No citation is given. `SKILL.md:35-38` only says that every merge into master *can* re-conflict these logs. It says nothing about this happening "after nearly every merge" on that date.

3. **Unsupported (no citation, not run): "A change to the last line's trailing newline shows up as a removal and triggers a refusal"** (answer line 18). This is likely, given that `changed()` reads plain `git diff` output (`union_logs.py:24-25`), but nothing was run to show it.

### Claims that check out
- `union_logs.py:28-38`: writes master's copy, then the branch's new rows. It skips rows already in master or removed there, and refuses if the branch removed rows (`:30-31`, `:33-34`).
- `queue_status.py:45-50`, `:62-63`, `:188-193`: `--skip-os` filters the runs in `checks()` and in `waiting()`, and is wired up through `SKIP_OS[:]`.
- `:87-88`: the conflict list stops at the blank line in the `merge-tree` output.
- Skipped runs are removed before anything is counted (`:49-50`). `failure` is in `STOP` (`:97`), and `"no checks"` is at `:81-82` and `:98`.
- `ci.yml:29,62,98`: the matrices include ubuntu and windows. `ci.yml:24,29`: the job name holds the lowercase `macos-latest`, and `in` is case-sensitive.
- `SKILL.md:52` does say "first run on master". `ci.yml:6-10` has `pull_request:` with no label condition, and `macos-latest` is in the matrix. That contradicts `SKILL.md:55-56` ("runs macOS on master (or a PR labelled `macos`) only").
- The merge call (`queue_status.py:164-165`) goes through `run()`, which defaults to `check=True` (`:36-38`).
- `origin/master` is the default at `union_logs.py:28`. `:64` calls `union()` without a base. `git show` at `:32` uses `check=True` (`:19`), so it fails if master lacks the file.
- The selftest uses `mkdtemp` and never cleans it up (`:42`). At `:54` the failure text and `UNION_LOGS FAILED` are joined with no newline. CI runs `benchGHM.py --selftests` (`ci.yml:49-50`).
- SKILL.md has the "same fix on both sides" rule (`SKILL.md:39-40`) and the `--skip-os` text (`:51-52`).

NOT CHECKED: the commit diff itself, i.e. whether these lines were actually *added* by commit 1bdc3df8.

VERDICT: 4 fix
