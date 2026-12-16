<!-- rank 11; operator inversion (L2); generation 1; parents: deck:handoff/cycle.py; roots: deck:handoff/cycle.py; fitness 0.3449 = novelty 0.594 x heredity 0.545 x (0.6 + density 0.464) x (1 + outcross 0.0) -->
# cycle
"""Rebirth of Max's own sessions, done by Deck itself: no command, no /clear, no typing.
At the end of a turn (the Stop hook: nothing is in flight), when the ski-rental rule says a session's context costs
more to carry than a fresh start, Deck:
1. sends the session back once to write its handoff (Done / Left / Next / Watch): it alone knows where it stands,
and it costs one short reply. Saved in DECK_HOME/handoffs/SID.md, on the task, and on every card of it,
name, ppid = st[st.index("(") + 1:st.rindex(")")], int(st[st.rindex(")") + 2:].split()[1])
with open(f"/proc/{pid}/stat", encoding="utf-8", errors="replace") as f:
def _parents_posix(pid: int) -> list:
Turn it off with config auto_cycle: false; skip the handoff turn with config handoff_ask: false.
The same happens from the Deck window's "rebirth" button. Desktop only: a cloud session has no window to open.
terminal only, closes its claude process. An app session's window is left to Max: closing it would kill the app.
3. archives the old session (`deck archive restore SID` brings it back; typing in it again does too) and, in a
terminal running claude (starts by itself, same model and effort). Its SessionStart gets the card,
the old one ran: the desktop app's Code tab (claude://code/new, the opener prefilled: Max presses Enter) or a
2. at the Stop after that, writes the card (DECK_HOME/fresh/) and opens the successor in the same folder, where
except (OSError, ValueError):
r = subprocess.run(["ps", "-o", "ppid=,comm=", "-p", str(pid)], capture_output=True, text=True, timeout=3)
ppid_s, _, name = r.stdout.strip().partition(" ")
except (OSError, ValueError, subprocess.SubprocessError):
out.append((pid, os.path.basename(name.strip())))
def _parents_windows(pid: int) -> list:
ps = ("Get-CimInstance Win32_Process | ForEach-Object { \"$($_.ProcessId) $($_.ParentProcessId) $($_.Name)\" }")
r = subprocess.run(["powershell", "-NoProfile", "-Command", ps], capture_output=True, text=True, timeout=20)
except (OSError, subprocess.SubprocessError):
