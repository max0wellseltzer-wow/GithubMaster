The grader is a script with six parts, not separate test functions. Each part is a long chain of asserts. Every part can fail, and none of them only asserts a mock. Most asserts compare against fixed literal values. I found four weak spots: two asserts take their expected value from the code under test, one part trusts the tool's own selftest, and one call-counting check has a gap.

`loadout/usageGHM.py` is not in the folder (Read on `headroom-task/loadout/usageGHM.py` returned "File does not exist"). So I could not check any claim about how the tool behaves, or that these tests pass against a correct version: **NOT CHECKED**.

## Part by part

| Part | Can fail? | Verdict |
|---|---|---|
| 1 `part_cold` | Yes | Mostly real. Fixed tuples (hidden_test_headroom.py:113), exact text output (:119-127), the helper excluded from the session table (:129), and bad usage values (:130-141). **Flag: line 114.** |
| 2 `part_dates` | Yes | Real. Dates with time-zone offsets (D at :39, F at :41) only land in the expected sets if they are converted to UTC (:147-155). Refusals check exit code 2, empty stdout and that the bad value appears in stderr (:104-107, :163-167). `between` is checked against literal sets (:170-173). |
| 3 `part_spans` | Yes | Real for the week and day tables (:180-195). **Flag: line 196.** |
| 4 `part_cost` | Yes | Real. Literal dollar amounts (:202-205). A rounding trap where the float sum comes out at 0.12499999999999999 (:215-216, :221-222). Exact footer lines (:224-225). One soft spot: `and usage.PRICES` (:206) only checks that the price table is not empty. |
| 5 `part_json` | Yes | Mostly real (:244-249, :255-265). **Flag: lines 250-253.** Lines 240-241 and 257 compare the JSON with the tool's own table rather than with literals, but line 248 and the fixed key lists in 244/290 pin enough of it. |
| 6 `part_models` | Yes | Real for the tables (:279-297). **Flag: lines 298-308.** |

## Flagged

### 1. hidden_test_headroom.py:114 — expected value comes from the code under test
```python
found[1]["at"] == usage.when({"timestamp": "2026-11-20T09:36:01Z"})
```
The expected `at` comes from `usage.when`, which is part of the tool. If `when` breaks (wrong time zone, seconds dropped, returns `None`), `cold_calls` returns the same wrong value and the assert still passes. Part 5 pins `at` as a string (:261), but each part is graded on its own (:1-4).

**Fix:** compare to a fixed value. If `at` is an aware datetime: `found[1]["at"] == datetime(2026, 11, 20, 9, 36, 1, tzinfo=timezone.utc)`. Otherwise compare its ISO form to `"2026-11-20T09:36:01Z"`, as :261 does. I could not see which type `at` is: NOT CHECKED.

### 2. hidden_test_headroom.py:196 — relies on the tool's own selftest
```python
done = subprocess.run([sys.executable, "-B", TOOL, "--selftest"], ...)
assert done.returncode == 0
```
This only checks that whatever `--selftest` contains still exits 0. If a session weakens or empties the selftest, the assert still passes. It fails only if `--selftest` is removed or crashes.

**Fix:** also check what the selftest does. Either check its output for named checks (`assert "<name of check>" in done.stdout`), or hash the selftest function's source before the session and compare after. Better still, move the checks the grader cares about into this part as direct calls (`by_span` and `by_week` are already tested at :192-195).

### 3. hidden_test_headroom.py:250-253 — expected cost comes from `usage.cost_of`
```python
assert a["cost"] == round(usage.cost_of({...}, OPUS) + usage.cost_of({...}, OPUS), 4)
```
The expected value is built from the code under test. If Opus prices or 1-hour cache-write pricing is wrong, `a["cost"]` is wrong by the same amount and the assert passes. Only the summing and the rounding to 4 places are really tested, and part 4 is graded separately.

**Fix:** use a literal number. Part 4's literals imply Opus prices per million tokens of $5 input (:202), $25 output (:214), with cache prices at 1.25× / 2× / 0.1× of input, as the Sonnet line :204-205 shows. With those prices:
- Session A: 18 input + 25,000 5-minute writes + 134,998 1-hour writes + 60 output = 1.50782
- Helper: 6 input + 100 5-minute writes + 50,000 1-hour writes + 20 output = 0.501155
- Total 2.008975, which rounds to 2.009.

So use `assert abs(a["cost"] - 2.009) < 1e-9, a["cost"]`. I worked this out by hand; it is not checked against the tool.

### 4. hidden_test_headroom.py:298-308 — read-once check counts only `read_jsonl`, and ignores the exit code
- It only counts calls through `u.read_jsonl` (:299-301). A version that calls `read_jsonl` once per file but also reads the same files a second time another way (`open`, `Path.read_text`, a second helper) passes, even though "each transcript read once" is broken.
- `done.returncode` is never checked. `main()` ends in `finally: print(json.dumps(seen))` (:302). So a run that reads every file and then quits with `sys.exit(2)` still prints a valid `seen` and passes the loop. (A crash with a traceback would put the traceback last on stderr, so the `json.loads` at :306 would fail. That case is caught.)

**Fix:** add `assert done.returncode == 0, (flags, done.stderr[-300:])` before :306. To catch other ways of reading, also wrap `builtins.open` and `pathlib.Path.open`/`read_text` in the `counter` script, count by file name the same way, and assert each `.jsonl` was opened exactly once.

## Not flagged, but relative checks
These compare the tool with itself, so a consistent error on both sides would pass: :240 (JSON order equals table order), :241/:257/:289 (JSON keys equal the table headers), :227 (day headers equal session headers), :285 (`--last` has no effect with `--by-model`). Each is backed up by literal checks elsewhere in the same part (:248, :244, :255-256, :290-291), so I left them as they are.
