"""dawn.age: tells the session how old the newest handoff is, and drops a stale handoff's body.

    SessionStart hook:  python -S -B .claude/hooks/dawn_age.py --hook     startup|resume: the handoff or its age
    python dawn_age.py --selftest

Card 273, bred from sleep.handoff x graveyard-open-item-idle-days (crossover: the handoff text plus its age).
The handoff is the newest *.md in GHM_HANDOFF_DIR (a relative value is read from the checkout) or else in
docs/80-sessions/handoffs. A handoff 7 days old or less is passed on byte for byte, with no line added. Older
than that, the body is left out and only "handoff N days old" is passed on. No handoff folder or no .md: silent.
Cost every session: at most 40 bytes at start, and less than the handoff itself when it is stale.
Measured: not measured.
"""

from __future__ import annotations

import os
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p) for p in HERE.parents if p.name == "kits"][:1]
import hookkit as kit  # noqa: E402

STALE_DAYS = 7


def handoff_dir(top: Path) -> Path:
    named = os.environ.get("GHM_HANDOFF_DIR", "")
    if not named:
        return top / "docs" / "80-sessions" / "handoffs"
    return Path(named) if Path(named).is_absolute() else top / named


def newest(folder: Path):
    try:
        found = [p for p in folder.glob("*.md") if p.is_file()]
    except OSError:
        return None
    return max(found, key=lambda p: p.stat().st_mtime) if found else None


def days_old(path: Path, now: float) -> int:
    return max(0, int((now - path.stat().st_mtime) // 86400))


def line_for(path: Path, now: float) -> str | None:
    """What the session is told about the newest handoff, or None to stay silent."""
    age = days_old(path, now)
    if age <= STALE_DAYS:
        return path.read_text(encoding="utf-8", errors="replace")
    return f"handoff {age} day{'s' if age != 1 else ''} old"


def reply(ev: dict) -> dict | None:
    if ev.get("hook_event_name") != "SessionStart":
        return None
    path = newest(handoff_dir(kit.root(ev)))
    if path is None:
        return None
    text = line_for(path, time.time())
    return kit.context("SessionStart", text) if text else None


def selftest() -> int:
    os.environ.pop("GHM_HANDOFF_DIR", None)   # the machine's own folder is not the sandbox's
    import tempfile
    bad, top = [], Path(tempfile.mkdtemp())
    now = time.time()
    silent = reply({"hook_event_name": "SessionStart", "cwd": str(top)})
    bad += ["spoke with no handoff folder"] * (silent is not None)
    folder = top / "docs" / "80-sessions" / "handoffs"
    folder.mkdir(parents=True)
    body = "# Handoff\n\nGoal: finish the card.\n"
    fresh = folder / "fresh_handoff.md"
    fresh.write_text(body, encoding="utf-8")
    os.utime(fresh, (now - 3 * 86400, now - 3 * 86400))
    bad += ["a 3-day handoff was not passed on byte for byte"] * (line_for(fresh, now) != body)
    old = folder / "old_handoff.md"
    old.write_text(body, encoding="utf-8")
    os.utime(old, (now - 10 * 86400, now - 10 * 86400))
    bad += [f"a 10-day handoff said {line_for(old, now)!r}"] * (line_for(old, now) != "handoff 10 days old")
    got = reply({"hook_event_name": "SessionStart", "cwd": str(top)})
    bad += ["the newest handoff was not chosen"] * (got is None or got["hookSpecificOutput"]["additionalContext"] != body)
    return kit.report("dawn.age", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
