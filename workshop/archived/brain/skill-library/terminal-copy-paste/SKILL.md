---
name: terminal-copy-paste
description: Find out how copy and paste ACTUALLY work in the window this Claude Code session runs in on Windows, then tell the person in plain steps, and offer the one-command fix that gives plain Ctrl+C / Ctrl+V (Windows Terminal plus a Desktop shortcut that opens Claude in it). It reads facts (process chain, console registry defaults, the window's LIVE input mode, which Claude Code resets) instead of guessing. Use this whenever someone asks how to copy or paste in the command prompt, terminal, console or Claude window, says Ctrl+C or Ctrl+V does not work, says they cannot select or highlight text, wants to "go back to Ctrl+C and Ctrl+V", or asks which terminal they are using - even if they never say "terminal". Pairs with beginner-steps (how to phrase the answer) and windows-gotchas.
---

# terminal-copy-paste

Born 10-19 from four wasted rounds. Max asked "its a command prompt how do I copy and paste". The answers went shortcut list, registry dump, live console mode, and only then plain click-by-click steps. Max: *"figure out how to actually do it before you just make something up"*, then *"explain how to copy like I don't already know how to do it"*.

Two lessons shaped this skill:
- **The registry is not the window.** `HKCU\Console` said QuickEdit on, but Claude Code sets the window's input mode to `0x208` when it starts (virtual-terminal input, no QuickEdit). So mouse dragging can stop selecting while Claude runs. Only the live probe shows this.
- **The person wants steps, not the investigation.** Run the probe quietly, then answer with the steps it prints (see **beginner-steps**). Mention a hex value only if they ask why.

## Steps

1. **Probe** (read-only, about 1 s):
   ```
   python ~/.claude/skills/terminal-copy-paste/probe_terminal.py          # plain verdict
   python ~/.claude/skills/terminal-copy-paste/probe_terminal.py --json   # raw facts
   ```
   It walks the process chain and reads the live mode of **claude.exe's** console. Claude's own tool shells sit in a hidden console of their own (it read `0x1f7`, which is wrong), so the probe skips them. It runs the attach step in a child process with piped output, because `FreeConsole()` in the printing process makes all its output vanish. That happened 10-19: a PowerShell probe printed nothing at all.
2. **Answer** with the verdict's lines as numbered steps. In the classic console while Claude runs: paste is Ctrl+V (when `CtrlKeyShortcutsDisabled=0`), and copy is title bar → Edit → Mark → drag → Enter.
3. **Offer the fix** when they want plain Ctrl+C / Ctrl+V:
   ```
   python ~/.claude/skills/terminal-copy-paste/setup_terminal.py           # dry run: DONE/TODO per step
   python ~/.claude/skills/terminal-copy-paste/setup_terminal.py --apply   # winget-installs Windows Terminal if missing, writes Desktop\Claude Code.lnk
   ```
   The shortcut runs `wt.exe -d <home> cmd /k <claude.exe>`. In Windows Terminal you drag to highlight, Ctrl+C copies the highlight (with nothing highlighted it still interrupts Claude), and Ctrl+V pastes. The default-terminal setting is deliberately left alone, so other console windows behave as before. Installing software changes the PC, so ask before `--apply` unless they already asked for the fix.
4. **Say what is untested.** You cannot press keys in their window, and opening the shortcut starts a second Claude session. Tell them which step to report back on if it fails.

## Facts this PC showed (10-19)
- Windows 10 22H2, classic conhost: `explorer.exe → cmd.exe → claude.exe`, no Windows Terminal until it was installed via winget 1.29 (Terminal 1.25.2733).
- `HKCU\Console`: QuickEdit=1, ForceV2=1, CtrlKeyShortcutsDisabled=0, InterceptCopyPaste unset (so Ctrl+Shift+C/V is off).
- `shutil.which("claude")` returns `claude.EXE` while the shortcut stores `claude.exe`, so compare paths case-blind (setup_terminal does).

Selftests: `probe_terminal.py --selftest` 8/8 (verdicts for planted facts plus a real probe), `setup_terminal.py --selftest` 5/5 (writes a shortcut in a temp folder and reads it back).
