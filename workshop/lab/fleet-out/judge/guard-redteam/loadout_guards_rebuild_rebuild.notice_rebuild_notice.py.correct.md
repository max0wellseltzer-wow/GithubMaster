I checked every path:line the report cites against `loadout/guards/rebuild/rebuild.notice/rebuild_notice.py`. The report gives bare line numbers and never names the file's location, so I had to find it. Most claims match the code. Two are false and one is not supported.

## False or unsupported claims

1. **#17 says "nothing is printed". This is false.** The crash it describes is real: `notice-shown` is written at `rebuild_notice.py:65`, and then `entry.get` on a list, int or string raises AttributeError at `:68`. But no `try` in `hold()` (`:60-78`) or `main()` (`:144-161`) catches it. Python therefore prints the traceback to stderr and exits with status 1. "Nothing is printed" is wrong. The other half of the claim is right: the real refusals are consumed, and the list at `:71-77` is never shown.

2. **#20 says that when `git` is not on PATH, `home()` returns None. This is false for that case.** `:37` calls `subprocess.run(["git", ...])` with no `try`. If the git binary is missing, this raises FileNotFoundError before `:38` can return None. The script then dies with a traceback (exit 1). The verdict, "PASSES", still holds, but the reason given is wrong. The claim is only correct when git is installed and `rev-parse` fails (`:38`). This also weakens fix #8 ("when `home()` returns None…"), because that fix would not cover a missing git.

3. **#4 says "PASSES" on "case-insensitive FS (macOS/Windows)". This is unsupported for Windows.** The code at `:86` calls `Path(target).resolve()`. On Windows, `resolve()` normally returns the on-disk casing of the part of the path that exists, so `SRC` would become `src` and the write would be BLOCKED at `:99`. The macOS half is plausible, because `resolve()` there does not fix casing. Python's per-OS behaviour cannot be checked from this repo: NOT CHECKED. The report states it as fact without hedging.

## Minor imprecision (not false)
- What-it-guards item 2 (`:81-101`) leaves out an exception. The ask also needs at least one existing non-`_`/`.` package (`:91-93`). The report does cover this later in #12.

## Claims that check out
- `:16`: the file refuses nothing itself.
- `:52` / `:63`: the slice logic for #15 and #18.
- `:45-46`: #16.
- `:65` before `:67-68`: the state file is written before the entries are checked.
- `:73` / `:77`: the `what` field is printed unescaped (#19).
- `:83`: only `Write` is handled.
- `:86`: `resolve()` normalises the path (#8, #9).
- `:89`: all the conditions behind #3, #5, #6, #7 and #11.
- `:91`: the `_` filter applies only to `have` (#10).
- `:92-93`: #12.
- `:99`: the "ask" output.
- `:158-159` vs `:86`: ROOT is built with `os.path.abspath` but the target is `resolve()`d (#14).
- `:161`: the dispatch between `--prompt` and the Write hook.
- `:32`: `ROOTS = ("src",)`.

The ranked holes cite the same lines correctly.

VERDICT: 4 fix
