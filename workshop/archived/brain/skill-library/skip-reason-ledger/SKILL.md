---
name: skip-reason-ledger
description: Parse pytest -rs output text or JUnit XML across many runs, count the skip reasons and flag the tests that were skipped in every recorded run and never passed anywhere. Use this whenever Max asks why tests are skipped, which skips are permanent, or whether a skip marker is hiding a test that never runs. Pairs with vacuous-success-audit, brittle-test-audit and weak-assert-scan.
---

# skip-reason-ledger

Mined evidence: tacit-knowledge found "skip network" 8 times and "skip test" 6 times in the transcripts, and no rule names either one. A skip that happens in every run is a test that has never run. Each run's summary line ("228 passed, 6 skipped") hides that. This tool reads all the recorded runs together.

## The tool (ships with this skill)

`skip_ledger.py` is pure stdlib. Selftest has 9 checks, including a planted 5-run network skip and a planted malformed JUnit file that is refused.

```
python skip_ledger.py RECEIPTS_DIR [MORE_DIRS_OR_GLOBS...]      # *.txt *.log *.out *.xml that look like pytest
python skip_ledger.py "ci/**/junit*.xml" --min-runs 3 --json
python skip_ledger.py --selftest
```

- A text file is split into runs at each pytest result line. Each JUnit `<testsuite>` is one run.
- Records it reads:
  - `SKIPPED [N] path:line: reason`, weighted N;
  - `-v` lines such as `path::test SKIPPED (reason)` and `PASSED`;
  - `-rA` lines such as `PASSED path::test`;
  - JUnit `<skipped>`, `<failure>` and `<error>`.
- Reasons are grouped after lower-casing, with digits normalised to N.
- **ALWAYS-SKIPPED**: skipped in every run the test appeared in, in at least `--min-runs` runs (default 2), and never passed.
  - `-rs` summaries never list passes. When that is the only evidence, the row says `no-pass-evidence` instead of claiming the test never passed.

Real run, 2026-10-16, read-only on C:\Autotrade\receipts and C:\Autotrade\reports: 8 pytest runs across 8 files, all of them tv-screener check receipts. There is exactly one skip reason, "network test; run with -m network", weighted 42 across 7 runs. All 6 skip locations were skipped in 7 of 7 runs:
- test_live_fetch.py:34
- test_real_indicator_validation.py:20 and :33
- test_second_route_compare.py:140
- test_throughput_50.py:21
- test_tv_provider.py:260

No recorded run used `-m network`. On this evidence the network tests have never run in a recorded check, so the evidence grade is no-pass-evidence.

## Uses and limits

- It sees only the runs someone saved. A `-m network` run that went to the console and was never written down does not count.
- The `-rs` identity is the skip call's file:line, not the test id. A skip raised in a fixture or conftest groups every test it skips under one location. Use `-rA`, `-v` or JUnit output to get per-test ids and real pass evidence.
- Read-only. Files over 50 MB are skipped, and a text file counts only if it looks like pytest output.
