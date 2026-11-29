---
name: escape-proof
description: Stop the backslash trap on this PC - a doubled backslash or a Windows drive path sent through a Bash heredoc or python -c arrives halved or mis-escaped, so file text, regexes and paths break silently; the habit is the Write or Edit tool for any text that carries a backslash, and scripts/escape_check.py flags a command carrying the pattern (it can run as a PreToolUse hook on Bash). Use this whenever you are about to write a shell command that carries Python code, a regex, a Windows path or file text with escapes, when generated code came out with a real newline or tab where an escape sequence was meant, or when a heredoc-written patch script silently changed a regex. Not for the other Windows traps such as device file names, .bat calls or setx (use windows-gotchas), and not for finding retyped python snippets worth promoting to scripts (use heredoc-promoter).
---

# escape-proof

**The fact (measured 2026-10-13):** in this Bash layer a single escape such as `\n` reaches Python intact, but a doubled
backslash `\\` arrives halved. So code meant to *write* the two characters `\n` into a file writes a real newline, and
`replace('\\', '/')` becomes a syntax error. Windows paths (`C:\Data\x.csv`) break a second way: Python reads `\D`, `\x`
and `\U` as escapes. This cost 24+ incidents across three sessions, including after the design rules forbade heredocs -
a sentence did not stop it. A checker does.

## The habit
1. Any text containing a backslash that must survive literally (file contents, regexes, paths, escapes meant for a file)
   goes through the **Write** or **Edit** tool, never through a shell heredoc or `python -c`.
2. A multi-line Python edit script: Write it to a file in the job's tmp folder, then `python thatfile.py`.
3. Paths given to Python: `C:/Autotrade/...` or `Path(r"C:\Autotrade")` in a written file.
4. PowerShell does not use backslash as an escape, so a .ps1 run through `powershell.exe -File` is safe for Windows
   paths (the PowerShell tool itself is off on the PC: Max, 2026-10-31).
5. **Never put a call that may be blocked in the same parallel batch as a call that depends on it.** A block stops only
   that one call; its siblings still run. Send the edit first, see it succeed, then send the run.

## The checker
`scripts/escape_check.py` flags a doubled backslash or a drive path inside a heredoc body or a `python -c` argument.
```
python ~/.claude/skills/escape-proof/scripts/escape_check.py --check "<command>"     # prints ok, or the reason
```
Replayed over every Bash command of the last three sessions it would have stopped 2.7-5.5% of them (19, 46 and 56
commands) - the ones carrying the pattern that breaks. Tests: `scripts/test_escape_check.py` (14 tests, built from the
real broken commands; 7 of 7 planted bugs caught).

## Making it a hard guard (Max's choice: it changes every session's behaviour)
Add to `C:\Users\Max\.claude\settings.json` under `hooks`:
```json
"PreToolUse": [{"matcher": "Bash", "hooks": [{"type": "command",
  "command": "python C:/Users/Max/.claude/skills/escape-proof/scripts/escape_check.py"}]}]
```
A blocked call shows the reason and the fix (use Write). The checker never blocks on its own error (bad input -> allow).
`python scripts/escape_check.py --selftest` checks the detection on synthetic commands (never reads stdin or the hook).

## Scars
- 2026-10-20 (session cd78402b, L1813-L1818): a heredoc patch adding holdout arguments (OUT, SKIP) to build_set.py was
  sent in one parallel batch with the background run `python -I build_set.py C:\Autotrade 40 holdout.json set.json`.
  The hook blocked the heredoc ("heredoc 'EOF' carries a backslash sequence ('N:\\')"), the sibling run started anyway
  (task b96aaca9d) with the OLD script, which ignored the holdout arguments. The same pair was sent again at L1817 and
  the same thing happened. Fix: Write the patch as a file, run it, check, and only then start the dependent job.
