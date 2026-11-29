---
name: native-verdict
description: Run a native command (python, git, gh, pip, a .bat) on Windows and judge it by its own exit code - native_verdict.py runs it with PYTHONIOENCODING=utf-8, trims stdout to --head and --tail lines after the process ends (a `| Select-Object -First N` cut stops a big producer and turns exit 3 into -1, shown as 255), sorts stderr into NOTICE lines (pip [notice], git CRLF warnings, push progress) and real STDERR, adds a HINT for charmap UnicodeEncodeError, and prints PASS / PASS-WITH-NOTICES / PASS-WITH-STDERR / FAIL exit N while exiting with the command's own code. Use this whenever you want only part of a long native output, a command exited 255 or -1, PowerShell shows NativeCommandError for a command that may have worked, a Python script dies with 'charmap' codec errors, or a report states whether a native command passed. Pairs with windows-gotchas, long-job and token-thrift.
---

# native-verdict

## The problem
Three ways this PC reports a native command wrongly:
- Session 354b5502 (2026-10-27): `python ... | Select-Object -First 1` on 20 000 lines of output gave
  `$LASTEXITCODE` -1 and tool exit 255 for a script that exits 3; with 2 lines it kept 3. `-First` stops the
  producer early.
- 22b0013f:1143: a pip "[notice] A new release of pip is available" line was reported as exit 1; CRLF warnings
  from git show up as NativeCommandError (23 hits across 5 sessions, per the 2026-10-27 transcript scan).
- 22b0013f:6206: `UnicodeEncodeError: 'charmap' codec can't encode character` from printing a symbol.

## Procedure
1. `python -I native_verdict.py --tail 20 -- <command> <args>`; add `--head 5` to keep the start, `--cwd DIR`.
2. Read the last line. FAIL exit N is a failure; PASS-WITH-NOTICES is a pass (the notices are listed);
   PASS-WITH-STDERR is a pass by exit code with unknown stderr lines worth a look.
3. Quote the verdict line in reports, not a PowerShell error record.

## Proof
`--selftest` 8/8 PASS (20 000-line output keeps exit 3 with head and tail kept, pip notice gives
PASS-WITH-NOTICES, a non-cp1252 symbol prints, CRLF warning sorted as notice and `fatal:` not, verdict order,
UTF-16 decoding, missing program gives 127). Real runs 2026-10-27: `git -C C:\Autotrade status --short` (13
lines, PASS) and `python -m pip --version` (PASS), each exiting 0.

## Limits
Output is captured, not streamed, so it is no use for watching a long job (long-job does that). The notice list
is short and hand-made; anything else lands under STDERR. Commands are run without a shell: PowerShell cmdlets
need `powershell -NoProfile -Command ...` as the command.
