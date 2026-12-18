"""spend.subagent: Adds subagent result bytes to a total and prints a stop note at a limit.

    PostToolUse hook (Task|Read):  python -S -B .claude/hooks/spend_subagent.py --hook
    python spend_subagent.py --selftest

Each Task result's bytes are added to scratch/spend/sub.json {"bytes", "calls", "limit"}; limit defaults to 40000
bytes (edit the file to change it). At or over the limit the hook adds one line to that result's context: stop
launching subagents or ask for shorter results. Under the limit it is silent. Builds the core only: bytes of the
result as the hook sees it, not tokens, and no abort (the note only asks).
Why: card 126, bred from budget.count x budget.stop; neither parent sees what subagents return to the main thread.
Cost every session: 0 at start; one hook run per Task or Read call.
Measured: not measured. Dies if the main meter already includes the figure.
Carries the files-read byte total (a warning once at 40% of the window; install on Task|Read) from spend.reads (folded 2026-12-18).
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p) for p in HERE.parents if p.name == "kits"][:1]
import hookkit as kit  # noqa: E402

FILE = Path("scratch") / "spend" / "sub.json"
LIMIT = 40000


def reply(ev: dict) -> dict | None:
    if ev.get("hook_event_name") != "PostToolUse" or ev.get("tool_name") not in ("Task", "Read"):
        return None
    path = kit.root(ev) / FILE
    try:
        sub = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        sub = {}
    if ev.get("tool_name") == "Read":
        return reads(ev, path, sub)
    got = ev.get("tool_response")
    size = len((got if isinstance(got, str) else json.dumps(got)).encode("utf-8")) if got is not None else 0
    sub = {"limit": LIMIT, **sub, "bytes": int(sub.get("bytes", 0)) + size, "calls": int(sub.get("calls", 0)) + 1}
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(sub), encoding="utf-8")
    if sub["bytes"] >= sub["limit"]:
        return kit.context("PostToolUse", f"spend.subagent: subagents returned {sub['bytes']} bytes in "
                           f"{sub['calls']} calls (limit {sub['limit']}). Stop launching them or ask for shorter results.")
    return None


def reads(ev: dict, path: Path, sub: dict) -> dict | None:
    """A file read: its size on disk (else the response's bytes) joins sub['reads'] for this session; one line at 40% of
    the window (200000 tokens x 4 bytes; GHM_WINDOW_TOKENS overrides). Carried from spend.reads."""
    ask = ev.get("tool_input") or {}
    try:
        size = (kit.root(ev) / str(ask.get("file_path", ""))).stat().st_size
    except OSError:
        got = ev.get("tool_response")
        size = len((got if isinstance(got, str) else json.dumps(got)).encode("utf-8")) if got else 0
    seen = sub.get("reads") or {}
    if "bytes" not in seen or seen.get("sid") != ev.get("session_id"):
        seen = {"sid": ev.get("session_id"), "bytes": 0, "said": False}
    seen["bytes"] += size
    window = int(os.environ.get("GHM_WINDOW_TOKENS") or 200000) * 4
    speak = not seen["said"] and seen["bytes"] * 100 >= window * 40
    seen["said"] = seen["said"] or speak
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"limit": LIMIT, "bytes": 0, "calls": 0, **sub, "reads": seen}), encoding="utf-8")
    if speak:
        return kit.context("PostToolUse", f"spend.subagent: files read so far are {seen['bytes']} bytes, "
                           f"{seen['bytes'] * 100 // window}% of the window. Read less, or compact.")
    return None


def selftest() -> int:
    top = kit.sandbox()
    ev = lambda text, name="Task": {"hook_event_name": "PostToolUse", "cwd": str(top), "tool_name": name, "tool_response": text}
    bad = []
    bad += ["spoke under the limit"] * (reply(ev("a" * 1000)) is not None)
    bad += ["sum wrong"] * (json.loads((top / FILE).read_text())["bytes"] != 1000)
    (top / FILE).write_text(json.dumps({"bytes": 1000, "calls": 1, "limit": 3000}), encoding="utf-8")
    bad += ["spoke before the limit"] * (reply(ev("b" * 1500)) is not None)
    note = reply(ev("c" * 1000))
    bad += ["no stop note at the limit"] * (not note or "3500 bytes" not in json.dumps(note))
    sub = json.loads((top / FILE).read_text())
    bad += ["calls or bytes not summed"] * (sub["bytes"] != 3500 or sub["calls"] != 3)
    before = json.loads((top / FILE).read_text())
    bad += ["a Read changed the subagent bytes or calls, or spoke at 1%"] * (
        reply(ev("d" * 9000, "Read")) is not None or any(json.loads((top / FILE).read_text())[k] != before[k] for k in ("bytes", "calls")))
    # spend.reads folded in (2026-12-18): one counter file; files read count against 40% of the window, one warning a session
    os.environ["GHM_WINDOW_TOKENS"] = "1000"                  # window 4000 bytes, 40% = 1600
    for name, n in (("a.txt", 1000), ("b.txt", 700), ("c.txt", 500)):
        (top / name).write_text("x" * n, encoding="utf-8")
    rd = lambda f, tool="Read": {"hook_event_name": "PostToolUse", "cwd": str(top), "session_id": "s", "tool_name": tool,
                                 "tool_input": {"file_path": str(top / f)}}
    (top / FILE).unlink()
    bad += ["spoke at 25% of the window"] * (reply(rd("a.txt")) is not None)
    first = reply(rd("b.txt"))
    bad += ["no reads warning at 42%"] * (not first or "1700 bytes" not in json.dumps(first))
    bad += ["reads warned twice"] * (reply(rd("c.txt")) is not None)
    bad += ["reads total not kept in the same file"] * (json.loads((top / FILE).read_text()).get("reads", {}).get("bytes") != 2200)
    bad += ["a Grep was counted as a read"] * (reply(rd("a.txt", "Grep")) is not None or json.loads((top / FILE).read_text())["reads"]["bytes"] != 2200)
    return kit.report("spend.subagent", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
