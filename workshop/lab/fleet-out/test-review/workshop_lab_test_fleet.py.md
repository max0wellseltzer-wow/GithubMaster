# Review of workshop/lab/test_fleet.py

**Summary:** Most of these tests are real. None of them assert nothing or assert a mock. The fixture swaps in a real subprocess (`test_fleet.py:21-43`), and each test checks what that subprocess logged or what the run wrote to disk. No test is purely a copy of the code under test. I flagged four tests where a specific breakage would still pass: tests 2, 6, 7 and 9. Test 3 has one gap but is not flagged. I worked through each verdict by hand against `fleetGHM.py`; I did not run the tests.

| # | Test | Can it fail? | Flag |
|---|---|---|---|
| 1 | `test_no_key_starts_nothing` | Yes | — |
| 2 | `test_session_bills_the_console_key_only` | Partly | Passes if the `ANTHROPIC_*` filter breaks |
| 3 | `test_cap_is_never_passed_and_judges_keep_their_share` | Yes | Gap: the cap can be passed and this is not tested |
| 4 | `test_resume_skips_answers_on_disk_and_carries_the_spend` | Yes | — |
| 5 | `test_failed_session_writes_no_answer` | Yes | — |
| 6 | `test_failures_in_a_row_stop_the_run` | Partly | Passes if a success no longer resets the failure count |
| 7 | `test_report_names_answers_the_judges_split_on` | Partly | Doesn't test the "2 or lower" section; threshold only checked one way |
| 8 | `test_list_and_no_go_spend_nothing` | Yes | Minor |
| 9 | `test_real_jobs_find_items_and_fill_their_prompts` | Partly | The archived-folder check probably checks nothing |

## 1. test_no_key_starts_nothing — real
- If the key check at `fleetGHM.py:339-342` were removed, the fake would be called and `ledger.jsonl` would be created (`fleetGHM.py:343`, `:214`). Then `calls() == [] and not out.exists()` (`test_fleet.py:69`) fails.
- The message check (`test_fleet.py:70`) matches `fleetGHM.py:340`.

## 2. test_session_bills_the_console_key_only — passes when part of the behaviour breaks
- The key and base URL checks are real. The fixture sets `ANTHROPIC_BASE_URL=http://the-plan` (`test_fleet.py:47`), so if the override at `fleetGHM.py:189` were dropped, `call["base"]` would be wrong.
- **Gap:** the only parent `ANTHROPIC_*` variable the test sets is `ANTHROPIC_BASE_URL`, and `env.update` overwrites it anyway (`fleetGHM.py:189`). If `"ANTHROPIC_"` were removed from the filter at `fleetGHM.py:188`, the test would still pass, even though the file's docstring says the parent's `ANTHROPIC_*` variables do not reach the session (`test_fleet.py:3-4`).
- The fake only logs `CLAUDE_CODE_*` names as leaks (`test_fleet.py:28`). The `CLAUDECODE` prefix (`fleetGHM.py:188`) is never set or checked.
- **Fix:**
  - In the fixture, also `monkeypatch.setenv("ANTHROPIC_AUTH_TOKEN", "plan-token")` and `monkeypatch.setenv("CLAUDECODE", "1")`.
  - In `FAKE`, log `"leak": sorted(k for k in os.environ if k.startswith(("CLAUDE_CODE_", "CLAUDECODE")) or (k.startswith("ANTHROPIC_") and k not in ("ANTHROPIC_API_KEY", "ANTHROPIC_BASE_URL")))`.
  - Keep the assertion `call["leak"] == []`.

## 3. test_cap_is_never_passed_and_judges_keep_their_share — real, with one gap
- **Cap:** the job cap is 8 × 0.5 = 4 (`fleetGHM.py:345`). If the check at `fleetGHM.py:273` were removed, or changed to `>=`, the demo count would no longer be 4 (`test_fleet.py:85`).
- **Judge share:** if the share were ignored, all 6 items would run, so `== 4` fails.
- **Live sessions:** if running sessions weren't counted, a 5th job could start while one is still running, so the test should catch that too.
- **Report text:** `"cap: $4.00 spent of $4.00"` (`test_fleet.py:88`) matches `fleetGHM.py:288` for the jobs drain.
- **Gap:** the fake always costs exactly `--each` (`test_fleet.py:33`, `"total_cost_usd": 1.0`, with `--each 1` at `:53`). So "never passes it" (`test_fleet.py:5`) is only tested when no session overshoots. The code itself says the total *can* pass the cap by about one turn per running session (`fleetGHM.py:14-16`), which the test docstring contradicts.
- **Fix:**
  - Let the fake read its cost from the environment, e.g. `float(os.environ.get("FAKE_COST", "1.0"))`.
  - Add a test with `FAKE_COST=1.5` and `--each 1` that asserts no new session starts once `spent >= cap`, and that `spent(out) <= cap + workers * 0.5`.
  - Or reword the docstring to the bound the code actually promises.

## 4. test_resume_skips_answers_on_disk_and_carries_the_spend — real
- If the ledger weren't carried over (`fleetGHM.py:215-216`), the second run would see `spent = 3`, run 3 jobs, then judges with cap 6, giving more than 6 calls. `len(prompts) == 6` fails.
- If answers on disk weren't skipped (`fleetGHM.py:234`), prompts would repeat and `len(set(...)) == 6` fails.
- Minor: neither run's return code is checked. Adding `== 0` would help.

## 5. test_failed_session_writes_no_answer — real
- If a failed session wrote an answer (`fleetGHM.py:263`), `BOOM.py.md` would appear and the list equality fails (`test_fleet.py:105`).
- The `ok` and `error` checks (`:108`) and the report row `| demo | 1 | 1 |` (`:109`) match `fleetGHM.py:266-267` and `:298-299`.

## 6. test_failures_in_a_row_stop_the_run — passes when the reset breaks
- If the stop rule were removed (`fleetGHM.py:283-284`), all 6 items would run and `len(calls()) == 2` fails. The message check (`:117`) matches `:284`.
- **Gap:** every session fails (`FAKE_FAIL`, `test_fleet.py:114`). So the "in a row" part, where a success resets the count (`fleetGHM.py:282`, `0 if done.result()`), is never tested. If that line were changed to `fails += not done.result()`, the test would still pass.
- **Fix:**
  - Add a test whose items alternate between success and failure, e.g. `["BOOM1.py", "ok1.py", "BOOM2.py", "ok2.py", "BOOM3.py"]`, with `--stop-after 2 --workers 1`.
  - Assert that all 5 were called and that `"failed in a row"` is not in `REPORT.md`.

## 7. test_report_names_answers_the_judges_split_on — partly real
- The split detection can fail: marks of [5, 1, 1] must produce `## Judges disagreed (1)` (`fleetGHM.py:305`, `:307`).
- **Gaps:**
  - It depends on the word "true" appearing only in the `correct` lens text (`fleetGHM.py:167`) and not in the tmp path. If the lens text is reworded, the test breaks for reasons that have nothing to do with the report.
  - The "Every judge marked 2 or lower" section (`fleetGHM.py:306`, `:308`) is never checked. If `low` were broken, the test would still pass.
  - It only checks that `- demo/a.py: ` appears, not the marks. And with a gap of 4 between marks, loosening the threshold to `>= 1` would still pass.
- **Fix:**
  - Have the fake choose its mark from a marker you control, e.g. `"5" if "Is every claim" in prompt and "a.py" in prompt else "1"`.
  - Use two items, `a.py` and `b.py`.
  - Assert `"## Judges disagreed (1)"`, `"- demo/a.py: "` with sorted marks `[1, 1, 5]`, `"## Every judge marked 2 or lower (1)"` and `"- demo/b.py"`.
  - Add one case where the marks differ by exactly 1 and assert it is *not* listed as a split.

## 8. test_list_and_no_go_spend_nothing — real, minor
- If `or not a.go` were removed (`fleetGHM.py:334`), the key is set, so `run()` would spend and `calls() == []` fails.
- The `"    6  demo"` format check matches `fleetGHM.py:336`.
- The unknown job returns 2 (`fleetGHM.py:331-333`); without that check it would raise `KeyError` instead.
- Minor: add `assert calls() == [] and not out.exists()` *after* the `nope` run (`test_fleet.py:133`) so that run is also shown to spend nothing.

## 9. test_real_jobs_find_items_and_fill_their_prompts — the archived check probably checks nothing
- The interleave order (`:138`) and the commit prompt (`:140`) can fail. If `show()` returned nothing, `"diff"` would be missing. `{item}` being filled in (`:141`) can also fail.
- **Weak assertion:** with `limit=2` (`test_fleet.py:137`), only the first two sorted `git ls-files` hits per job are looked at. Paths under `workshop/` sort late, so archived files would probably never be among them even with the `SKIP` / `"/archived/"` filter at `fleetGHM.py:51` removed. `test_fleet.py:142` then holds either way.
  - NOT CHECKED: whether the repo has tracked files under `workshop/archived/`.
- **Fix:** test the filter directly, with a precondition so it can fail:
  ```python
  raw = subprocess.run(["git", "ls-files", "--", "*.py", "*SKILL.md"], cwd=fleetGHM.ROOT,
                       capture_output=True, text=True).stdout.splitlines()
  assert any("/archived/" in p for p in raw)          # otherwise the check below proves nothing
  assert not any("/archived/" in p or p.startswith(fleetGHM.SKIP) for p in fleetGHM.code() + fleetGHM.skills())
  ```
- This test also depends on the repo's contents: each of the three jobs needs at least 2 items. That is fragile, but it would fail loudly rather than pass wrongly.
