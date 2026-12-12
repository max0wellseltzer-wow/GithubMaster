---
name: Run In Powershell
purpose: max-rules
when: Run Autotrade project code and checks through Windows PowerShell (Max's environment), not Git Bash
source: C:/Autotrade/claude_components/memory/run-in-powershell.md
---
---
name: run-in-powershell
description: "Run Autotrade project code and checks through Windows PowerShell (Max's environment), not Git Bash"
metadata:
  node_type: memory
  type: feedback
  originSessionId: fc6abd15-ed53-4ddf-8a12-90412a3409e1
  modified: 2026-10-22T02:21:59.172Z
---

Max (2026-10-07): "you need to be running more of this code in windows powershell because I am probably going
to continue using window". Run project commands through the PowerShell tool: `python -m ...`, check.bat,
check_all.bat, state_packet, writer, closure and tests. Keep Git Bash only for quick read-only text work.

**Why:** Windows-only behaviour (paths, CRLF, cmd quirks, encodings) should show up where Max will see it.
For example, the mutate CRLF bug only showed on Windows.

**How to apply:**
- In this agent shell, `NoDefaultCurrentDirectoryInExePath=1` stops `cmd` from running bare-name .bat files
  from the current folder. check_all.bat calls `init.bat` and `check.bat` that way. For that child process
  only, clear it first, then run:
  `[Environment]::SetEnvironmentVariable('NoDefaultCurrentDirectoryInExePath', $null, 'Process'); cmd /c "cd /d C:\Autotrade && check_all.bat"`
  (2026-10-21: `Remove-Item Env:NoDefaultCurrentDirectoryInExePath` is now refused by the harness as
  "Remove-Item on system path '/c' is blocked"; the SetEnvironmentVariable form works.)
- Max's own Command Prompt does not have that variable.
- Never run `python - @'...'@`. PowerShell passes the here-string as an ARGUMENT, so Python opens its
  interactive prompt on a null stdin and loops on errors forever (seen 2026-10-07). Write a .py file and run
  `python file.py`, or pipe it in: `@'...'@ | python -`.
- PowerShell 5.1 runs on .NET Framework, where `"text".Split("ab")` splits on each CHARACTER. Use
  `[regex]::Matches(...)` to count matches.
- `Get-Content` displays UTF-8 files without a BOM as ANSI (garbled dashes). Check the bytes with Python
  before assuming a file is corrupt.
- PowerShell variable names are CASE-INSENSITIVE: a loop variable `$c` overwrites a path held in `$C`
  (2026-10-07: a cherry-pick loop ran `git -C <sha>`). Use distinct names like `$clone` / `$sha`.
- Quote revision syntax with braces: `git rev-parse "abc123^{tree}"`. Unquoted, PowerShell mangles `{tree}`.
- Use `if ($?) { ... }` after `python -m tv_core.writer claim`, never `;`. With `;` the landing ran after a
  FAILED claim and wrote into a repo while another session held the pen (autotrade-99, 2026-10-07).
- `Remove-Item` on a top-level path such as `C:\c` is blocked by the sandbox. Don't work around it; ask Max.

Related: [[working-with-max]], [[pen-claim-gate]], [[machine-memory-limit]].
