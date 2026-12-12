---
name: handoff
description: The handoff button. When Max types /handoff (or says "handoff", "make a handoff", "copy a handoff"), write a handoff note for this session to C:\Autotrade\brain\handoffs\, then clear the session, paste the note into the fresh one and send it. Not for resuming from a handoff.
---

# /handoff - write a handoff, clear, paste it into the fresh session and send it

1. Write the note to `C:\Autotrade\brain\handoffs\<YYYY-MM-DD>_<HHmm>_<first 8 chars of session id>.md`
   (local time), in the usual shape:
   - `# Handoff: <topic> (session <id8>)` then `Status: OPEN`
   - `## Max's asks this session` - numbered, each DONE / OPEN with evidence
   - `## Current state` - files, commits, what is uncommitted or unposted
   - `## Exact next step` - numbered commands a fresh session can run as-is
   - `## Only Max can do`
   Facts only from this session's files and commands. No secrets, nothing from C:\Users\Max\Private.
2. Record it for the desktop "Copy handoff" button, in the same turn. Never touch the clipboard (Max, 2026-10-30):
   `Set-Content -Encoding utf8 "$HOME\.claude\last_handoff.txt" '<path>'`
3. Last tool calls of the turn, after any commits. First leave the ask, so the max-buttons mod in this session, and no other, clears it
   when this reply ends and sends the note (Max wants all of it automatic, 2026-10-30). In Bash, with forward slashes in the path:
   `printf '%s %s %s' "$(($(date +%s)*1000))" '<id8>' '<path>' > ~/.claude/handoff_ask`
   Then start the fallback. It does nothing if the mod took the ask; if a tab's mod is too old, it acts as the button, and with several tabs open it types nothing and tells Max what to do:
   `powershell.exe -NoProfile -Command "Start-Process powershell -WindowStyle Hidden -ArgumentList '-NoProfile -ExecutionPolicy Bypass -File C:/Autotrade/brain/copy_handoff.ps1 -Delay 25 -AfterAsk'"`
4. Reply in one line: the path, and "clearing and sending it in a fresh chat when this reply ends; if several tabs are open and this tab has not restarted since 2026-11-01, you get a message instead".
