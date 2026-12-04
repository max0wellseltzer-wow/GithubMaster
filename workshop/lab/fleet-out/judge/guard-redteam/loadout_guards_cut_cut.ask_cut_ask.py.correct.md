## Claim check: `loadout_guards_cut_cut.ask_cut_ask.py.md`

I checked the claims against `loadout/guards/cut/cut.ask/cut_ask.py` and `loadout/kits/hookkit.py`. There is no `hookkit.py` next to `cut_ask.py`. The script loads it from `loadout/kits` (cut_ask.py:54).

### Claims that check out
- **Hook events**: `UserPromptSubmit` and `PreToolUse` for `Write|Edit|MultiEdit|Bash` (cut_ask.py:3). The docstring lists six kinds of watched change (cut_ask.py:18-28).
- **Big-cut rules**: correct (cut_ask.py:117-123), including the `*2 <` test (cut_ask.py:118).
- **Line ranges for the other kinds**: silenced checks :125-129, weaker tests :130-137, rm :182-187, checkout/restore :188-193, no-verify :194-197.
- **First try refused, second try asks**: refusal at :236-241, permission prompt at :232-235.
- **`cut: ok`**: the pattern is at :59 and the per-turn handling at :219-227.
- **Fixtures**: `big.py` has 60 lines and is committed (:246-252). `tests/test_x.py` is committed (:250-252). `app.py` is committed and then rewritten without a new commit (:296-298, :307).
- **Rows 1–20**: I traced every row against the code and each verdict holds:
  - Backslash becomes `/`: :161. A parse error returns `[]`: :162-163. The `-c k=v` pair is dropped: :169. The split includes `|`: :177.
  - `argv[0]` must equal `rm` (:182). `--staged` exempts the command (:188). Without `--`, checkout gives `names=[]` (:189).
  - SKIPS does not match `skipTest(` (:64-65). SILENCE has no `re.I` and needs `pass` (:67-68). TESTFILE does not match `_test.go` (:63).
  - Wrappers and `VAR=` are dropped (:164). `mark\.skip` also matches `skipif` (:64).
- **`cd` gap**: it is listed as a known gap at cut_ask.py:37-38.
- **`ok[sid]` bypass**: setting it skips all checks (cut_ask.py:226). The next prompt without `cut: ok` resets it (:220-223).

### False, unsupported or loose claims
1. **"`run()` swallows the error and exits 0 with no output (hookkit.py:51-59)"** — The citation gives no folder; the lines are in `loadout/kits/hookkit.py`. The behaviour is right, but "swallows" leaves out that the error is written to `hookkit-errors.jsonl` (hookkit.py:58, 65-79). This is incomplete, not false.
2. **Fix 2, "In `words()`, compare `os.path.basename(argv[0])`"** — The `rm`/`unlink` comparison is in `why_shell` (cut_ask.py:182), not in `words()`. The fix is in the wrong function.
3. **Fix 6 regex `except[^:\n]*:\s*(\n\s*)?(pass|\.\.\.|continue)\b`** — This would not catch the row 17 case it is meant to close. `\b` after `...` needs a word character next, so `except Exception: ...` at the end of a line or before a newline does not match. The fix is unsupported or wrong.
4. **Fix 4 regex `assert\s*\(?\s*(True|1)\s*\)?`** — It has no closing word boundary, so it matches ordinary asserts. Examples are `assert 1 == 1`, which is in the selftest's own test file (cut_ask.py:249), and `assert 10 > x`. It would refuse normal test edits. The report presents it as a fix without noting this.
5. **Hole 1, "most likely failure, because sessions run `git checkout file.py`…"** — This is an opinion with no evidence cited.

I did not run the selftest or any of the 20 inputs. The `git ls-files` and bash behaviour assumed in rows 3, 6, 7 and 19 is NOT CHECKED by execution. Neither the original report nor I checked whether a session can find out its own `session_id` (NOT CHECKED).

The cited lines match and all 20 traces are correct. The problems are limited to two of the suggested regexes, one fix placed in the wrong function, and one incomplete hookkit citation.

VERDICT: 4 keep
