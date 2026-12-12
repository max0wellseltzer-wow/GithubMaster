---
name: live-root-pollution-guard
description: Prove a test, fixture, selftest or one-off scratch script did not write into the LIVE shared/ and data/ records - snapshot (size, mtime, tail hash) before and after and fail on any change; run a script with AUTOTRADE_ROOT pointed at a fresh temp root and list what it wrote there; flag module- or session-scoped pytest fixtures that run BEFORE the autouse fixture that isolates the root. Use this whenever a test, fixture, golden re-capture, rehearsal or scratch script imports project code that resolves AUTOTRADE_ROOT or tv_core.paths.root(), when a chain gains a record nobody meant to write, before running any "offline" experiment on the PC, and when adding a module-scoped fixture.
---
# live-root-pollution-guard

## The problem
Append-only live records cannot be edited. A fixture that writes one is permanent damage that needs an erratum and
a NOTE entry, and it is often found days later. Mined 2026-10-16 (layer 4 #47-#57, candidate #48), 8 entries in
3 projects:
- tv-forge E17: a MODULE-scoped fixture registered 2 synthetic views as RUN records in the REAL shared registry -
  it ran before the function-scoped autouse fixture that points AUTOTRADE_ROOT at a temp dir.
- tv-forge E70: a one-off `rehearse.build` wrote into the real root. E35: a "read" created empty live chain files.
- tv-tests E22: 11 fixture tries reached the LIVE Tries Log (found by an era audit, days later). E13: Git Bash
  PYTHONPATH imported the LIVE harness. E15: `/c/Users` became `C:\c\U`.
- tv-screener E11: an "offline" test fetched live data. E52: `get=http_get` bound at def time (that shape is
  call-time-collaborators' job).
tv_core.paths already has `temp_root()` / `isolate()` for scripts that call them. This skill covers the code that
does not, and gives the proof: a before/after diff of the live tree.

## Procedure
1. Running a scratch script, rehearsal or golden re-capture on the PC: run it through `sandbox --live` so it gets a
   temp root AND the live tree is proven unchanged. Report "LIVE TREE UNCHANGED" with the command.
2. Running a test module you did not write, or one that just gained a fixture: `guard` it on a scratch copy of the
   workspace (never let a suspected polluter run against C:\Autotrade itself).
3. Adding a module/session fixture: run `fixtures` on the tests dir. `R-SCOPE-ORDER` = the fixture runs before the
   root guard and touches nothing temporary: make it depend on the root fixture (add it as an argument), give it
   its own `monkeypatch`/env root, or make the root fixture session-scoped. `R-SCOPE-ORDER?` = it writes to
   tmp_path_factory paths; read what it calls for anything that resolves `root()`.
4. If a diff shows a live change: stop, do not "clean it up" (append-only); write the erratum + NOTE entry and the
   test that would have caught it.

## The tool
```
python rootsnap.py snap C:\Autotrade --sub shared,data\forward --out before.json
python rootsnap.py diff before.json                                  # UNCHANGED, or ADDED/REMOVED/CHANGED lines; exit 1
python rootsnap.py guard <root> --sub shared -- python -m pytest tests/test_x.py -q -p no:cacheprovider
python rootsnap.py sandbox --live C:\Autotrade --sub shared -- python experiments/rehearse.py
python rootsnap.py fixtures tv-screener/tests tv-lens/tests
python rootsnap.py --selftest                                        # 10 PASS lines, SELFTEST PASS
```
`guard`/`sandbox` end with `VERDICT: CLEAN|POLLUTED (command exit N)`; exit 1 when polluted, else the command's
own exit code. A fingerprint is (size, mtime_ns, sha256 of the last 4096 bytes), so an append, a same-size rewrite
and a touch all show.

## First real run (2026-10-16, static only)
`fixtures` over tv-forge, tv-screener, tv-core, tv-tests, tv-lens, tv-harvest tests: 27 module-scoped fixtures run
before a function-scoped autouse root fixture (`_isolated_autotrade_root`): 11 `R-SCOPE-ORDER` (tv-screener's
intraday fixtures, which build in-memory supervisors) and 16 `R-SCOPE-ORDER?` (tmp_path_factory). None is
confirmed polluting: the reads so far show in-memory work. The first draft also flagged test_validation_campaign's
`runs`, which sets AUTOTRADE_ROOT itself - fixtures that point the root themselves are now skipped. The dynamic
`guard` (on a scratch copy) is the verdict; the static list says where to run it first.

## Proof the selftest can fail
Planted 5, caught 5 (fingerprint without the tail hash; diff forgetting ADDED; sandbox not setting the variable;
snap reading only the top level; the scope comparison reversed).

Pairs with call-time-collaborators (import-time defaults), live-only-edge, check-under-concurrent-writers,
chain-fork-guard and windows-gotchas (the Git Bash path mangling behind tv-tests E15).
