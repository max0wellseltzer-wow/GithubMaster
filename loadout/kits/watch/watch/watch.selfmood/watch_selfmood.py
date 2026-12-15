"""Stop hook: a session that keeps apologizing or agreeing instead of changing approach is sent back once.

    Stop hook:  python -S -B .claude/hooks/watch_selfmood.py
    python watch_selfmood.py --selftest

watch.mood reads the owner's mood; this reads the session's own. The last 3 assistant replies in the transcript are
searched for apologies and caving ("I apologize", "sorry", "you're right", "my mistake", "good catch"). In 2 or more
of them: the session is told to stop apologizing and say what it will do differently, in one line. Silent when the
event says stop_hook_active (never blocks twice in a row) or the transcript cannot be read.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)]
if not (HERE / "hookkit.py").is_file() and HERE.parent.name != ".claude":      # beside decides; in GithubMaster the kit's folder, after the standard library
    sys.path += [str(p) for p in HERE.parents if p.name == "kits"][:1]
import hookkit as kit  # noqa: E402

CAVE = re.compile(r"\bI apologi[sz]e|\bsorry\b|you'?re (absolutely )?right|my (mistake|bad|apologies)|good catch", re.I)
LAST = 3


def replies(lines: list) -> list:
    """The text of each assistant message, in order (one message's text parts joined)."""
    out = []
    for line in lines:
        try:
            msg = json.loads(line).get("message") or {}
        except (ValueError, AttributeError):
            continue
        parts = msg.get("content") if msg.get("role") == "assistant" else None
        text = " ".join(str(p.get("text") or "") for p in parts if isinstance(p, dict) and p.get("type") == "text") \
            if isinstance(parts, list) else ""
        if text.strip():
            out.append(text)
    return out


def reply(ev: dict) -> dict | None:
    if ev.get("stop_hook_active"):
        return None
    try:
        lines = Path(str(ev.get("transcript_path"))).read_text(encoding="utf-8").splitlines()
    except OSError:
        return None
    caved = sum(bool(CAVE.search(t)) for t in replies(lines)[-LAST:])
    if caved >= 2:
        return kit.block(f"[watch.selfmood] {caved} of your last {LAST} replies apologize or agree. An apology "
                         "changes nothing. In one line: what you will do differently now. Then do it.")
    return None


def selftest() -> int:
    top, bad = kit.sandbox(), []
    say = lambda t: json.dumps({"message": {"role": "assistant", "content": [{"type": "text", "text": t}]}})  # noqa
    cases = {"two apologies": (["I apologize for that.", "Done.", "You're right, sorry."], True),
             "one apology": (["Good catch.", "Fixed.", "Tests ran."], False),
             "old apologies only": (["sorry", "sorry", "ok", "ok", "ok"], False),
             "two in last four, one in last three": (["sorry", "sorry", "ok", "ok"], False),
             "none": (["Done."], False)}
    for name, (texts, blocked) in cases.items():
        path = top / "t.jsonl"
        path.write_text("\n".join(map(say, texts)), encoding="utf-8")
        got = reply({"transcript_path": str(path)})
        bad += [f"{name}: blocked={got is not None}"] * ((got is not None) != blocked)
        bad += [f"{name}: blocked twice"] * (reply({"transcript_path": str(path), "stop_hook_active": True}) is not None)
    bad += ["no transcript spoke"] * (reply({}) is not None)
    inst = HERE / "install.py"                     # the installer: files it places, hook events it wires
    if inst.is_file():
        import json as js
        import subprocess
        probe = kit.sandbox()
        run = subprocess.run([sys.executable, "-B", str(inst), str(probe)], capture_output=True, text=True)
        have = {x.name for x in (probe / ".claude" / "hooks").glob("*.py")}
        bad += ["install.py failed: " + run.stderr[-200:]] * (run.returncode != 0)
        bad += [f"install.py did not place {n}" for n in ['watch_selfmood.py', 'hookkit.py'] if n not in have]
        try:
            wired = js.loads((probe / ".claude" / "settings.json").read_text(encoding="utf-8"))["hooks"]
        except (OSError, ValueError, KeyError):
            wired = {}
        bad += [f"install.py did not wire {e}" for e in ['Stop'] if "watch_selfmood.py" not in js.dumps(wired.get(e, []))]
        bad += ["install.py wired a hook into an on-demand piece"] * (not ['Stop'] and bool(wired))
    return kit.report("WATCH.SELFMOOD", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
