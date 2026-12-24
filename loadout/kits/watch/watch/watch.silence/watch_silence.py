"""PostToolUse hook: a session that has said nothing to the owner for 5 minutes is told to say, in one line,
what it is doing.

    PostToolUse hook:  python -S -B .claude/hooks/watch_silence.py
    python watch_silence.py --selftest

watch.mood's neighbour: that one hears the owner, this one keeps the owner hearing the session. The last 512 KB
of the transcript is read for the newest timestamp of the owner's words or of the session's text; when that is
over 5 minutes ago (GHM_SILENCE_MINUTES to change it), and no nudge was given since, the session gets one line
of context. One nudge per silence: the next comes only after 5 more silent minutes. State: watch-silence.json
in the git folder. Silent when the transcript cannot be read.
"""

from __future__ import annotations

import json
import os
import sys
import time
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)]
if not (HERE / "hookkit.py").is_file() and HERE.parent.name != ".claude":      # beside decides; in GithubMaster the kit's folder, after the standard library
    sys.path += [str(p / "kits") for p in HERE.parents if p.name == "loadout"][:1]
import hookkit as kit  # noqa: E402

TAIL, STATE = 512 * 1024, "watch-silence.json"


def stamp(text: str) -> float:
    try:
        return datetime.fromisoformat(text.replace("Z", "+00:00")).timestamp()
    except (ValueError, AttributeError):
        return 0.0


def last_spoken(path: Path) -> float:
    """The newest time the owner wrote or the session said text, from the transcript's tail; 0 when none."""
    with open(path, "rb") as f:
        f.seek(max(0, f.seek(0, 2) - TAIL))
        lines = f.read().decode("utf-8", "replace").splitlines()
    for line in reversed(lines):
        try:
            entry = json.loads(line)
        except ValueError:
            continue
        msg = entry.get("message") or {} if isinstance(entry, dict) else {}
        content = msg.get("content")
        spoke = (msg.get("role") == "assistant" and isinstance(content, list)
                 and any(isinstance(p, dict) and p.get("type") == "text" and str(p.get("text") or "").strip()
                         for p in content))
        spoke = spoke or (msg.get("role") == "user" and isinstance(content, str) and not entry.get("isMeta")
                          and not entry.get("isCompactSummary"))
        spoke = spoke or (entry.get("attachment") or {}).get("type") == "queued_command"
        if spoke and stamp(str(entry.get("timestamp"))):
            return stamp(str(entry["timestamp"]))
    return 0.0


def reply(ev: dict, now: float | None = None) -> dict | None:
    try:
        spoken = last_spoken(Path(str(ev.get("transcript_path"))))
    except OSError:
        return None
    if not spoken:
        return None
    now, limit = now or time.time(), 60 * float(os.environ.get("GHM_SILENCE_MINUTES") or 5)
    top = kit.root(ev)
    state = kit.load(top, STATE)
    nudged = float(state.get(str(ev.get("session_id")), 0))
    if now - max(spoken, nudged) < limit:
        return None
    state[str(ev.get("session_id"))] = now
    kit.save(top, STATE, dict(list(state.items())[-20:]))
    return kit.context("PostToolUse", f"[watch.silence] Nothing said to the owner for {int((now - spoken) // 60)} "
                                      "minutes. Before the next tool: one plain line on what you are doing and what "
                                      "is left, then go on.")


def selftest() -> int:
    top, bad = kit.sandbox(), []
    path = top / "t.jsonl"
    t0 = 1_800_000_000.0
    iso = lambda t: datetime.fromtimestamp(t).astimezone().isoformat()  # noqa: E731
    says = lambda t: json.dumps({"timestamp": iso(t), "message": {"role": "assistant",  # noqa: E731
                                                                  "content": [{"type": "text", "text": "hi"}]}})
    tool = lambda t: json.dumps({"timestamp": iso(t), "message": {"role": "assistant",  # noqa: E731
                                                                  "content": [{"type": "tool_use"}]}})
    path.write_text("\n".join([says(t0), tool(t0 + 100), tool(t0 + 400)]), encoding="utf-8")
    ev = {"transcript_path": str(path), "cwd": str(top), "session_id": "s"}
    bad += ["spoke before 5 minutes"] * (reply(ev, t0 + 200) is not None)
    got = reply(ev, t0 + 400)
    bad += ["no nudge after 6 minutes"] * ("[watch.silence]" not in str(got))
    bad += ["nudged twice in a row"] * (reply(ev, t0 + 460) is not None)
    bad += ["no second nudge after 5 more minutes"] * (reply(ev, t0 + 720) is None)
    path.write_text("\n".join([says(t0), tool(t0 + 100), says(t0 + 700)]), encoding="utf-8")
    bad += ["nudged right after the session spoke"] * (reply({**ev, "session_id": "t"}, t0 + 760) is not None)
    summed = json.dumps({"timestamp": iso(t0 + 390), "isCompactSummary": True, "message": {"role": "user", "content": "Summary"}})
    path.write_text("\n".join([says(t0), tool(t0 + 100), summed]), encoding="utf-8")
    bad += ["a compaction summary counted as the owner writing"] * (reply({**ev, "session_id": "u"}, t0 + 400) is None)
    bad += ["no transcript spoke"] * (reply({"cwd": str(top)}) is not None)
    inst = HERE / "install.py"                     # the installer: files it places, hook events it wires
    if inst.is_file():
        import json as js
        import subprocess
        probe = kit.sandbox()
        run = subprocess.run([sys.executable, "-B", str(inst), str(probe)], capture_output=True, text=True)
        have = {x.name for x in (probe / ".claude" / "hooks").glob("*.py")}
        bad += ["install.py failed: " + run.stderr[-200:]] * (run.returncode != 0)
        bad += [f"install.py did not place {n}" for n in ['watch_silence.py', 'hookkit.py'] if n not in have]
        try:
            wired = js.loads((probe / ".claude" / "settings.json").read_text(encoding="utf-8"))["hooks"]
        except (OSError, ValueError, KeyError):
            wired = {}
        bad += [f"install.py did not wire {e}" for e in ['PostToolUse'] if "watch_silence.py" not in js.dumps(wired.get(e, []))]
        bad += ["install.py wired a hook into an on-demand piece"] * (not ['PostToolUse'] and bool(wired))
    return kit.report("WATCH.SILENCE", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
