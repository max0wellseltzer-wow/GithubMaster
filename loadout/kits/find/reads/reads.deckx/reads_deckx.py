"""reads.deckx: a whole Read of a long file is advised `deck x outline FILE` first, once per file per session.

    PreToolUse hook (Read):  python -S -B .claude/hooks/reads_deckx.py --hook
    python reads_deckx.py --selftest

IDEAS.md #9 (2026-12-18): Deck's `x` commands are the cheap reader (`deck x outline` gives every def/heading with its
line, `deck x show FILE NAME` one body) but sessions still Read whole files. When a Read has no offset and no limit
and the file is over LINES lines (GHM_DECKX_LINES, default 300), this adds one line of advice naming both commands
with the file's line count. It never blocks: the Read runs (reads.outline is the piece that refuses; this is its
advice-only partner for repos that run Deck). Silent when `deck` is not on PATH, for a read with offset or limit,
a short, missing or binary file, an image/PDF/notebook, and for a file already advised in this session
(state in the git folder, last 20 sessions).
Cost every session: one hook run per Read (counts the file's lines); ~200 bytes per advised file.
Measured: not measured.
"""

from __future__ import annotations

import os
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p / "kits") for p in HERE.parents if p.name == "loadout"][:1]
import hookkit as kit  # noqa: E402

STATE, KEEP = "reads-deckx.json", 20
SKIP = {".png", ".jpg", ".jpeg", ".gif", ".webp", ".pdf", ".ipynb", ".bmp", ".ico"}


def lines() -> int:
    try:
        return max(1, int(os.environ.get("GHM_DECKX_LINES", "300")))
    except ValueError:
        return 300


def reply(ev: dict) -> dict | None:
    ask = ev.get("tool_input") or {}
    if ev.get("hook_event_name") != "PreToolUse" or ev.get("tool_name") != "Read":
        return None
    if ask.get("offset") or ask.get("limit") or not shutil.which("deck"):
        return None
    top = kit.root(ev)
    path = Path(str(ask.get("file_path") or ""))
    path = Path(os.path.realpath(path if path.is_absolute() else Path(ev.get("cwd") or top) / path))
    if path.suffix.lower() in SKIP:
        return None
    try:
        data = path.read_bytes()
    except OSError:
        return None
    count = data.count(b"\n") + (not data.endswith(b"\n") and bool(data))
    if b"\0" in data[:4096] or count <= lines():
        return None
    state = kit.load(top, STATE)
    who = f"{ev.get('session_id') or ''}|{ev.get('agent_id') or ''}"
    mine = state[who] = state.pop(who, [])
    for old in list(state)[:-KEEP]:
        del state[old]
    if str(path) in mine:
        return None
    mine.append(str(path))
    kit.save(top, STATE, state)
    name = os.path.relpath(path, top) if str(path).startswith(str(top)) else str(path)
    return kit.context("PreToolUse", f"[reads.deckx] {name} is {count:,} lines: `deck x outline {name}` lists its "
                       f"defs/headings with line numbers, `deck x show {name} NAME` prints one body; then Read a range "
                       "with offset/limit. This read still runs.")


def selftest() -> int:
    top, bad = kit.sandbox(), []
    real = shutil.which
    shutil.which = lambda n: "/bin/deck" if n == "deck" else real(n)
    try:
        (top / "big.py").write_text("x = 1\n" * 400, encoding="utf-8")
        (top / "small.py").write_text("x = 1\n" * 10, encoding="utf-8")
        (top / "bin.dat").write_bytes(b"\0" * 10 + b"\n" * 500)

        def say(name, session="s", **more):
            got = reply({"hook_event_name": "PreToolUse", "tool_name": "Read", "session_id": session, "cwd": str(top),
                         "tool_input": {"file_path": name, **more}})
            return (got or {}).get("hookSpecificOutput", {}).get("additionalContext", "")
        told = say("big.py")
        bad += [f"no advice on a whole read of a long file: {told!r}"] * ("deck x outline big.py" not in told)
        bad += ["line count missing"] * ("400 lines" not in told)
        bad += ["advised twice for one file in one session"] * bool(say("big.py"))
        bad += ["same file under another spelling advised again"] * bool(say(str(top / "x" / ".." / "big.py")))
        bad += ["another session not advised"] * (not say("big.py", session="t"))
        bad += ["advised on a read with offset"] * bool(say("big.py", session="u", offset=10))
        bad += ["advised on a read with limit"] * bool(say("big.py", session="v", limit=50))
        bad += ["advised on a short file"] * bool(say("small.py"))
        bad += ["advised on a binary file"] * bool(say("bin.dat"))
        bad += ["advised on a missing file"] * bool(say("gone.py"))
        bad += ["spoke on Grep"] * (reply({"hook_event_name": "PreToolUse", "tool_name": "Grep", "cwd": str(top),
                                           "tool_input": {"pattern": "x"}}) is not None)
        os.environ["GHM_DECKX_LINES"] = "5"
        bad += ["GHM_DECKX_LINES not honoured"] * (not say("small.py", session="w"))
        del os.environ["GHM_DECKX_LINES"]
        shutil.which = lambda n: None if n == "deck" else real(n)
        bad += ["advised without deck on PATH"] * bool(say("big.py", session="z"))
    finally:
        shutil.which = real
        os.environ.pop("GHM_DECKX_LINES", None)
    return kit.report("reads.deckx", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
