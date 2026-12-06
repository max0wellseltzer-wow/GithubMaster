"""proof.fatigue: the 5th read of one receipt says "re-run before citing". Card 113 (metallurgist x ledger.warm).

    PreToolUse (Read) hook:  python -S -B .claude/hooks/proof_fatigue.py --hook
    python proof_fatigue.py --selftest

A receipt is a file whose path has "receipt" in it. Each Read of one bumps a counter kept by path in the git folder
(never tracked). The counter starts again when the receipt file's modified time changes (a fresh run). On the 5th
read, and every 5th after, it adds one line to what the session reads; every other Read and every other file: silent.
"""

from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p) for p in HERE.parents if p.name == "kits"][:1]
import hookkit as kit  # noqa: E402

EVERY = 5
STATE = "proof-fatigue.json"


def reply(ev: dict) -> dict | None:
    if ev.get("hook_event_name") != "PreToolUse" or ev.get("tool_name") != "Read":
        return None
    ask = ev.get("tool_input") or {}
    path = str(ask.get("file_path") or "") if isinstance(ask, dict) else ""
    if "receipt" not in path.lower():
        return None
    top = kit.root(ev)
    try:
        stamp = Path(path).stat().st_mtime_ns
    except OSError:
        return None
    seen = kit.load(top, STATE)
    now = seen.get(path) or {}
    n = (now.get("n", 0) + 1) if now.get("mtime") == stamp else 1
    seen[path] = {"mtime": stamp, "n": n}
    kit.save(top, STATE, seen)
    if n % EVERY:
        return None
    return kit.context("PreToolUse", f"[fatigue] {Path(path).name} reused {n} times without a fresh run: re-run before citing.")


def selftest() -> int:
    top = kit.sandbox()
    rec = top / "receipt-1.json"
    rec.write_text("{}", encoding="utf-8")
    ev = lambda p, tool="Read": {"hook_event_name": "PreToolUse", "cwd": str(top), "tool_name": tool,
                                 "tool_input": {"file_path": str(p)}}
    got = [reply(ev(rec)) for _ in range(5)]
    bad = []
    bad += ["spoke before the 5th read"] * any(got[:4])
    bad += ["silent on the 5th read"] * (not got[4] or "re-run before citing" not in str(got[4]))
    bad += ["spoke on a plain file"] * any(reply(ev(top / "README.md")) for _ in range(6))
    bad += ["spoke on a write"] * any(reply(ev(rec, "Write")) for _ in range(6))
    rec.write_text('{"fresh": 1}', encoding="utf-8")
    bad += ["a fresh receipt kept its count"] * any(reply(ev(rec)) for _ in range(4))
    bad += ["no second line at the 10th"] * (not any(reply(ev(rec)) for _ in range(5)))
    return kit.report("PROOF FATIGUE", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
