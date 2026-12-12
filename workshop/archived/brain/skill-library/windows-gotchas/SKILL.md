---
name: windows-gotchas
description: Hard-won facts about running this project on Max's Windows PC (4 GB RAM, Claude Code, Git Bash and PowerShell) - reserved device names like PRN as file names, backslashes halved in heredocs and python -c, .bat files that need a .\ prefix and NoDefaultCurrentDirectoryInExePath cleared, setx needing a restart, background jobs dying with the session, which repo git is really talking to, and other traps that each cost real time here; ships winlint.py (lints a shell or Python snippet for them) and repo_guard.py (refuses a git write in the wrong repo). Use this whenever you are about to run shell commands, write paths, start a long job or edit settings on this PC, and when a command hangs, is blocked, loses backslashes, says command not found, or a file will not write on Windows, or Python says Unexpected UTF-8 BOM. Not for scanning Linux-written code for Windows-only failures before a long check (use windows-port-audit) and not for what to do after tv-guard blocks a command (use guard-respect).
---

# windows-gotchas

Each line is an incident, not a guess.

- **PRN, CON, AUX, NUL, COM1-9, LPT1-9 are devices.** `PRN.part` is the printer. The stock download died twice at
  the ETF "PRN" (first "Permission denied", then a write that hung forever, found only by a stack dump). Such files
  are named `PRN_.csv` (tools: `harvest.us_stocks.file_stem`). Never name a file after a ticker without that.
- **`! command` in the Claude prompt runs Git Bash and eats backslashes.** Write paths with forward slashes:
  `! python C:/Users/Max/AppData/...`. Never put two `! python` in one line (the second is glued to the first).
- **`setx NAME value` is read only by programs started afterwards.** Restart Claude Code after it.
- **Background jobs started by Claude Code die when Claude Code closes or runs low on memory.** For a download that
  must outlive the session, run `tools/download_stocks.bat` in its own window.
- **`.bat` checks:** call `.\check.bat`, never bare `check.bat`; before `check_all.bat` clear
  `NoDefaultCurrentDirectoryInExePath` in PowerShell.
- **Heredocs mangle backslashes.** Put multi-line Python in a file and run the file.
- **CRLF warnings on git add are harmless** ("CRLF will be replaced by LF"). Do not "fix" them.
- **Files that hold a lock for a moment** (virus scan, a reader): retry a few times before failing
  (`harvest.us_stocks._write`).
- **Claude Code's own safety check is separate from tv-guard.** It refuses a session editing tv-guard, even dry
  runs, and may refuse a command that merely mentions loosening the guard. Hand Max a small script to run with `!`.
- **tv-guard reads command TEXT.** A command containing the name of a protected file such as `SEALED.md` in a write
  position is blocked: put such code in a script file. It still protects prompts/, SEALED.md, *.chain.jsonl,
  PROMPTS_CHANGELOG.md, destructive commands and secrets.
- **Memory is per starting directory.** `~/.claude/projects/C--Autotrade/memory` and `C--Users-Max/memory` are
  different folders. `python C:/Autotrade/tools/claude_sync.py` keeps them identical.
- **Yahoo `range=max` lies** (quarterly or hourly bars). Always `period1=0&period2=<now>&interval=1d`.
- **Free RAM was 0.4 of 3.9 GB with a download running.** Two Claude windows plus a browser is too many.
- **Heredoc backslash halving is real.** `\n` or `\t` inside a heredoc-written Python string became real line breaks
  or tabs and broke generated code. Use the Write/Edit tools for any file whose text contains backslashes.
- **Paths: Windows Python wants `C:\...`.** A path like `/c/Autotrade/...` given to Python created a stray `C:\c\Autotrade`.
  Pass relative paths, or run from the project root.
- **Long test runs outlast the 120 s tool timeout.** Run them with `run_in_background` and wait for the notice.
- **A sed line number is a guess until you print the line.** Check with `sed -n` right before `sed -i 'Ns/.*/'`.
- **Code from Linux fails here in a known family:**
  - cp1252 pipes crash a CLI that prints non-ASCII;
  - `write_text` stores CRLF under a hash;
  - a hand-built `env=` loses SYSTEMROOT;
  - NUL passes `isatty()`;
  - ctypes cuts 64-bit handles to 32 bits;
  - socket guards block asyncio's socketpair;
  - path asserts written with slashes fail.

  Scan for it with the windows-port-audit skill (`audit.py`) before a long check. (2026-10-13: tv-lens E22, tv-forge
  E68/E69 and tv-blend E5/E6 were all this family.)
- **Heredocs halve backslashes in regexes too** (2026-10-13). A Python patch script written through a Bash heredoc
  turned `\s` into `s`. Its `assert t.count(old) == 1` refused to write, so nothing broke. Edit regex source with the
  Edit tool, and give every scripted replacement such an assert.
- **What exactly is halved (measured 2026-10-13, quoted `<<'EOF'` heredoc through the Bash tool):** `print(repr('x\\y'))`
  printed `'x\\y'` with length 3 and a "\y invalid escape" warning, i.e. the doubled backslash arrived as ONE; a single
  `"a\nb"` arrived intact (Python then reads it as a newline, as it should). So code meant to WRITE a literal `\n` into
  a file (written `\\n`) writes a real newline instead. The `\s` -> `s` case above shows other shapes can break too; the
  escape-proof skill's checker (`escape_check.py`) flags doubled backslashes and drive paths in heredocs and `python -c`.

## The tool (ships with this skill)
```
python ~/.claude/skills/windows-gotchas/winlint.py snippet.sh other.py      # or "-" to read stdin
python ~/.claude/skills/windows-gotchas/winlint.py --selftest
# library: from winlint import lint   ->  [(line, code, message), ...]
```
Lints a shell or Python snippet for the incidents above before it runs: device names as file names (PRN.csv) and
tickers interpolated into file names, backslashes inside heredocs or `python -c`, `2>NUL` in bash, `/c/...` paths given
to Python, unquoted drive paths with spaces, bare `name.bat`, two `! python` on a line, `sed -i` by line number without
a print, `setx`, hand-built `env=`, and `write_text` (CRLF). Pairs with escape-proof's `escape_check.py` and
windows-port-audit's `audit.py`.

## Know which repo `git` is talking to (2026-10-16)
- **The shell's directory resets, and every tv-* folder is its own repo.** On 2026-10-15 the Bash tool's cwd reset to
  the tv-core worktree and a tv-blend merge ran there (harmless only because the ref did not exist there); a grep read
  tv-core's CLAUDE.md as tv-blend's. Inside a submodule `git` talks to the submodule; one level up, to the root repo.
- Before any git WRITE (merge, commit, reset, checkout, push), print `git rev-parse --show-toplevel` and refuse if it
  is not the repo you mean - or let the guard do it and run the command only on a match:
```
python repo_guard.py C:\Autotrade\tv-blend --cwd <dir> [--remote tv-blend] -- git merge origin/wip/x
  OK: C:/Autotrade/tv-blend                     -> runs the command, returns its exit code
  MISMATCH: git here is C:/Autotrade/tv-core, expected C:\Autotrade\tv-blend - refusing     -> exit 3, nothing run
python repo_guard.py --selftest                 # 8 PASS lines (temp nested repos)
```
- Prefer `git -C <path>` over relying on cwd; read a project's CLAUDE.md by its full path, never "CLAUDE.md".
Real run 2026-10-16: expected tv-blend with cwd tv-core -> MISMATCH exit 3; cwd tv-blend\tv_blend -> OK.
Planted 5, caught 5 (path normalisation, command gating, remote identity, prefix-match bug, arg check).

Append to C:\Users\Max\.claude\skills\windows-gotchas\SKILL.md (candidate #20, the 3 items). No tool.
----------------------------------------------------------------------------------------------------------------------

## Three more traps (added 2026-10-16, session 4443f5bc)
- **A colon in command text can read as a path with an alternate data stream** (`name:stream`). The guard misread a
  colon in a commit message that way (transcript L1906/L1911). Commit messages go in a file written with the Write
  tool and `git commit -F file`; see guard-respect "When the guard reads TEXT".
- **Git Bash has no `rev`** ("rev: command not found", L527). Neither assume other util-linux extras (`tac` exists,
  `rev`, `column` may not). Do string reversal in Python, or check with `command -v rev` first.
- **No writes to root paths from Git Bash.** `/tmp_ours` and `../pk.txt` from a root cwd gave "Permission denied"
  (L64, L653): `/` in Git Bash is the Git install folder, not a scratch area. Write into the session scratchpad (or
  the project) with an absolute path.
- **Plugin hooks that call `python3` fail on every edit.** The design-drift plugin's PostToolUse hook printed
  "python3: command not found" after every Edit/Write (10-19); this PC has `python` only. Fixed by changing
  `hooks/hooks.json` in the synced plugin folder to `python`, which a plugin re-sync may undo; check with
  `grep -r python3 ~/.claude/plugins/synced/*/*/hooks/hooks.json`. Before trusting a new hook, see **hook-preflight**.
- **FreeConsole() swallows your own output.** A PowerShell probe that detached to read another window's console
  printed nothing at all (10-19). Do the attach in a child process with piped stdout, or write results to a file
  (see terminal-copy-paste/probe_terminal.py).
- **The registry is not the live console.** `HKCU\Console` QuickEdit=1, but Claude Code resets its window's input mode
  to 0x208 (no QuickEdit), so dragging may not select text while Claude runs. Probe the live mode, not the registry.
Also seen again in the same session (already listed above): `<` is reserved in PowerShell (L1209), Invoke-Expression
string-terminator errors (L401), `gh` receiving 2 arguments from a split string (L452), and `check.bat` not recognized
because of NoDefaultCurrentDirectoryInExePath "again" (L30, L292).

## More traps (added 2026-10-24, session cd78402b; L numbers in that transcript)
- **PowerShell hands Python a UTF-8 BOM.** JSON piped from PowerShell to `json.load(sys.stdin)`, or a file written with
  `Out-File -Encoding utf8`, starts with a BOM: "Unexpected UTF-8 BOM (decode using utf-8-sig)" (L138 statusline.py,
  L326 plan_overlap.py). Read input with `encoding="utf-8-sig"`; for stdin use
  `json.loads(sys.stdin.buffer.read().decode("utf-8-sig"))`.
- **The same BOM lands in a git commit subject.** `$msg | Out-File -Encoding utf8 msg.txt; git commit -F msg.txt` made
  subjects start with an invisible U+FEFF (L10490, three repos). Write the message file with the Write tool, or
  `[IO.File]::WriteAllText($p, $msg, (New-Object Text.UTF8Encoding $false))`.
- **An empty variable in a refspec.** In the same loop `$b` came back empty and `git push origin HEAD:$b` failed
  "invalid refspec 'HEAD:'" (L10490). Print the variable, or refuse when it is empty, before a push.
- **`bash` is not a command in the PowerShell tool** (L655, "The term 'bash' is not recognized"). Use the Bash tool for
  .sh scripts, or the full path to Git's bash.exe.
- **Nested `$( ...; ... )` inside a foreach on one line broke the PowerShell parser** ("Missing closing ')'", L10508).
  Assign each value on its own statement, or put the loop in a .ps1 file.
- **Writing to the Public desktop with RunAs** was denied by the auto-mode classifier as "Modify Shared Resources"
  (L212). Write to Max's own desktop or hand him the step.
- **Windows multiprocessing re-runs the script's top level in every worker.** A ProcessPool script with no
  `if __name__ == "__main__":` guard broke the pool (BrokenProcessPool, L8853/L8877). Always add the guard.
- **A held SQLite file blocks temp cleanup.** `TemporaryDirectory()` raised on a still-open `latest.db` (L8372): use
  `TemporaryDirectory(ignore_cleanup_errors=True)` (Python 3.10+) and close connections first.
- **WinError 5 / 32 on a reused scratch folder** (`...speed\w200\diff\1\cache\cci.db`, L8853): a handle from an
  earlier run still held it. Do not fight it; use a fresh, timestamped folder name.
