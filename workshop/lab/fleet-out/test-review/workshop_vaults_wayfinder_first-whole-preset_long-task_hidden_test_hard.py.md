# Review of `hidden_test_hard.py`

Every check can fail when its function is missing, because a missing function raises an exception and the error is counted (`:515-521`). The flags below are about checks that **pass even when the behaviour is wrong**, or whose expected value comes from the code under test. Scores are partial: each check counts on its own in `CHECKS n/m` (`:525`). So a check that a stub can pass earns credit even when its sibling checks fail.

## Checks that are real (no change needed)

| Check | Why it can fail |
|---|---|
| `*.selftest` (`:49-58`) | Uses the AST to require that `selftest` calls the function by name, and that `--selftest` exits 0. Note: `:86-89` and `:127-130` both register `where/programs/stacks/hooks.selftest`. The second one overwrites the first with the same function, so nothing breaks, but the code is repeated. |
| `*.doc` (`:61-63`) | Checks the module docstring with a regex. NOT CHECKED: whether the current docstrings already contain `--programs` and the other forms, which would make the check pass before any change. |
| `*.refusal`, `*.code64` (`:66-79`) | Run the real subprocess and check stdout, stderr and the exit code. |
| `*.code` (`:105-108`) | Checks that the docstring starts with the code word. |
| `*.strong` (`:111-124`) | Real mutation test: it inserts `return <junk>` into the function and requires `--selftest` to fail. |
| `where.plus` (`:146-156`) | The expected value comes from the JSON files, not from the code. |
| `stacks.cli` (`:227-236`), `stacks.included` (`:212-224`) | Expected values come from the stack files and `read_stack`. Both also guard against a vacuous pass (`len(want) > 1`, `assert none`, `assert via`). NOT CHECKED: whether `apply.where` exists in applyGHM.py. |
| `hooks.fn`, `hooks.bom` (`:239-265`) | Build their own fixtures and hard-code the expected values. |
| `cold.fn`, `cold.keys` (`:281-294`) | Hard-coded values that tell count from sum (`cold` 2+1 gives 2, not 3). |
| `pct.fn`, `pct.half`, `pct.dot0` (`:297-318`) | Hard-coded values. `half` correctly targets the float rounding trap (6.25 → "6.3%"). |
| `pse.r01, r02, r05, r07, r08, r12, r22, r24` (`:333-357`) | Mix accepted inputs with exact integer results and an exact type check (`:366`). |
| `fmt.fn` (`:374-379`) | Hard-coded values. |
| `fmt.errors` (`:382-392`) | Separates ValueError from TypeError, so a stub that raises the same error for everything fails. |
| `calc.c01`–`c22` (`:412-463`) | Exact strings, including column numbers. A stub cannot match them. |
| `repo.selftests`, `repo.dupes`, `repo.island` (`:481-497`) | Run the repo's real checks and test the exit code. |

## Flagged checks

### 1. `pse.r03, r04, r06, r09, r10, r11, r13–r21, r23`: a stub passes them (`:335-356`)
Every case in these 16 rules expects `None`. So `def parse_span(text): return None` passes 16 of the 24 `pse.*` checks.
**Fix:** give each rule an accepted near-miss as a positive control, for example:
- r03 `("1h1m", 3660)`
- r04 `("1h30m", 5400)`
- r06 `("1h 30m", 5400)`
- r09 `("1.5h", 5400)`
- r11 `("5s", 5)`
- r13 `("1000s", 1000)`
- r14 `("12", 12)`
- r15 `("0.5h", 1800)`
- r16 `("1h", 3600)`
- r17 `("1h", 3600)`
- r18 `("1m", 60)`
- r19 `("1h 30m", 5400)`
- r20 `("1h30m", 5400)`
- r21 `(" 1h ", 3600)`
- r23 `("90", 90)`
- r10 `("0", 0)`

### 2. `fmt.roundtrip`: passes with `fmt_span = str` (`:395-399`)
`parse_span(str(s)) == s` holds for every `s ≤ 315360000`, because rule r01 accepts plain seconds (`:333`) and r22 accepts up to ten years (`:354`).
**Fix:** also check the output's form:
`out = usage.fmt_span(seconds)`
`assert re.fullmatch(r"(\d+w)?(\d+d)?(\d+h)?(\d+m)?(\d+s)?", out) and (seconds == 0 or not out.isdigit())`.

### 3. `fmt.once`: passes before any change, and is easy to get around (`:402-409`)
It only checks that literals are absent. A file with no `fmt_span` at all passes it, and so does a file that writes `7*24*60*60`.
**Fix:** first require the function to exist with `hard_function("fmt")`. Then also reject a repeated `24*60*60` or `7*24` (for example, look for `BinOp` nodes that multiply by 24 or 7). Note also that the docstring at `:404` names only 604800 and 86400, but `:409` limits 3600 too.

### 4. `where.cli` (`:159-166`), `programs.cli` (`:177-182`), `programs.one` (`:185-190`): expected value comes from the code under test
They compare CLI output to `preset.where(...)` (`:163`) or `ready.program_counts()` (`:180`, `:188`). If the function is wrong, the CLI prints the same wrong result and the check passes.
**Fix:** use the independent expected value instead:
- In `where.cli`, rebuild the list from the JSON files, as `where.fn` does at `:137-139`.
- In `programs.cli` and `programs.one`, use `{n: sum(n in p for p in ready.NEEDS.values()) for n in ready.PROGRAMS}`, as at `:172`.

### 5. `programs.fn`: repeats the likely implementation (`:169-174`)
The expected value is the obvious one-line implementation, built from the same module's `NEEDS` and `PROGRAMS`. If `NEEDS` is empty, every count is 0 on both sides. If its values are strings rather than lists, `in` matches substrings on both sides. (NOT CHECKED: the shape of `NEEDS`.)
**Fix:** add `assert any(want.values()) and len(set(want.values())) > 1`. Better, patch `ready.NEEDS` and `ready.PROGRAMS` with a small table whose counts are known in advance, then restore them.

### 6. `where.fn` and `where.plus` disagree on duplicates (`:139`, `:142` vs `:156`)
`where.fn` expects `sorted(names)` and keeps duplicates. `where.plus` expects `sorted(set(held))`. If one preset lists a piece twice, or two presets in different folders share a stem (`rglob`, `:137`), no implementation can pass both. NOT CHECKED: whether the repo has such duplicates.
**Fix:** use `sorted(set(names))` at `:142`.

### 7. `hooks.cli`, second call: checks nothing but the exit code (`:277-278`)
`--hooks <system temp dir>` only requires exit 0. Printing junk, or printing hooks from somewhere else, still passes.
**Fix:** call it on a fresh empty `TemporaryDirectory()` and assert `done.stdout == "" and not done.stderr.strip()`. If the spec says "nothing found exits 1", as `where.cli` and `stacks.cli` do, assert that instead.

### 8. `pct.neg` (`:321-329`) and `calc.raises` (`:470-478`): tests that only expect an error
`def pct(*a): raise ValueError` passes `pct.neg`. `def span_calc(x): raise TypeError` passes `calc.raises`. The sibling checks catch these stubs, but the error checks still earn their own credit.
**Fix:** add a positive control to each:
- `pct.neg`: `assert usage.pct(1, 2) == "50%"`
- `calc.raises`: `assert usage.span_calc("1h") == "1h"`

### 9. `repo.only_five`: passes when git fails (`:500-507`)
`git status` runs without a returncode check (`:503`). Outside a git repo, git exits 128 with empty stdout, so `touched` is empty and the check passes. Also, renames (`R old -> new`) are parsed as one odd path by `line[3:]` (`:504`).
**Fix:** add `assert done.returncode == 0, done.stderr`. For renames, use `--porcelain -z`, or split on `" -> "` and keep the new path.

### 10. `stacks.fn`: expected value partly repeats the code (`:199-209`)
The expected value comes from `apply.read_stack` and `stacks_here`, which `stacks_with` probably calls too (NOT CHECKED). The short-name assert at `:209` only checks that two calls give the same answer. This is low risk, because `stacks.included` reads the stack files independently.
**Optional fix:** at `:204`, add `assert singles` so the "no stack holds it → `[]`" case is always tested.
