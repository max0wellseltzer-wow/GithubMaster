---
name: windows-bypass-fixtures
description: Attack a check that decides "this path is inside", "this host is local" or "a human did this" with Windows-spelled bypass inputs - dot-dot behind mixed slashes, a sibling sharing the root prefix, extended-length and device prefixes, drive-relative paths, UNC shares, case and slash variants that must still pass, loopback lookalikes and real loopback spellings, stdin redirected from NUL in every spelling, and a live run with stdin on the null device (NUL answers isatty True). Reports FOOLED / FALSE-REJECT / RAISED per fixture and exports the fixtures as JSON for pytest. Use this whenever a guard, hook, sandbox, grant or path check is written or changed, before trusting a Linux-tested check on the PC, or when Max asks whether a check can be fooled on Windows. Pairs with windows-port-audit, windows-gotchas, hostile-caller-pass and guard-respect.
---
# windows-bypass-fixtures

## The problem (2026-10, re-found 2026-10-16)
tv-forge E68: `forge grant ... < NUL` from a script passed as a person, because the NUL device answers
`isatty() == True`. E69: a loopback guard and path checks written against Linux spellings. windows-truth's step 5 -
"checks that decide a human did this, this is local or this path is inside get an adversarial test using the Windows
spelling of the bypass" - was the one step never shipped (deep mine D section 2). windows-port-audit scans code for
known traps statically; nothing fed a check the hostile inputs and watched its answers.

## Procedure
1. Find the decision function (path -> bool, host -> bool, command line -> bool, or a no-argument "is a person here").
2. Run the matching kind: `path-inside --root R`, `loopback`, `human-cmd`, or `isatty-nul` (a child process with
   stdin on the null device calls the function; True there is FOOLED).
3. Read FOOLED first (a security bypass), then RAISED (a crash on hostile input is a finding), then FALSE-REJECT (a
   legitimate spelling refused - usability, not security).
4. Fix with the platform's own normalisation (ntpath.normcase + normpath + commonpath, strip \\?\ and \\.\ prefixes,
   ipaddress.is_loopback with ipv4_mapped, GetConsoleMode for a console) and keep the fixtures as a regression test:
   `--list KIND` prints them as JSON for `pytest.mark.parametrize`.

## Usage
```
python winbypass.py guard.py:is_inside --kind path-inside --root "C:\X\safe"
FOOLED       False   True    C:\X\safe\..\evil   (dot-dot after root)
FOOLED       False   True    C:\X\safe_evil\f   (sibling sharing the prefix)
python winbypass.py net.py:is_local --kind loopback
python winbypass.py C:\Autotrade\tv-forge\forge\__main__.py:_console_stdin --kind isatty-nul
python winbypass.py --list path-inside --root "C:\X\safe" > fixtures.json
python winbypass.py --selftest          # 9 PASS lines
```
Exit: 0 nothing FOOLED or RAISED, 1 otherwise, 2 bad input. Targets are loaded under a private module name (never
`__main__`, so a CLI module does not run) with bytecode writing off.

## Evidence
Real run 2026-10-16 on tv-forge's `_console_stdin` (the E68 fix) with stdin on NUL: OK (False) - the GetConsoleMode
fix holds. The first attempt loaded `forge/__main__.py` under the name `__main__` and ran its CLI (RAISED); the loader
now uses a private name. Selftest (on this Windows PC: a bare `sys.stdin.isatty()` is FOOLED under NUL, reproducing
E68): planted 3, caught 2 - dropping `stdin=DEVNULL` from the child survived because the harness's own stdin is
already not a console here (equivalent in this environment; it would matter from an interactive shell).

## Provenance
skill-foundry dry run 2026-10-16: "windows-bypass-fixtures: PASSES ALL GATES" (finder top hit broadcast-spawn norm 0.27).
Source: deepmine D section 2 and direction 5 (windows-truth step 5, tv-forge E68/E69).

Pairs with windows-port-audit (static trap scan), windows-gotchas, hostile-caller-pass, guard-respect, probe-kit.
