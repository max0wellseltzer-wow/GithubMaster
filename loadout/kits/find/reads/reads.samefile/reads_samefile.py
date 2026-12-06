"""reads.samefile: says when a Read names a file already read in this session under another spelling.

    PreToolUse (Read) hook:  python -S -B .claude/hooks/reads_samefile.py --hook
    python reads_samefile.py --selftest

Card 234, bred from reads.once x trim.paths (conjugation). reads.once keys a repeat on the path text, so './a', 'a/../a'
and a symlink to 'a' all look like new files. This resolves each Read with os.path.realpath and keeps, per session, the
first spelling seen for each real path (git folder, reads-samefile.json). A Read of the same real path under a different
spelling gets one line of context naming the earlier spelling. Same spelling, or a different real path: silent.
Builds the core only: front end over reads.once. It does not keep reads.once's table of bytes; it only names the alias.
Cost every session: one hook run per Read, nothing read at start.
Measured: not measured.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p) for p in HERE.parents if p.name == "kits"][:1]
import hookkit as kit  # noqa: E402

STATE = "reads-samefile.json"


def reply(ev: dict) -> dict | None:
    ask = ev.get("tool_input") or {}
    raw = str((ask if isinstance(ask, dict) else {}).get("file_path") or "")
    if ev.get("tool_name") != "Read" or not raw:
        return None
    real, top = os.path.realpath(raw), kit.root(ev)
    session = str(ev.get("session_id") or "none")
    seen = kit.load(top, STATE).get(session, {})
    first = seen.get(real)
    if first is None:
        seen[real] = raw
        kit.save(top, STATE, {session: seen})
        return None
    if first == raw:
        return None
    return kit.context("PreToolUse", f"[reads.samefile] {raw} is the same file as {first}, read earlier this session.")


def selftest() -> int:
    top = kit.sandbox()
    (top / "a.txt").write_text("alpha\n", encoding="utf-8")
    (top / "b.txt").write_text("beta\n", encoding="utf-8")
    os.symlink(top / "a.txt", top / "link.txt")
    ev = lambda path, session="s1": {"cwd": str(top), "session_id": session, "tool_name": "Read",
                                     "tool_input": {"file_path": path}}
    bad = ["the first read spoke"] * (reply(ev(str(top / "a.txt"))) is not None)
    bad += ["a ./ spelling was not called the same file"] * (reply(ev(f"{top}/./a.txt")) is None)
    bad += ["a symlink was not called the same file"] * (reply(ev(str(top / "link.txt"))) is None)
    bad += ["a different file was called the same"] * (reply(ev(str(top / "b.txt"))) is not None)
    bad += ["the same spelling spoke"] * (reply(ev(str(top / "b.txt"))) is not None)
    bad += ["another session saw the read"] * (reply(ev(f"{top}/./a.txt", "s2")) is not None)
    return kit.report("READS SAMEFILE", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
