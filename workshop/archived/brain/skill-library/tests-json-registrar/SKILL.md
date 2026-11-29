---
name: tests-json-registrar
description: Add, rename, retire or list stale test ids in a project's tests.json without writing a script - FIRST tv_core.testreg (python -m tv_core.testreg FILE; testreg retire ID --reason), then tests_json_add.py for the rest - add with a byte-exact round-trip check (indent, CRLF, doubled backslashes), parametrized ids via pytest --collect-only, rename with a renamed_from record, stale entries, and retire-file that moves a whole test file to tests/retired_<D>/*.py.txt and marks every entry not_applicable while keeping indent and line endings. Use this whenever you are about to write a reg_*.py, register*.py, add_tests or d1NN script that adds ids to tests.json, whenever check.sh or check_all says registered vs present or a collected test is missing, when test_tests_json failed, when a test is added, renamed or removed, or when Max lifts a ban and its ban-test file must be retired. Pairs with land-a-change, precommit-bundle, retire-a-rule and safe-bulk-edit.
---
# tests-json-registrar

## Lead with testreg
Inside an Autotrade project the registrar already exists (tv-core, since 2026-10-10):
```
python -m tv_core.testreg tests/test_x.py ["progress line"]            # cwd = the project folder
python -m tv_core.testreg retire tests/test_x.py::test_old --reason "why it no longer applies"
```
It collects with pytest (one id per parametrized case), uses id = the test's name, refuses a name registered for
another file, never removes entries, and retires with a reason. Use it.

## The problem (2026-10-12 to 10-16)
testreg was called 11 times in all transcripts while 8 hand registrars were written after it (d7d9593f: addjson.py,
styleC/add_tests_json.py, styleP_add_tests.py; e4e41a0f: e6tools/register.py, fix1_register.py, fix6_register.py,
tools/addtests2.py, d67_register.py), about 156 inline tests.json snippets appear in 5 sessions, ids were renamed by
three repoint_guard_tests*.py scripts, and on 4443f5bc L2454 a session had to set PYTHONPATH by hand to reach
testreg from another project (UNNAMED_FOUND item 1). The gaps were discoverability plus edge cases.

## Procedure
1. In a tv-* project: run testreg (above). From anywhere else: `tests_json_add.py via-testreg --tv-core DIR
   --project DIR -- tests/test_x.py`.
2. For a tests.json testreg cannot take safely (another repo, CRLF, hand edits) use `add`: it detects the file's
   exact format first and refuses anything that would not round-trip; `--dry-run` shows the additions.
3. A renamed test: `rename tests.json OLD_NODEID NEW_NODEID` repoints the one entry (status and history kept,
   renamed_from recorded) - never delete-and-re-add.
4. A removed test: `stale` lists entries whose test is gone; retire each with testreg's `retire ... --reason`.
5. A whole test file that no longer applies (a ban test after Max lifts the ban): `retire-file` - dry run first,
   then `--apply`. It moves the file to `tests/retired_<d>/<name>.py.txt` byte for byte (pytest stops collecting
   it, the text stays on file), marks every entry of the file not_applicable with reason, retired_utc and moved_to
   (testreg's fields), and rewrites tests.json in its own indent and line endings. testreg alone cannot do this:
   it refuses to retire a test pytest still collects.
6. Parametrized tests: AST collection now refuses them; pass `--pytest` so each case gets its own id.

## Usage
```
python tests_json_add.py via-testreg --tv-core C:\Autotrade\tv-core --project C:\Autotrade\tv-lens -- tests/test_x.py
python tests_json_add.py add REPO\tests.json --file tests/test_x.py [--prefix x_] [--pytest] [--dry-run] [--fix-crlf]
3 collected, 0 new, 1507 already in the file
python tests_json_add.py rename REPO\tests.json tests/test_x.py::test_a tests/test_x.py::test_a2
python tests_json_add.py stale REPO\tests.json --file tests/test_x.py
python tests_json_add.py retire-file REPO\tests.json --file tests/test_x.py --decision D183 --reason "why" [--pytest] [--apply]
13 to retire, 3 already retired, 8 collected; file -> tests/retired_d183/test_anti.py.txt
python tests_json_add.py --selftest          # 27 PASS lines
```
Exit: 0 ok, 1 stale entries found, 2 refused or bad input.

## Evidence
Real runs 2026-10-16 (read-only): the round-trip detector reproduces tv-screener, tv-core and tv-forge tests.json
byte for byte as (indent 2, ensure_ascii False, trailing newline) and tv-guard as indent 1; `add --dry-run` on
tv-screener (1507 entries) found test_contracts.py fully registered; `via-testreg` from the newskills folder reached
testreg's usage text in tv-lens. Selftest: planted 3, caught 2 on the first round (rename accepting a duplicated
entry survived); a duplicate-refusal check was added, rerun caught 3 of 3.

## Scars
- 2026-10-21 (max-24, L4559): AST-style registration of a parametrized test - tv-core check.bat went red on
  test_tests_json after 6 min 38 s. AST `add` now refuses parametrized tests; use `--pytest`.
- 2026-10-20..24 (max-24): the skill was never used; reg_*.py / d1NN register scripts were written by hand 8+ times.
  The description now names that moment ("about to write a reg_*.py").
- 2026-10-22 (max-24, L10332-10386): D183 retired tv-screener's ban-test file by a hand script (k_screener.py), and
  a by-hand json.dump reflowed tv-guard's indent-1 tests.json to indent 2 (whole-file diff, L10380). `retire-file`
  does both jobs and keeps the format. Real dry run 2026-10-24 on the guard_k clone: the line under Usage.

## Provenance
skill-foundry dry run 2026-10-16: "tests-json-registrar: PASSES ALL GATES" (finder top hit toctou-append-audit norm 0.23).
Source: deepmine C 1.2 (rescued d7d9593f/styleP_add_tests.py), unbuilt/UNNAMED_FOUND.md item 1, tv-core/tv_core/testreg.py.

Pairs with land-a-change (step 3 registers tests - name testreg there), precommit-bundle (detects missing entries),
precommit-bundle (merging conflicting tests.json), safe-bulk-edit.
