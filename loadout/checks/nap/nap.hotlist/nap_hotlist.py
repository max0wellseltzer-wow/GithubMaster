"""nap.hotlist: counts how many times each file was Read, so the files read every session can be listed.

    Stop hook:  python -S -B .claude/hooks/nap_hotlist.py --hook     adds the Read calls of the new turn to the counts
    python nap_hotlist.py --top 10     prints the ten most-read paths, "count path", most read first
    python nap_hotlist.py --selftest

Card 269, bred from sleep.index x idle-load-sweeper (pollination). The counts live in the git folder
(<git folder>/nap-reads.json, never tracked) with the number of transcript rows already counted, so a Stop
never counts a row twice. Silent: the Stop hook never answers the session. Only the Read tool is counted.
Cost every session: 0 bytes at start; one hook run a turn that reads only the rows added since the last Stop.
Measured: not measured.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p / "kits") for p in HERE.parents if p.name == "loadout"][:1]
import hookkit as kit  # noqa: E402

STATE = "nap-reads.json"


def reply(ev: dict) -> dict | None:
    if ev.get("hook_event_name") != "Stop":
        return None
    top = kit.root(ev)
    state = kit.load(top, STATE, {})
    seen = int(state.get("seen") or 0)
    counts = dict(state.get("counts") or {})
    rows = kit.transcript(ev)
    if len(rows) < seen:                           # a shorter transcript: a new session, count it afresh
        seen, counts = 0, {}
    for _, name, ask in kit.tool_uses(rows[seen:]):
        path = str(ask.get("file_path") or "") if isinstance(ask, dict) else ""
        if name == "Read" and path:
            counts[path] = counts.get(path, 0) + 1
    kit.save(top, STATE, {"seen": len(rows), "counts": counts})
    return None


def top_paths(counts: dict, n: int) -> list:
    return sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))[:n]


def selftest() -> int:
    top = kit.sandbox()
    bad = []
    rows = [{"message": {"role": "assistant", "content": [
        {"type": "tool_use", "name": "Read", "input": {"file_path": "a.py"}},
        {"type": "tool_use", "name": "Bash", "input": {"command": "ls"}}]}},
        {"message": {"role": "assistant", "content": [
            {"type": "tool_use", "name": "Read", "input": {"file_path": "a.py"}},
            {"type": "tool_use", "name": "Read", "input": {"file_path": "b.py"}}]}}]
    path = top / "session.jsonl"
    path.write_text("\n".join(json.dumps(r) for r in rows) + "\n", encoding="utf-8")
    ev = {"hook_event_name": "Stop", "cwd": str(top), "transcript_path": str(path)}
    reply(ev)
    got = kit.load(top, STATE, {}).get("counts") or {}
    bad += [f"counts were {got}"] * (got != {"a.py": 2, "b.py": 1})
    reply(ev)
    bad += ["a second Stop counted the same rows again"] * (kit.load(top, STATE, {}).get("counts") != got)
    silent = reply({"hook_event_name": "Stop", "cwd": str(top), "transcript_path": str(top / "none.jsonl")})
    bad += ["a Stop with no transcript was not silent"] * (silent is not None)
    bad += ["top order is wrong"] * (top_paths(got, 1) != [("a.py", 2)])
    return kit.report("nap.hotlist", bad)


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    if sys.argv[1:2] == ["--top"]:
        top = kit.root({})
        for count, path in top_paths(kit.load(top, STATE, {}).get("counts") or {}, int(sys.argv[2]) if sys.argv[2:] else 10):
            print(count, path)
        sys.exit(0)
    kit.run(reply)
