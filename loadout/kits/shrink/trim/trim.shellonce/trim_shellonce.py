"""trim.shellonce: Replaces a file read again through the shell, unchanged, with one line.

    PostToolUse (Bash|PowerShell) hook:  python -S -B .claude/hooks/trim_shellonce.py --hook    the repeat read becomes one line
    SessionStart (compact|clear) hook:   same command                                           forgets what was read
    python trim_shellonce.py --selftest

Why: card 031. reads.once collapses a re-read through the Read tool; a model that never calls Read (F1: sonnet reads
with `sed -n`) gets nothing from it. This one watches Bash and PowerShell: a command that is a plain read (cat, head,
tail, sed, type, Get-Content: no pipe, no redirect, exactly one existing file named) whose stdout is a stretch of
that file's text as it is NOW, and whose SHA-256 (card 023's chunks.sha) was already returned earlier in this
session for the same file, is replaced by one line saying so. Same bytes as before and still equal to the file's
text means the file is unchanged there; an edit gives other bytes, which pass untouched, as do outputs under 300
bytes (a line would not be shorter), any other command, and any tool but Bash and PowerShell. A compaction or /clear
takes the text out of the context, so SessionStart (compact, clear) forgets. State: .git/ghm-shellonce.json, never
tracked, per session id. Cost every session: one hook run a shell call. Measured: not measured. The card's gate
stands: F2 says reads.once COSTS on opus, so a leave-one-out arm with --rent comes before any preset; if it says
COSTS this piece dies. Standard library; index.chunks' chunks.py and chunk_store.py are copied beside it.
"""

from __future__ import annotations

import shlex
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
LOADOUT = next((p for p in HERE.parents if p.name == "loadout"), None)
if LOADOUT:
    sys.path.append(str(LOADOUT))
    import settings_merge
sys.path[:0] = [str(HERE)] + [str(p) for p in HERE.parents if p.name == "kits"][:1] + (
    [str(settings_merge.find_piece("index.chunks"))] if LOADOUT else [])
import chunks  # noqa: E402
import hookkit as kit  # noqa: E402

STATE, MIN, KEEP = "ghm-shellonce.json", 300, 300
READERS = {"cat", "head", "tail", "sed", "type", "Get-Content", "gc"}


def file_read(top: Path, cmd: str) -> Path | None:
    """The one file a plain read command reads, else None."""
    try:
        parts = shlex.split(cmd)
    except ValueError:
        return None
    if not parts or parts[0] not in READERS or any(c in cmd for c in "|;&<>`$("):
        return None
    named = [top / a for a in parts[1:] if not a.startswith("-") and (top / a).is_file()]
    return named[0] if len(named) == 1 else None


def reply(ev: dict) -> dict | None:
    top = kit.root(ev)
    if ev.get("hook_event_name") == "SessionStart":
        kit.save(top, STATE, {})
        return None
    resp = ev.get("tool_response")
    out = resp.get("stdout") if isinstance(resp, dict) else None
    if ev.get("tool_name") not in ("Bash", "PowerShell") or not isinstance(out, str) or len(out.encode("utf-8")) < MIN:
        return None
    path = file_read(top, kit.command(ev))
    if not path:
        return None
    now = path.read_bytes().decode("utf-8", "replace").replace("\r\n", "\n")
    if out.replace("\r\n", "\n").strip() not in now:
        return None
    key = path.as_posix() + " " + chunks.sha(out.encode("utf-8"))
    state = kit.load(top, STATE)
    if state.get("session") != ev.get("session_id"):
        state = {"session": ev.get("session_id"), "seen": []}
    if key in state["seen"]:
        return kit.replace(resp, f"[shellonce] {path.name}: these {out.count(chr(10)) + 1} lines were read above and the "
                                 "file is unchanged; read another range to see more, or Read it after an edit.")
    state["seen"] = (state["seen"] + [key])[-KEEP:]
    kit.save(top, STATE, state)
    return None


def selftest() -> int:
    top = kit.sandbox()
    (top / "big.txt").write_text("".join(f"line {n}: some content of the file\n" for n in range(80)), encoding="utf-8")
    bash = lambda cmd, out, sid="s1": {"hook_event_name": "PostToolUse", "tool_name": "Bash", "cwd": str(top), "session_id": sid,  # noqa: E731
                                       "tool_input": {"command": cmd}, "tool_response": {"stdout": out, "stderr": ""}}
    lines = (top / "big.txt").read_text(encoding="utf-8").splitlines(keepends=True)
    a, b = "".join(lines[:30]), "".join(lines[30:60])
    bad = ["first read was touched"] * (reply(bash("sed -n '1,30p' big.txt", a)) is not None)
    said = reply(bash("sed -n '1,30p' big.txt", a))
    bad += ["repeat read not one line"] * (not said or "[shellonce]" not in said["hookSpecificOutput"]["updatedToolOutput"]["stdout"])
    bad += ["another range was collapsed"] * (reply(bash("sed -n '31,60p' big.txt", b)) is not None)
    bad += ["a piped command was collapsed"] * (reply(bash("cat big.txt | head -30", a)) is not None)
    bad += ["a short output was collapsed"] * (reply(bash("cat big.txt", "x\n")) is not None)
    bad += ["another session was told it had read it"] * (reply(bash("sed -n '1,30p' big.txt", a, "s2")) is not None)
    (top / "big.txt").write_text(a.replace("line 3:", "line 3 EDITED:") + "".join(lines[30:]), encoding="utf-8")
    edited = (top / "big.txt").read_text(encoding="utf-8").splitlines(keepends=True)
    bad += ["an edited stretch was collapsed"] * (reply(bash("sed -n '1,30p' big.txt", "".join(edited[:30]))) is not None)
    bad += ["output that is not the file was collapsed"] * (reply(bash("cat big.txt", "something else " * 40)) is not None)
    reply(bash("sed -n '31,60p' big.txt", b, "s9"))
    reply({"hook_event_name": "SessionStart", "cwd": str(top), "session_id": "s9", "source": "compact"})
    bad += ["compaction did not forget"] * (reply(bash("sed -n '31,60p' big.txt", b, "s9")) is not None)
    return kit.report("TRIM SHELLONCE", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
