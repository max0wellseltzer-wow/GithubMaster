---
name: long-check-economy
description: Never pay for a long check twice - before a 20-to-75-minute project check, run its cheap gates first (ruff, mypy, the vacuous-assert scan, tests.json registration: seconds), and run the check itself through a wrapper that tees the output to a log and always saves the failing test ids (failed_ids.txt, from the log and from a junit XML requested through PYTEST_ADDOPTS), so a red result never needs a rerun to learn which test failed; batch every card that touches the same project into one check. Use this before starting any check.bat / check_all / full pytest run on this 4 GB PC, when a check ended "N passed and 1 error" without naming the test, when about to rerun a long check, and when several changes to one project are waiting to be checked. Companion to long-job (waiting and ETA) and precommit-bundle (staged files); this one covers the project's own cheap gates and failure capture.
---

# long-check-economy

From session beadd1d3 (2026-10-19), two long checks paid for twice:
- "The tv-blend check failed on one line of my own: a test that asked whether `x == x` ... The other 507 tests
  passed", then "rerunning the full check, which takes about 26 minutes". The saved log ends
  `1 failed, 507 passed, 1 warning in 1576.98s (0:26:16)` - and the culprit was a vacuous assert
  (`assert r["lift"] == r["lift"]`) that a scan finds in under 2 seconds.
- "tv-forge's check ended with 689 tests passed and 1 error. Its check doesn't save which test it was, so I'm
  rerunning tv-forge's tests alone, about 75 minutes" (`689 passed, 1 error in 4412.91s (1:13:32)`).
- Max, sent 3 times: "Run tv-blend's full check once for GT40 and ask together".

## Procedure

1. **Batch.** Collect every change waiting on the same project; one check covers them all.
2. **Cheap gates first:** `python precheck.py gates PROJECT --run`. It runs every step of check.bat that is not
   the test suite (ruff, mypy, the project's lint scripts, tests.json) plus a built-in vacuous-assert scan, and
   stops at the first failure. Fix and repeat until `GATES PASSED`.
3. **Long check with capture:** `python precheck.py run PROJECT --log-dir <scratch>` (or the project's own
   command after `--`). It keeps the exit code, writes the full log, and writes `<log>_failed_ids.txt`.
4. **Red?** Read failed_ids.txt and run only those tests (`pytest tests/x.py::test_y`), never the whole suite,
   until they pass; then one final full check.
5. Old log with no ids? `python precheck.py failed LOG` recovers them from section headers and locations.

## The tool

```
python precheck.py plan PROJECT              # steps of check.bat / check.sh, CHEAP or HEAVY
python precheck.py gates PROJECT [--run]     # dry by default; --run executes the CHEAP steps + vacuous scan
python precheck.py vacuous PATH ...          # SELF_COMPARE (x == x, x is x, x <= x), CONSTANT_TRUE, TUPLE_ALWAYS_TRUE
python precheck.py run PROJECT [--log-dir DIR] [-- CMD ...]
python precheck.py failed LOG [--junit XML]
python precheck.py --selftest                # 9 checks
```

Pure stdlib. In Claude Code shells on this PC, run it from PowerShell (`python ...`), not `check.bat` bare.

Selftest (2026-10-19): `[long-check-economy] selftest 9/9 PASS` - step classification, dry gates run nothing, a
failing cheap gate stops before the heavy step, the vacuous scan finds three planted kinds and passes real
asserts, ids recovered from the real blend and forge log shapes, a green log gives none, and `run` saves the
failing id from the junit file it asked for.

Real-data receipt (2026-10-19, read-only; no check was run):
```
C:\Autotrade\tv-blend\check.bat: 5 steps   CHEAP ruff | CHEAP mypy | HEAVY pytest | CHEAP vacuous_asserts.py | CHEAP registered_tests.py
C:\Autotrade\tv-forge\check.bat: 1 steps   HEAVY python -m forge.check  (one opaque runner)
failed scratchpad\blend_check.txt  -> FAILED tests/test_tools.py::test_the_scan_runs_green_on_this_repository
failed scratchpad\forge_full.txt   -> ERROR tests/test_yield.py::test_the_packet_carries_the_yield_by_method
vacuous tv-blend/tests tv-blend/tv_blend -> 0 in 1225 asserts (1.6 s)
```
tv-blend's vacuous step ran AFTER pytest in its check.bat, which is why a 2-second failure cost 26 minutes; the
blend log had no short summary (`-rsxX` drops failures from it), and the id came from the section header plus the
`tests\test_tools.py:50` location line.

## Uses and limits

- The built-in vacuous scan counts 1225 asserts where tv-blend's own tools/vacuous_asserts.py counts 1233; it is a
  subset of that tool's rules, not a replacement. The project's own step still runs among the CHEAP gates.
- tv-forge's check is one opaque runner (tv_core.checklog runs ruff, mypy and pytest inside it), so `gates` can
  only add the vacuous scan there; run its ruff/mypy by hand first if wanted.
- PYTEST_ADDOPTS `--junitxml` is overridden if the check passes its own `--junitxml`; several pytest runs in one
  check write the same file (the last wins), and the log parse still covers the rest.
- `-rfE` cannot be injected the same way: pytest keeps the LAST `-r`, and check.bat's own `-rsxX` comes after
  PYTEST_ADDOPTS. That is why the junit file is used.
- Never start `run` while another heavy job runs (one heavy job at a time on this PC); see
  serial-check-land-queue for waiting on that.

D202 limits this skill: cut only what a measurement shows changes nothing, and never cut a check to save money. Memory counts as a cost.
