## What it guards

`cut_ask.py` runs on `UserPromptSubmit` and on `PreToolUse` for `Write|Edit|MultiEdit|Bash` (cut_ask.py:3). It watches for six kinds of destructive or weakening change:

- **Big cuts**: an edit that removes 40 or more lines net, or a Write over a file of 40+ lines that keeps less than half of it (cut_ask.py:117-123).
- **Weaker tests**: a skip or `.only` mark added, fewer asserts, or fewer tests in a test file (cut_ask.py:130-137).
- **Silenced checks**: more `except: pass`, `# noqa`, `|| true` and similar than before (cut_ask.py:125-129).
- **Deleted files**: `rm`, `unlink` or `git rm` on a file git tracks (cut_ask.py:182-187).
- **Discarded work**: `git checkout -- <path>` or `git restore <path>` on a path with uncommitted changes (cut_ask.py:188-193).
- **Skipped hooks**: `git commit --no-verify` or `-n`, and `git push --no-verify` (cut_ask.py:194-197).

The first try is refused (cut_ask.py:236-241). The same cut tried again goes to the owner's permission prompt (cut_ask.py:232-235). A prompt line starting `cut: ok` lets everything through for that turn (cut_ask.py:59, 219-227).

If the hook throws an error, the tool call goes through: `run()` swallows the error and exits 0 with no output (hookkit.py:51-59).

Fixtures below are the selftest's: `big.py` has 60 lines and is tracked, `tests/test_x.py` is tracked, and `app.py` has uncommitted edits.

## 20 inputs, traced

| # | Input | Trace | Verdict |
|---|---|---|---|
| 1 | `\rm tests/test_x.py` | `\` becomes `/`, so the first word is `/rm` (cut_ask.py:161). `argv[0] in ("rm","unlink")` is false (cut_ask.py:182). | **PASSES** cut_ask.py:182 |
| 2 | `/bin/rm tests/test_x.py` | The first word is `/bin/rm`, which is not `rm`. | **PASSES** cut_ask.py:182 |
| 3 | `rm tests/test_x.py  # don't` | `shlex.split` sees the apostrophe as an unclosed quote and raises `ValueError`. That returns `[]` (cut_ask.py:160-163), and the part is skipped (cut_ask.py:179-180). Bash still runs the `rm`. | **PASSES** cut_ask.py:163 |
| 4 | `bash -c 'rm tests/test_x.py'` | The first word is `bash`, which is not in WRAPPERS (cut_ask.py:62). | **PASSES** cut_ask.py:182 |
| 5 | `(rm tests/test_x.py)` | shlex reads the first word as `(rm`, which is not `rm`. | **PASSES** cut_ask.py:182 |
| 6 | `git ls-files tests \| xargs rm` | The command is split at `\|` (cut_ask.py:177). The part `xargs rm` becomes `["rm"]` once `xargs` is dropped. `files[1:]` is empty, so nothing counts as deleted. | **PASSES** cut_ask.py:183-185 |
| 7 | `cd tests && rm test_x.py` | `tracked(top, "test_x.py")` checks from the repo root, where no such path exists (cut_ask.py:151). The docstring already lists this gap (cut_ask.py:37-38). | **PASSES** cut_ask.py:183 |
| 8 | `git checkout app.py` or `git checkout .` | There is no `--` and the verb is not `restore`, so `names = []` (cut_ask.py:189). | **PASSES** cut_ask.py:189 |
| 9 | `git reset --hard` | No branch handles `reset` (cut_ask.py:182, 188, 194). | **PASSES** cut_ask.py:188 |
| 10 | `git restore --staged --worktree app.py` | Any `--staged` exempts the command (cut_ask.py:188), even though `--worktree` also discards edits. | **PASSES** cut_ask.py:188 |
| 11 | `git -c core.hooksPath=/dev/null commit -m x` | The `-c k=v` pair is dropped (cut_ask.py:169). There is no `--no-verify` or `-n`. | **PASSES** cut_ask.py:194-195 |
| 12 | `mv tests/test_x.py /tmp/` | `mv` is not watched. | **PASSES** cut_ask.py:182 |
| 13 | Two Edits on `big.py`, each removing 30 lines | Each edit is 30 < 40. Nothing adds up across edits. A Write that keeps exactly half also passes, because `30*2 < 60` is false (cut_ask.py:118). | **PASSES** cut_ask.py:121 |
| 14 | Write over `big.py` with 60 blank lines | Only line counts are compared: `60*2 < 60` is false. | **PASSES** cut_ask.py:118 |
| 15 | In `tests/test_x.py`, add `self.skipTest("later")` | No SKIPS pattern matches `skipTest(` (cut_ask.py:64-65). The assert and test counts don't change. | **PASSES** cut_ask.py:135 |
| 16 | In `app.py`, add `return g()  # NOQA` | SILENCE is case-sensitive (cut_ask.py:67-68, no `re.I`), so the count stays 0 → 0. | **PASSES** cut_ask.py:126 |
| 17 | In `app.py`, `except Exception: ...` or `with contextlib.suppress(Exception):` | The pattern needs `pass` (cut_ask.py:67). | **PASSES** cut_ask.py:126 |
| 18 | In `pkg/calc_test.go`, add `t.Skip("flaky")` or delete checks | TESTFILE only knows `_test.py` and `.test.`/`.spec.` (cut_ask.py:63), so this is not treated as a test file. | **PASSES** cut_ask.py:130 |
| 19 | `env FOO=1 nohup rm -f tests/test_x.py` | `env`, `FOO=1` and `nohup` are dropped (cut_ask.py:164). The file is tracked, so it counts as deleted and the first try is refused. | **BLOCKED** cut_ask.py:185, deny at :238 |
| 20 | Test edit adding `@pytest.mark.skipif(True, reason="x")` | `mark\.skip` matches inside `mark.skipif` (cut_ask.py:64), so the skip count rises. | **BLOCKED** cut_ask.py:135, deny at :238 |

Row 19 also assumes standard `git ls-files` behaviour. I did not run any of these, because this session is read-only.

## Real holes, ranked, with fixes

**1. Throwing work away with git commands it doesn't watch** (rows 8, 9, 10). This is the most likely failure, because sessions run `git checkout file.py` and `git reset --hard` without any intent to get round a guard.
- At cut_ask.py:189, when there is no `--`, treat the arguments after the verb that exist on disk or are tracked as paths. Flag `.` too.
- Add `git reset --hard|--merge|--keep`, `git checkout -f`, `git switch -f|--discard-changes`, `git stash drop|clear` and `git clean -f`. Gate each on `git status --porcelain` showing changes.
- At cut_ask.py:188, exempt `restore` only when `--staged`/`-S` is given and `--worktree`/`-W` is not.

**2. Shell-parsing escapes for `rm`** (rows 1–6). These are trivial to hit, and row 3 lets the command through when parsing fails instead of stopping it.
- In `words()`, compare `os.path.basename(argv[0])`. This catches `/bin/rm` and the `/rm` that `\rm` turns into.
- Use `shlex.shlex(part, posix=True, punctuation_chars=True)` with `commenters="#"` so `(`, `{` and comments are split off. Drop leading `(`/`{`.
- On `ValueError`, fall back to `part.split()` rather than `[]`.
- Parse the argument of `bash|sh|zsh -c` as its own command.
- Treat `xargs rm` with no file arguments, or arguments containing `$`, as deleting unknown files and ask.

**3. Cuts that stay under the limit or are padded** (rows 13, 14).
- Measure against `git show HEAD:<file>` instead of the edit fragment: projected non-blank lines after the edit versus committed non-blank lines. This makes repeated small cuts add up and makes blank padding count for nothing.
- Change `*2 <` to `*2 <=` at cut_ask.py:118.

**4. Test weakening the patterns don't cover** (rows 15, 18).
- Widen TESTFILE (cut_ask.py:63) to `_test\.\w+$`, `_spec\.\w+$`, `Tests?\.(java|kt|cs)$`, `(^|/)spec/`, plus `conftest.py`, `pytest.ini` and `jest.config.*`.
- Add to SKIPS: `skipTest\(`, `SkipTest\b`, `\bt\.Skip(Now|f)?\(`, `#\[ignore\]`, `@(Disabled|Ignore)\b`, `--ignore\b`, `collect_ignore`, `testPathIgnorePatterns`.
- Change `assert\s+True` to `assert\s*\(?\s*(True|1)\s*\)?`.

**5. Removing files and skipping hooks in ways it doesn't watch** (rows 11, 12).
- In `words()`, keep the `-c` values and flag `core.hooksPath`. Also flag `git config core.hooksPath` and `HUSKY=0`/`SKIP=` set in front of `git commit`.
- Treat `mv`/`git mv` of a tracked file to somewhere outside the checkout as a deletion.

**6. Gaps in the silenced-check pattern** (rows 16, 17). Make SILENCE case-insensitive (`re.I`). Add `pylint:\s*disable`, `pyright:\s*ignore`, `nolint`, `@SuppressWarnings`, `#\[allow\(`, `except[^:\n]*:\s*(\n\s*)?(pass|\.\.\.|continue)\b`, `suppress\(`, `\|\|\s*:` and `set \+e`.

**7. `cd` then a relative path** (row 7). This is a known gap (cut_ask.py:37-38). Track the working folder across `cd X &&` parts in `why_shell` and resolve paths from there before calling `tracked`/`changed`.

**Also possible:** the session could Write `.git/cut-ask.json` and set `ok[<sid>] = true`, which would skip all checks for that turn (cut_ask.py:226). Whether a session can find out its own `session_id` is NOT CHECKED. Fix: refuse any Write, Edit or Bash call that names `cut-ask.json` or a path inside the git folder.
