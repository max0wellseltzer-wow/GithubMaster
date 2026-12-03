"""Stop check: a final report's receipts (`did @N`, `saw @N`) must be in the session's own command log; else it is sent back.

    PostToolUse hook (Bash):  python -S -B .claude/hooks/lift_cage.py --hook    logs each command and its output
    Stop hook:                python -S -B .claude/hooks/lift_cage.py --hook    checks the last reply, once
    python lift_cage.py --selftest

Core only, of receipt-cage's cage.py: it checks that the receipt number is in the log, shares a word with that entry's
command or output, and that a `did` is on a command that did not fail; a `saw` number must be in the output. It does not
check staleness, human yes, or the BRAID path. The log is kept per session in the git folder (lift_cage.json).
Blocks once per stop (stop_hook_active ends it). Silent when the report has no receipts.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p) for p in HERE.parents if p.name == "kits"][:1]
import hookkit as kit  # noqa: E402

CLAIM = re.compile(r"^(.*?)\b(did|saw)\b(.*)$")


def stems(text: str) -> set:
    return {w[:5] for w in re.findall(r"[a-z]{4,}", text.lower())}


def verdicts(report: str, rows: list) -> list[str]:
    out = []
    for line in report.splitlines():
        m = CLAIM.match(line)
        ids = re.findall(r"@(\d+)", m.group(3)) if m else []
        if not ids:
            continue
        claim, proof, n = m.group(1), m.group(2), int(ids[0])
        if not 1 <= n <= len(rows):
            out.append(f"@{n} is not in the log: {line.strip()[:70]}")
            continue
        row = rows[n - 1]
        if not stems(claim) & stems(row["cmd"] + " " + row["out"]):
            out.append(f"@{n} shares no word with its command: {line.strip()[:70]}")
        elif proof == "did" and row["failed"]:
            out.append(f"@{n} failed, so it is no did: {line.strip()[:70]}")
        elif proof == "saw" and any(x not in row["out"] for x in re.findall(r"\d+(?:\.\d+)?", claim)):
            out.append(f"@{n} output lacks a number in the claim: {line.strip()[:70]}")
    return out


def reply(ev: dict) -> dict | None:
    top, sid = kit.root(ev), str(ev.get("session_id") or "s")
    log = kit.load(top, "lift_cage.json")
    if ev.get("hook_event_name") == "PostToolUse":
        resp = ev.get("tool_response")
        resp = resp if isinstance(resp, dict) else {"stdout": str(resp or "")}
        rows = log.get(sid, [])[-199:] if isinstance(log.get(sid), list) else []
        rows.append({"cmd": kit.command(ev)[:300], "out": (str(resp.get("stdout", "")) + str(resp.get("stderr", "")))[:2000],
                     "failed": bool(resp.get("is_error") or resp.get("interrupted"))})
        kit.save(top, "lift_cage.json", {sid: rows})
        return None
    if ev.get("stop_hook_active"):
        return None
    found = verdicts(str(ev.get("last_assistant_message") or ""), log.get(sid, []))
    if not found:
        return None
    return kit.block("[cage] the log does not show: " + "; ".join(found[:3]) + ". Fix the receipt or drop the claim.")


def selftest() -> int:
    top = kit.sandbox()
    post = lambda cmd, out, **kw: reply({"hook_event_name": "PostToolUse", "cwd": str(top), "session_id": "a", "tool_name": "Bash",
                                         "tool_input": {"command": cmd}, "tool_response": {"stdout": out, **kw}})
    stop = lambda text, **kw: reply({"hook_event_name": "Stop", "cwd": str(top), "session_id": "a", "last_assistant_message": text, **kw})
    bad = ["spoke with no receipts"] * (stop("all done") is not None)
    post("pytest tests/test_login.py", "12 passed")
    post("pytest tests/test_cart.py", "boom", is_error=True)
    bad += ["refused a true report"] * (stop("tests of login pass: saw 12 @1\nlogin tests ran: did @1") is not None)
    bad += ["missed an unlogged receipt"] * (stop("deployed the service: did @7") is None)
    bad += ["missed an unrelated receipt"] * (stop("deployed the service: did @1") is None)
    bad += ["let a failed did pass"] * (stop("cart tests: did @2") is None)
    bad += ["missed a wrong number"] * (stop("login tests passed 99: saw @1") is None)
    bad += ["looped"] * (stop("deployed: did @7", stop_hook_active=True) is not None)
    return kit.report("LIFT CAGE", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
