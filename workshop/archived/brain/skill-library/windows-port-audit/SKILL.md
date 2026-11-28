---
name: windows-port-audit
description: Find the Windows-only failures that Linux CI cannot see in code written by a cloud session (or any code that never ran on the PC) before a 25-minute check finds them - cp1252 pipes, CRLF bytes under a hash, hand-built child envs, isatty on NUL, 32-bit ctypes handles, asyncio socket guards, slash-joined path asserts, POSIX-only modules, deleting a still-open file, case-twin globs, rename onto an existing file. Ships audit.py, a scanner proven on the real incidents. Use before landing any cloud branch or claude/* work on the PC, when a check passes on Linux CI but fails on Windows, when a test fails only on the PC, and as step zero of merge-cloud-branch.
---

# windows-port-audit

The Linux-built code that reached this PC on 2026-10-12/13 failed here in a CLOSED family of ways: tv-lens E22
(ctypes handle cut to 32 bits, a socket guard that blocked asyncio's socketpair, path slashes), tv-forge E68 (NUL
passes isatty, so a script passed as a person) and E69 (loopback guard, paths), and tv-blend E5 (cp1252 pipe crash)
and E6 (CRLF under a hash). Counts as reported: 9 failures at the tv-lens/tv-forge landing and 12 in tv-forge's
full Windows run (peer reports on 2026-10-13; they may overlap), and 6 in tv-blend (E5 failed 5 CLI tests, E6 one;
measured). Each was found by a full check that took 9-47 minutes on 4 GB of RAM. A closed family can be scanned for
in seconds.

## Run it

```
python .claude/skills/windows-port-audit/audit.py <project or folder>          # everything
python .claude/skills/windows-port-audit/audit.py --diff origin/main           # only .py files a branch added/changed
python .claude/skills/windows-port-audit/audit.py --only W-CP1252,W-CRLF <path>
python .claude/skills/windows-port-audit/audit.py --strict <path>              # exit 1 if anything is flagged
```

Every line is a SUSPECT with a code. Open it, then either fix it, or mark the line `# win-ok: <why it is safe>`
(the reason is required reading for the next person), or say in the report why it stays.

| code | what goes wrong on Windows | the fix | earned by |
|---|---|---|---|
| W-CP1252 | a CLI's stdout to a pipe is cp1252; one non-ASCII char crashes it AFTER printing, exit 1 | `stream.reconfigure(errors="backslashreplace")` for stdout and stderr in `main()` (screener/cli.py idiom) | tv-blend E5 |
| W-CRLF | `write_text("x\n")` stores `x\r\n`; a hash or `read_bytes()` sees other bytes | `write_bytes(b"...")` or `newline=""` | tv-blend E6 |
| W-ENV | `subprocess.run(..., env={...})` drops SYSTEMROOT, PYTHONUTF8, PATHEXT | `env={**os.environ, "X": "1"}` | tv-blend test_cli |
| W-ISATTY | the NUL device answers `isatty() == True` | also require `GetConsoleMode` on the stdin handle | tv-forge E68 |
| W-CTYPES | a Win32 HANDLE returned without `.restype` is cut to 32 bits | set `.argtypes` and `.restype` (wintypes.HANDLE) | tv-lens E22 |
| W-SOCKETGUARD | replacing `socket.socket` blocks asyncio's self-pipe (socketpair = connect to 127.0.0.1) | patch `connect`, allow 127.0.0.1 and ::1 | tv-lens E22, tv-forge E69 |
| W-SLASH | `assert str(path) == "a/b"` fails: Windows prints `a\b` | compare Path objects or `.as_posix()` | tv-lens E22 |
| W-ENCODING | `read_text()` / `open()` without `encoding=` uses cp1252 | `encoding="utf-8"` | (common) |
| W-OPENDEL | deleting or renaming a file that is still open: PermissionError (POSIX allows it) | close first, or delete after the `with` | tv-harvest 7626e1b (columnar `_Rows`) |
| W-GLOBCASE | globs ignore case: `'f*'` also matches `F.parquet`; `*/errata.md` + `*/ERRATA.md` list each file twice | `case_sensitive=True`, or one glob | tv-harvest test_mirror; tv-lens hub/memory.py:26 |
| W-RENAME | `os.rename` / `Path.rename` raise when the target exists (POSIX replaces) | `os.replace` / `Path.replace`; `# win-ok:` when failing is the point | (common) |
| W-POSIXPATH, W-POSIXMOD | `/usr/bin`, `/dev/null`, `fcntl`, `os.fork`, `SIGKILL`... | `os.devnull`, `shutil.which`, platform branches | (common) |

A file that already carries a code's known fix (`.restype =`, `GetConsoleMode`, a loopback allowance) is not flagged
for that code again.

## Proof it works (2026-10-13, receipts in the session that built it)
- tv-lens + tv-forge as the cloud wrote them (claude/intelligent-gates-l4kpv5): 13 suspects, including all six
  incident sites behind E22 and E68 (courtesy.py's three ctypes lines, the isatty door, both conftest socket guards).
  The same folders on main after E22/E68/E69: 5 - none of the fixed sites; what remains are two CLIs without
  reconfigure and three write_text-near-bytes suspects nobody has hit yet.
- tv-blend 6d2e202 (before E5/E6): flags the exact E5 line (`__main__.py` main) and the exact E6 line
  (test_data_edge.py:226). c4bf23c (after): both gone; the hand-built env in test_cli.py:31 remains (true: still unfixed).
- First drafts were too noisy (71 suspects on tv-blend, 48 of them selftest scripts): the codes were narrowed to the
  shape of the real incidents. If you add a code, prove it the same way - before/after on a real fix - and plant a line.

- **W-OPENDEL, W-GLOBCASE, W-RENAME** (added by max-a1, 2026-10-13; they need the syntax tree, so they live in
  `_tree_suspects`; tests in `test_audit_tree_codes.py`, 14 pass, 8 of 8 planted mutants killed). The seven
  codes above still score as posted: tv-lens + tv-forge cloud branch 13 -> main 5. The new codes on the same trees:
  - tv-harvest 7626e1b^ -> 7626e1b: W-GLOBCASE 3 -> 2. The fixed line (tests/test_mirror.py:80) is gone; the other
    two are unchanged and not yet hit.
  - W-OPENDEL scores 0 -> 0 there: the real incident hid its handle inside a class (`_Rows`), which no syntactic rule
    sees. A first draft flagged any delete near any open and gave 4 false alarms both before and after the fix. The
    rule now needs the same path opened, then deleted with no close() between. It is proven on planted lines only.
  - lf_old/lf_new: W-GLOBCASE 4 -> 4, all real and latent. One is a live bug: `tv-lens/lens/hub/memory.py:26` globs
    both `*/errata.md` and `*/ERRATA.md`. Proven on this PC, the same file comes back twice.
  - tv-blend 6d2e202/c4bf23c: not re-scored, because the branch wip/eager-cray-nof1xc/tv-blend is not checked out here.
  - In the workspace (tools, experiments, tv-screener): W-RENAME 2 (tools/nightly.py:178 is deliberate and should
    carry `# win-ok:`), W-GLOBCASE 4.

## Where it sits
1. Before merging a cloud branch: `--diff origin/main` on the branch checkout (merge-cloud-branch step zero).
2. If anything is flagged, fix it in the same landing and write the erratum (the project's errata.md).
3. Still run the project's check on Windows: the scanner narrows the search, it is not the proof.
4. Tell the cloud author the codes it hit, on #41, so the next branch arrives clean.
5. Memory pressure is NOT in this family: "OpenBLAS ... giving up" or a 400-second test file at 0.2 GB free is the
   machine, not the code - rerun narrowly before calling anything a Windows bug (doubt-mind move 14).

`python audit.py --selftest` checks the codes on planted synthetic sources in a temp dir (stdlib only, no pytest needed).

Tool placement: copy `windows-port-audit__audit_extra.py` to `C:\Users\Max\.claude\skills\windows-port-audit\audit_extra.py` (candidate #19).
Append the text below the line to windows-port-audit/SKILL.md.
----------------------------------------------------------------------------------------------------------------------

## Five more codes: audit_extra.py (added 2026-10-16)
Session 4443f5bc found the same family again, each by a full check that cost a rerun: brace E1 (2026-10-15, first
Windows run, 4 of 69 failed: `./check.sh` WinError 193, `python3` absent, a rooted "/etc/passwd" passing a path-escape
check), the GT35 hook written with `python3` (would have blocked every edit), tv-lens path slashes (L674-L752).
**Trigger: run audit.py AND audit_extra.py right after merging any cloud branch, before the first full check.**
```
python audit_extra.py <project or folder> [--strict]      # also scans .json/.md/.sh/.bat/.toml, incl. .claude/
python audit_extra.py --selftest                           # 10 PASS; planted 6, caught 6
```
| code | what goes wrong on Windows | the fix |
|---|---|---|
| W-PYTHON3 | `python3` in a hook, settings, script or instruction: absent, or the Store stub | `python` |
| W-SHEXEC | subprocess or a command tuple running `./check.sh` directly (WinError 193 / rc 127) | `bash check.sh` |
| W-ISABS | `if p.is_absolute() ...: raise/refuse` as an escape guard: "/x" has no drive, so it passes | refuse on `Path(p).anchor` |
| W-LINESEP | a python child's captured BYTES compared with `b"...\n"`: its print() wrote `\r\n` | `text=True` or `os.linesep` |
| W-PATHPRINT | a test asserts `"dir/file.ext" in out`: a printed Path has backslashes | print `.as_posix()` |
Proof on real code: brace before E1 (5cc49b3^) 5 suspects including all three incident lines (glossary.py:17
`./check.sh`, glossary.py:44 `python3`, spec.py:34 `is_absolute`); after E1 (5cc49b3) 2, both clarity.py:17, a list of
known command words (waive with `# win-ok:`). Whole workspace today: 6 suspects - tv-desk/check.sh:4 runs `python3`
(real if check.sh is ever run on the PC), the rest are waivable (a Linux deploy script, a tuple that accepts both
names, an erratum quoting the old command, the clarity.py list). W-LINESEP and W-PATHPRINT have no real incident
line to score against yet: proven on planted lines only. First drafts flagged every `is_absolute()` (8 sites, none a
guard), git-blob byte checks (5) and plan ids like `plan/a` (1); the rules were narrowed to the incident shapes.
For hooks, also run the hook-preflight skill (it runs the hook with real events).

Append to C:\Users\Max\.claude\skills\windows-port-audit\SKILL.md (candidate #55, windows-ci-leg).
Tool: copy windows-port-audit__ci_windows_leg.py to C:\Users\Max\.claude\skills\windows-port-audit\ci_windows_leg.py
The CI change itself (.github/workflows/check.yml) is NOT made here: it costs Windows runner minutes, so it is
Max's call; the tool prints the lines to add.
----------------------------------------------------------------------------------------------------------------------

## Meet Windows in CI, not at the landing (added 2026-10-16)
PLATFORM is the best-mechanised errata class (20 of 22 fixes have tests) and still grows on every landing: each
Linux-built branch fails on its first Windows run. 14 entries in 9 projects: brace E1 (4 of 69 failed), tv-lens
E22 (6 failed), E23, tv-harvest E11 (3), tv-screener E72 (numpy stubs differ), E74, E80, tv-blend E5, E6, E9,
tv-forge E68, tv-forward E4, tv-core E22, E24. E80, E11 and E22 each cost an hour or more at the PC landing.
The audit above finds known Windows traps by pattern; a Windows CI leg finds the unknown ones before the landing.
```
python ci_windows_leg.py C:\Autotrade\.github\workflows    # WINDOWS_ON_PUSH / WINDOWS_ON_DEMAND_ONLY / NO_WINDOWS; exit 1 unless one runs Windows automatically
python ci_windows_leg.py --snippet                        # the matrix lines to add (ubuntu-24.04 + windows-2025, pinned)
python ci_windows_leg.py --selftest                       # 8 PASS lines
```
Real run 2026-10-16: `check.yml` is WINDOWS_ON_DEMAND_ONLY - windows-2025 exists only as a workflow_dispatch option;
push and the Monday schedule run `inputs.os || 'ubuntu-24.04'`, i.e. Linux. Recommended: add the matrix leg on
push (at least for `claude/**` branches, where cloud work lands from); until then, dispatch the Windows run by hand
before landing any cloud branch, and say in the landing report which one ran.
Planted 5, caught 5 (dispatch-only counted as automatic; block-list matrix not read; schedule not automatic; the
`on:` regex eating the newline - a real first-draft bug; exit code ignoring the verdict).
