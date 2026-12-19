"""packet.scar: logs each failed shell command and its first error line; the next session is shown the last five.

Card 259, bred from packet.fix x drift-ledger-carry.

    PostToolUse hook (matcher Bash): python -S -B .claude/hooks/packet_scar.py --hook   logs a non-zero exit
    SessionStart hook:               python -S -B .claude/hooks/packet_scar.py --hook   prints the last five, if any
    python packet_scar.py --selftest

The exit code is read from tool_response as exit_code or exitCode, the same two names recipe.bash reads. When a
Bash payload carries neither, nothing is logged: the hook never guesses. The log is packet-scar.json in the git
folder, the newest 50 kept, never tracked. Why: a fresh session retries commands that already failed here. Grafted
from packet.fix (the repairs are recorded) and drift-ledger-carry (failures carried across sessions): the child
carries the commands that failed and why. Install: install.py <repo>.
Cost every session: about 400 bytes at start; one run per Bash call, a file write only on a failure.
Measured: not measured. Dies if the next sessions retry the same failures at the same rate.
"""

from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p) for p in HERE.parents if p.name == "kits"][:1]
import hookkit as kit  # noqa: E402

LOG, KEEP, SHOW = "packet-scar.json", 50, 5
WORDS = ("error", "fail", "not found", "denied", "no such", "cannot", "unknown")


def scar_exit_code(resp: dict) -> int | None:
    code = resp.get("exit_code", resp.get("exitCode"))
    return code if isinstance(code, int) else None


def first_error(resp: dict) -> str:
    """The first line that names a failure, else the first non-empty line of stderr or stdout; cut to 160 bytes."""
    lines = []
    for stream in ("stderr", "stdout"):
        lines += [x.strip() for x in str(resp.get(stream) or "").splitlines() if x.strip()]
    named = [x for x in lines if any(w in x.lower() for w in WORDS)]
    return (named or lines or [""])[0][:160]


def reply(ev: dict) -> dict | None:
    top = kit.root(ev)
    if ev.get("hook_event_name") == "PostToolUse":
        resp = ev.get("tool_response") if isinstance(ev.get("tool_response"), dict) else {}
        code = scar_exit_code(resp)
        if code in (None, 0):
            return None
        rows = kit.load(top, LOG, [])
        rows.append({"cmd": kit.command(ev)[:200], "code": code, "err": first_error(resp)})
        kit.save(top, LOG, rows[-KEEP:])
        return None
    rows = kit.load(top, LOG, [])[-SHOW:]
    if not rows:
        return None
    lines = [f"- `{r['cmd']}` exit {r['code']}: {r['err']}" for r in rows]
    return kit.context("SessionStart", "[packet.scar] commands that failed here, do not retry them unchanged:\n"
                       + "\n".join(lines))


def selftest() -> int:
    top = kit.sandbox()
    ev = lambda name, **kw: {"hook_event_name": name, "cwd": str(top), **kw}
    bad = []
    bad += ["spoke at a start with no log"] * (reply(ev("SessionStart")) is not None)
    reply(ev("PostToolUse", tool_input={"command": "true"}, tool_response={"exit_code": 0, "stdout": "ok"}))
    bad += ["logged an exit of 0"] * (kit.load(top, LOG, []) != [])
    reply(ev("PostToolUse", tool_input={"command": "make build"},
             tool_response={"exitCode": 2, "stderr": "warn: x\nmain.c: error: no rule", "stdout": ""}))
    rows = kit.load(top, LOG, [])
    bad += ["failure not logged"] * (len(rows) != 1 or rows[0]["cmd"] != "make build")
    bad += ["first error line wrong"] * (len(rows) == 1 and rows[0]["err"] != "main.c: error: no rule")
    said = reply(ev("SessionStart"))
    bad += ["start did not show the failure"] * (said is None or "make build" not in said["hookSpecificOutput"]["additionalContext"])
    bad += ["a Bash payload with no exit code was logged"] * (reply(ev("PostToolUse", tool_input={"command": "x"},
                                                                        tool_response={"stdout": "y"})) is not None
                                                             or len(kit.load(top, LOG, [])) != 1)
    return kit.report("PACKET SCAR", bad)


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    kit.run(reply)
