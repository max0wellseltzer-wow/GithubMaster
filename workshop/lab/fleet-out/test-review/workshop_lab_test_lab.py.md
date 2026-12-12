# Review of workshop/lab/test_lab.py

Every test can fail on at least one thing it claims to check. None asserts nothing, and none asserts a mock. The two stand-in benches (lines 202 and 336) are not mocks being asserted: the probe really loads `BENCH` on every call (probes/claude.py:14, 18-20), and the results come back through the real `trial()`. But eight tests have at least one claim that still passes when that behaviour breaks.

## Tests that hold up

| Test | Why it can fail |
|---|---|
| `test_main_exit_codes_print_list_and_missing_file` (89) | Exit codes 0, 1 and 2, whether the report file is written, `--print`: each one maps to a branch in labGHM.py:210-230. |
| `test_repo_copy_shared_by_lines_never_the_original` (139) | Line 2 needs line 1's file in the shared copy, and line 3 needs a separate copy (labGHM.py:138). It also checks the original is untouched. |
| `test_unknown_and_escaping_plugin_names` (167) | Hits the name regex and the missing-file check in labGHM.py:48-50, and checks the exact error text. |
| `test_claude_probe_goes_through_bench_replay` (201) | If the probe didn't split `tool` from `typed` (probes/claude.py:21), line 211 would get "allowed". Line 213 is a real "open" case and its value is checked. |
| `test_times_finds_a_flaky_line` (248) | Checks "held 4 of 6", and that the result shown is the failing run (labGHM.py:153-154). |
| `test_report_cells_and_counts` (269) | An unescaped `|` in the note would add a column, so the `count(" | ") == 5` check would fail. `cell` is also checked directly. |
| `test_incidents_report_never_collides_with_INCIDENTS_md` (307) | Covers both branches of `report_path` (labGHM.py:189-191). |
| `test_bench_subject_names_its_stacks` (315) | Checks the error message with a regex. |
| `test_docs_probe_checks_every_committed_md` (320) | Checks both directions: the committed broken link is found, the uncommitted one is ignored, and an empty glob gives 0. |

## Flagged tests

### 1. `test_file_shapes` (70): the `\|` case would pass with broken escaping
- **Problem:** Row 3 checks only `ok` and `note == ""` (line 84). `fields()` turns the want into `has a|b` (labGHM.py:60). The `has` judge treats that as a regex (judges/has.py:6), so it means "a or b", and any output containing `a` passes.
- **Fix:** Check the parsed fields directly, the way line 85 does for `\;`:
  ```python
  assert rows[3]["wants"] == ["has a|b"] and "'a|b'" in rows[3]["probe"]
  ```
  To check the output too, use a want that only matches the literal bar, e.g. `has a[|]b`.

### 2. `test_listing_names_every_plugin` (107): passes with plug-ins missing
- **Problem:** It checks that `f" {name} "` appears anywhere in the text. The listing includes each plug-in's first doc line (labGHM.py:200), and judges/exit.py:1 says "The exit code **is** this number". So `" is "` is found even if judges/is.py is gone. Common words like `run`, `has` and `exit` could be masked the same way.
- **Fix:** Check the name column, not the whole text:
  ```python
  names = {line.split()[1] for line in text.splitlines()}
  assert {"repo", ..., "is"} <= names
  ```

### 3. `test_repo_subject_every_source_and_rev` (116): "made once" is not tested
- **Problem:** Line 136 checks that rows 7 and 8 have the same error. Calling `make` twice would give that same error too, so the caching at labGHM.py:141-145 is not tested.
- **Fix:** Wrap `labGHM.plugin("subjects", "repo").make` with a call counter using `monkeypatch.setattr`. This works because plug-ins are cached in `LOADED` (labGHM.py:45-46). Then assert it ran once for the `gone` subject.
- **Minor:** Row 6 (`@nosuchrev`) has no error check. Add `"subject not made" in rows[6]["error"]`.

### 4. `test_run_probe_sees_everything` (183): `bytes` is only checked one way
- **Problem:** `under bytes 100` (line 190) also passes if `bytes` is wrong but small, e.g. always 0. `under` only compares `value < limit` (judges/under.py:9).
- **Fix:** Add an open line, `... | under bytes 50 | open`, which needs at least 51 bytes to be counted. Or assert `rows[0]["results"][0][2] == "bytes 51"`. On Windows the output ends in `\r\n`, so allow 52 there.
- **Gap:** The docstring promises `changed` covers a **made** file (line 11). No test shows a new file being detected; see #5.

### 5. `test_judges_both_ways` (223): three cases pass when the behaviour breaks
- **Line 241** (`n.log` made, `changed *.txt` must be open): this stays open even if new files are never detected. In that case `files` is empty and `bool(files)` returns False (judges/changed.py:10), so the line is open either way. Line 240 already covers "nothing changed".
  - **Fix:** Add a line that must hold:
    ```
    {py("open('n.log','w')")} | changed n.log | holds
    ```
    Untracked files are listed by `--untracked-files=all` (probes/run.py:19), so this tests that path.
- **Line 229** (bare `exit` means 0): it holds on exit 0. It would also hold if a bare `exit` accepted any code.
  - **Fix:** Add `{py('raise SystemExit(1)')} | exit | open`.
- **Lines 230-234 and 242** expect "open", but nothing checks why. A judge that throws also gives `ok=False` (labGHM.py:158-160).
  - **Fix:** `assert all(not rows[i]["error"] for i in range(2, 7))`.
- **Line 245** only checks that some error exists. Better to match the message, e.g. `"ValueError" in rows[10]["error"]` for `exit abc`.

### 6. `test_shipped_trial_files_parse` (281): passes if there are no trial files
- **Problem:** If `trials/*.txt` matches nothing, the loop never runs and the test passes.
- **Fix:** `paths = list(...glob("*.txt")); assert paths`.
- The Windows skip (line 280) is questionable, since `parse` never runs a shell. NOT CHECKED whether any trial file breaks on Windows.

### 7. `test_incidents_file_read_as_trials` (290): line 304 can hardly fail
- **Problem:** `from_incidents` always joins four fields (labGHM.py:78-79). `parse` only sets `error` when there are fewer than three fields (labGHM.py:92-95). So `all(not r.get("error") ...)` can only fail by crashing, and it passes on an empty list.
- **Fix:** Check that the count matches and that every plug-in name exists:
  ```python
  rows = labGHM.parse(labGHM.from_incidents(shipped))
  assert len(rows) == sum(1 for l in shipped.splitlines() if l.strip() and not l.lstrip().startswith("#"))
  for r in rows:
      labGHM.plugin("subjects", r["skind"])
      labGHM.plugin("probes", r["pkind"])
  ```
- Lines 296-302 are real.

### 8. `test_task_probe_is_a_contest_with_a_hidden_test` (334): row 4 may be open for the wrong reason
- **Problem:** Lines 351 and 353 use bare `python` and an unquoted `{hidden}` path. The file's docstring says every probe runs Python itself (line 2). If `python` is not on PATH, or the temp path has spaces, row 4 is still "open", just for the wrong reason. Row 2 would then fail, so the test fails rather than passing falsely, but it's still fragile.
- **Fix:** Use `{PY} "{hidden}"`, and assert `rows[3]["results"][0][2] == "exit 1"`.

## Minor

- `test_stack_and_claude_subjects` (152), line 162: `has .git` is a regex where `.` matches any character, and nothing checks that the project is "bare". Use `has '\.git'`. NOT CHECKED: subjects/stack.py and subjects/claude.py, so I can't confirm what "bare" should mean.
- **changed only sees new status lines** (probes/run.py:37 diffs `git status` before and after). A second edit to a file that is already modified shows as "changed none". No test covers this, but it's a gap in the code, not in a test.

NOT CHECKED: probes/task.py, probes/docs.py, judges/is.py, judges/lacks.py, and the subjects/ plug-ins.
