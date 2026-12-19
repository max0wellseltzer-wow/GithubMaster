"""PreToolUse and PostToolUse hook: a shell command that took over 100 seconds here before is sent, the next time,
in the background or with a longer limit, so the 2-minute default does not cut it.

    PreToolUse and PostToolUse hook (Bash), PostToolUseFailure too:
        python -S -B .claude/hooks/slow_background.py
    python slow_background.py --selftest

Each shell command's time is measured, from its PreToolUse to its PostToolUse, under its kind: the program and
its first word that is not a flag (`git commit`, `npm test`, `python3 x.py`), any `cd ... &&` before it dropped.
The newest time per kind is kept in slow-background.json in the git folder. When a kind last took 100 seconds or
more and the command is sent with neither run_in_background nor a timeout of at least 1.5 times that, it is
refused once, with the time and the two ways to send it; sent again the same, it runs. A repo whose commit
gate runs a bench (as GithubMaster's does) is the case this was made for: `git commit` took over 2 minutes.
"""

from __future__ import annotations

import hashlib
import re
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)]
if not (HERE / "hookkit.py").is_file() and HERE.parent.name != ".claude":      # beside decides; in GithubMaster the kit's folder, after the standard library
    sys.path += [str(p / "kits") for p in HERE.parents if p.name == "loadout"][:1]
import hookkit as kit  # noqa: E402

STATE, SLOW, DEFAULT_MS = "slow-background.json", 100.0, 120000


def kind(command: str) -> str:
    line = re.split(r"\s*(?:&&|;)\s*", command.strip())
    line = [part for part in line if part and not re.match(r"cd\s", part)] or [""]
    words = line[0].split()
    rest = [w for w in words[1:] if not w.startswith("-")]
    return " ".join(words[:1] + rest[:1])


def reply(ev: dict, now: float | None = None) -> dict | None:
    now, top = now or time.time(), kit.root(ev)
    command, name = kit.command(ev), str(ev.get("hook_event_name") or "")
    if not command:
        return None
    state = kit.load(top, STATE)
    times, started, refused = state.setdefault("took", {}), state.setdefault("started", {}), state.setdefault("refused", [])
    key, use = kind(command), str(ev.get("tool_use_id") or "")
    if name in ("PostToolUse", "PostToolUseFailure"):
        begun = started.pop(use, None)
        if begun:
            times[key] = round(now - begun, 1)
            kit.save(top, STATE, state)
        return None
    if name != "PreToolUse":
        return None
    ask = ev.get("tool_input") or {}
    started[use] = now
    state["started"] = dict(list(started.items())[-50:])
    took, sign = float(times.get(key) or 0), hashlib.sha1(command.encode("utf-8")).hexdigest()[:12]
    limit = float(ask.get("timeout") or DEFAULT_MS) / 1000
    if took < SLOW or ask.get("run_in_background") or limit >= 1.5 * took or sign in refused:
        kit.save(top, STATE, state)
        return None
    state["refused"] = (refused + [sign])[-50:]
    started.pop(use, None)
    kit.save(top, STATE, state)
    return kit.deny(f"[slow.background] `{key}` took {int(took)} seconds here last time; a limit of {int(limit)} "
                    "seconds would cut it. Send it again with run_in_background: true (then wait for its notice), or "
                    f"with timeout: {min(600000, int(took * 2000))}. Sent again unchanged, it runs.")


def selftest() -> int:
    top, bad = kit.sandbox(), []
    ev = lambda name, cmd, use, **ask: {"hook_event_name": name, "cwd": str(top), "tool_use_id": use,  # noqa: E731
                                        "tool_input": {"command": cmd, **ask}}
    for cmd, want in (("cd a && git commit -q -F m.txt", "git commit"), ("python3 -B x.py --selftest", "python3 x.py"),
                      ("npm test", "npm test"), ("ls", "ls")):
        bad += [f"kind({cmd!r}) = {kind(cmd)!r}"] * (kind(cmd) != want)
    t = 1_800_000_000.0
    bad += ["refused before any time was known"] * (reply(ev("PreToolUse", "git commit -m a", "1"), t) is not None)
    reply(ev("PostToolUse", "git commit -m a", "1"), t + 130)
    got = reply(ev("PreToolUse", "git commit -m b", "2"), t + 200)
    bad += ["slow kind not refused"] * ("[slow.background]" not in str(got))
    bad += ["refused twice"] * (reply(ev("PreToolUse", "git commit -m b", "3"), t + 210) is not None)
    bad += ["refused in the background"] * (reply(ev("PreToolUse", "git commit -m c", "4", run_in_background=True),
                                                  t + 220) is not None)
    bad += ["refused with a long timeout"] * (reply(ev("PreToolUse", "git commit -m d", "5", timeout=600000),
                                                    t + 230) is not None)
    bad += ["a fast kind refused"] * (reply(ev("PreToolUse", "git status", "6"), t + 240) is not None)
    reply(ev("PreToolUse", "npm test", "7"), t + 300)
    reply(ev("PostToolUseFailure", "npm test", "7"), t + 450)
    bad += ["a failed slow run not learned"] * (reply(ev("PreToolUse", "npm test", "8"), t + 500) is None)
    reply(ev("PreToolUse", "make all", "m1"), t + 600)
    reply(ev("PostToolUse", "make all", "m1"), t + 730.04)
    bad += ["the time was not kept to a tenth of a second"] * (kit.load(top, STATE).get("took", {}).get("make all") != 130.0)
    for n in range(60):
        reply(ev("PreToolUse", "ls", f"u{n}"), t + 800 + n)
    bad += ["the unfinished starts were not cut to the last 50"] * (len(kit.load(top, STATE).get("started", {})) != 50)
    inst = HERE / "install.py"                      # in GithubMaster only: an installed copy has no installer
    if inst.is_file():
        repo = kit.sandbox()
        done = subprocess.run([sys.executable, "-B", str(inst), str(repo)], capture_output=True, text=True)
        cfg = repo / ".claude" / "settings.json"
        bad += [f"install.py did not wire the hook: {(done.stdout + done.stderr)[-120:]}"] * (
            "slow_background.py" not in (cfg.read_text(encoding="utf-8") if cfg.is_file() else "")
            or not (repo / ".claude" / "hooks" / "slow_background.py").is_file())
    return kit.report("SLOW.BACKGROUND", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
