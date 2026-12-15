"""Records each shell command that succeeded in a session and prints them as a replayable bash script.

    PostToolUse hook (Bash):  python -S -B .claude/hooks/recipe_bash.py --hook
    python recipe_bash.py [session_id|last]      the script for a session (default: the newest)
    python recipe_bash.py --selftest

Failed or interrupted commands are not kept. The script has a cd line whenever the working folder changes, and
leaves out read-only commands (ls, cat, grep, git status, git log, git diff and the like). Kept in the git
folder (recipe-bash.json), the last 20 sessions.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)]
if not (HERE / "hookkit.py").is_file() and HERE.parent.name != ".claude":      # beside decides; in GithubMaster the kit's folder, after the standard library
    sys.path += [str(p) for p in HERE.parents if p.name == "kits"][:1]
import hookkit as kit  # noqa: E402

STATE = "recipe-bash.json"
SESSIONS = 20
QUIET = re.compile(r"^\s*(ls|cat|head|tail|grep|rg|pwd|echo|wc|find|stat|file|which|diff|git\s+(status|log|diff|show|branch))\b")


def worked(resp) -> bool:
    if not isinstance(resp, dict):
        return True
    code = resp.get("exit_code", resp.get("exitCode"))
    if resp.get("interrupted") or (code not in (None, 0)):
        return False
    return code == 0 or "error" not in str(resp.get("stderr") or "").lower()


def reply(ev: dict) -> dict | None:
    cmd = kit.command(ev)
    if not cmd.strip() or not worked(ev.get("tool_response")):
        return None
    top = kit.root(ev)
    data = kit.load(top, STATE)
    sid = str(ev.get("session_id") or "none")
    runs = data.get("runs", {})
    runs.setdefault(sid, []).append({"cmd": cmd, "cwd": str(ev.get("cwd") or "")})
    order = [s for s in data.get("order", []) if s != sid] + [sid]
    kit.save(top, STATE, {"order": order[-SESSIONS:], "runs": {s: runs[s] for s in order[-SESSIONS:]}})
    return None


def script(steps: list) -> str:
    out, where = ["#!/usr/bin/env bash", "set -e"], ""
    for step in steps:
        if QUIET.match(step["cmd"]) and ">" not in step["cmd"]:   # `echo x > f` writes: it stays
            continue
        if step["cwd"] and step["cwd"] != where:
            where = step["cwd"]
            out.append(f"cd {where!r}")
        out.append(step["cmd"].strip())
    return "\n".join(out)


def selftest() -> int:
    top = kit.sandbox()
    sub = top / "sub"
    sub.mkdir()
    ev = lambda cmd, resp, cwd=str(top): {"cwd": cwd, "session_id": "s1", "tool_input": {"command": cmd}, "tool_response": resp}
    reply(ev("make build", {"stdout": "ok"}))
    reply(ev("ls", {"stdout": "a"}))
    reply(ev("git status", {"exit_code": 0}))
    reply(ev("false", {"exit_code": 1}))
    reply(ev("sleep 9", {"interrupted": True}))
    reply(ev("bad", {"stderr": "Error: x"}))
    reply(ev("make test", {"exit_code": 0}, str(sub)))
    reply(ev("echo hi > out.txt", {"exit_code": 0}, str(sub)))
    data = kit.load(top, STATE)
    bad = ["wrong kept"] * ([s["cmd"] for s in data["runs"]["s1"]] != ["make build", "ls", "git status", "make test", "echo hi > out.txt"])
    got = script(data["runs"]["s1"]).splitlines()
    bad += ["script wrong"] * (got[2:] != [f"cd {str(top)!r}", "make build", f"cd {str(sub)!r}", "make test", "echo hi > out.txt"])
    reply({**ev("touch plain", "ok"), "session_id": "r1"})                     # a response that is not a dict still counts
    reply({**ev("touch none", {}), "tool_response": None, "session_id": "r2"})
    bad += ["a non-dict response was not kept"] * ([s["cmd"] for s in kit.load(top, STATE)["runs"].get("r1", [])] != ["touch plain"]
                                                   or [s["cmd"] for s in kit.load(top, STATE)["runs"].get("r2", [])] != ["touch none"])
    for n in range(SESSIONS + 2):
        reply({**ev(f"true {n}", {"exit_code": 0}), "session_id": f"n{n}"})
    bad += [f"the ring holds {len(kit.load(top, STATE)['order'])} sessions, not 20"] * (len(kit.load(top, STATE)["order"]) != 20)
    if (HERE / "install.py").is_file():     # the installer copies the hook and wires it (absent once installed)
        import subprocess
        repo = kit.sandbox()
        done = subprocess.run([sys.executable, "-B", str(HERE / "install.py"), str(repo)], capture_output=True, text=True)
        wired = repo / ".claude" / "settings.json"
        bad += ["install.py did not copy and wire recipe_bash.py"] * (
            done.returncode != 0 or not (repo / ".claude" / "hooks" / "recipe_bash.py").is_file()
            or "recipe_bash.py" not in (wired.read_text(encoding="utf-8") if wired.is_file() else ""))
    return kit.report("RECIPE BASH", bad)


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    elif "--hook" in sys.argv:
        kit.run(reply)
    else:
        data = kit.load(kit.root({}), STATE)
        want = sys.argv[1] if sys.argv[1:2] and sys.argv[1] != "last" else (data.get("order") or [""])[-1]
        print(script(data.get("runs", {}).get(want, [])) if want in data.get("runs", {}) else f"no recipe for session '{want}'")
