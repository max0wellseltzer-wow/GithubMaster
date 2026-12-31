"""A session can be given a time box: `timebox: <minutes>` starts it, and when it runs out Claude is told to wrap up.

    UserPromptSubmit and PostToolUse hook:  python -S -B .claude/hooks/timebox_minutes.py
    python timebox_minutes.py --selftest

`timebox: 30` starts a box for this session (start time and minutes, kept per session_id in the git folder as
timebox-minutes.json) and confirms it; `30m`, `1h`, `1.5h` and `1h30` are read too, and a box it cannot read says so.
`timebox: off` ends it. After that: within the box, every 5th prompt says the minutes left; once the time has passed,
the next tool call says so once, in the middle of a long turn too, and so does every prompt, with what to do (commit,
say what is done and what is open, stop). Silent in a session with no box.
"""

from __future__ import annotations

import re
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)]   # installed, then in GithubMaster
if not (HERE / "hookkit.py").is_file() and HERE.parent.name != ".claude":      # beside decides; in GithubMaster the kit's folder, after the standard library
    sys.path += [str(p) for p in HERE.parents if p.name == "kits"][:1]
import hookkit as kit  # noqa: E402

STATE = "timebox-minutes.json"
SET = re.compile(r"^\s*timebox:\s*(\S+(?:\s*(?:h|hours?|m|min|minutes?)\b)?(?:\s*\d+\s*(?:m|min|minutes?)\b)?)", re.I)
TIME = re.compile(r"(?:(\d+(?:\.\d+)?)\s*(?:h|hours?)\s*)?(?:(\d+)\s*(?:m|min|minutes?)?)?", re.I)
EVERY = 5      # prompts between "minutes left" notes


def minutes(text: str) -> int:
    """'90', '90m', '1h', '1.5h', '1h30' in minutes; 0 for anything else."""
    found = TIME.fullmatch(text.strip().rstrip(".,;"))
    return int(float(found[1] or 0) * 60) + int(found[2] or 0) if found else 0


def reply(ev: dict) -> dict | None:
    top, sid, said = kit.root(ev), str(ev.get("session_id") or "-"), kit.prompt(ev)
    boxes = kit.load(top, STATE)
    box, ask = boxes.get(sid), SET.match(said)
    if ev.get("hook_event_name") == "PostToolUse":
        if ev.get("agent_id") or not box or box.get("told") or box["minutes"] * 60 > time.time() - box["start"]:
            return None
        box["told"] = True
        kit.save(top, STATE, boxes)
        return up(box, "PostToolUse")
    if ask and ask.group(1).lower().rstrip(".,;") == "off":
        boxes.pop(sid, None)
        kit.save(top, STATE, boxes)
        return kit.context("UserPromptSubmit", "[timebox] Off.")
    if ask and not minutes(ask.group(1)):
        return kit.context("UserPromptSubmit", f"[timebox] Not started: {ask.group(1)[:20]!r} is no time. Tell the owner to write "
                           "`timebox: 45`, `timebox: 1h30` or `timebox: off`.")
    if ask:
        boxes[sid] = {"start": time.time(), "minutes": minutes(ask.group(1)), "prompts": 0}
        kit.save(top, STATE, boxes)
        return kit.context("UserPromptSubmit", f"[timebox] Started: {boxes[sid]['minutes']} minutes from now.")
    if not box:
        return None
    box["prompts"] += 1
    kit.save(top, STATE, boxes)
    left = box["minutes"] - (time.time() - box["start"]) / 60
    if left <= 0:
        return up(box, "UserPromptSubmit")
    if box["prompts"] % EVERY == 0:
        return kit.context("UserPromptSubmit", f"[timebox] {int(left) + 1} minutes left of {box['minutes']}.")
    return None


def up(box: dict, event: str) -> dict:
    over = int((time.time() - box["start"]) / 60 - box["minutes"])
    return kit.context(event, f"[timebox] {box['minutes']} minutes are up ({over} over). "
                       "Wrap up: commit what works, say what is done and what is open, and stop.")


def selftest() -> int:
    top = kit.sandbox()
    ask = lambda p, sid="s1": ((reply({"prompt": p, "cwd": str(top), "session_id": sid}) or {})
                               .get("hookSpecificOutput", {})).get("additionalContext", "")
    bad = ["spoke with no box"] * bool(ask("hello"))
    bad += ["start not confirmed"] * ("Started: 10" not in ask("timebox: 10"))
    bad += ["other session boxed"] * bool(ask("hello", "s2"))
    texts = [ask("work") for _ in range(5)]
    bad += ["every 5th did not say minutes left"] * ("left of 10" not in texts[4] or any(texts[:4]))
    boxes = kit.load(top, STATE)
    boxes["s1"]["start"] -= 13 * 60
    kit.save(top, STATE, boxes)
    over = ask("more")
    bad += ["time up not said"] * ("10 minutes are up (3 over)" not in over or "what is open" not in over)
    tool = lambda sid="s1", **more: reply({"hook_event_name": "PostToolUse", "tool_name": "Bash", "cwd": str(top), "session_id": sid, **more})
    bad += ["a helper heard it in place of the session"] * (tool(agent_id="a1") is not None)
    bad += ["a long turn did not hear that the time was up, or heard it twice"] * ("minutes are up" not in str(tool()) or tool() is not None)
    bad += ["a tool call in a session with no box spoke"] * (tool("s2") is not None)
    for text, want in (("1h", 60), ("90m", 90), ("1h30", 90), ("1.5h", 90), ("2 hours", 120), ("45 minutes of cleanup", 45), ("20, then stop", 20), ("30 fix it", 30)):
        got = ask(f"timebox: {text}", "s3")
        bad += [f"`timebox: {text}` gave {got!r}"] * (f"Started: {want} minutes" not in got)
    bad += ["a tool call inside the box spoke"] * (tool("s3") is not None)
    bad += ["a time that cannot be read was passed over in silence"] * ("Not started" not in ask("timebox: soon", "s4"))
    bad += ["off not confirmed"] * ("Off" not in ask("timebox: off"))
    bad += ["spoke after off"] * bool(ask("more"))
    inst = HERE / "install.py"                      # in GithubMaster only: an installed copy has no installer
    if inst.is_file():
        repo = kit.sandbox()
        done = subprocess.run([sys.executable, "-B", str(inst), str(repo)], capture_output=True, text=True)
        cfg = repo / ".claude" / "settings.json"
        bad += [f"install.py did not wire the hook: {(done.stdout + done.stderr)[-120:]}"] * (
            "timebox_minutes.py" not in (cfg.read_text(encoding="utf-8") if cfg.is_file() else "")
            or not (repo / ".claude" / "hooks" / "timebox_minutes.py").is_file())
    return kit.report("TIMEBOX MINUTES", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
