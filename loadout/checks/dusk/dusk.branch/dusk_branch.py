"""dusk.branch: did the repo move while the session slept? Says so at the next start, with commit count and age.

Card 263, bred from sleep.handoff x graveyard-open-item-idle-days (mediant: the handoff says what, the idle-days
skill says how long; the child says which branch and commit the session ended on, and how long ago).

    SessionEnd hook:    python -S -B .claude/hooks/dusk_branch.py --hook    writes scratch/dusk/head.txt: branch, sha, time
    SessionStart hook:  python -S -B .claude/hooks/dusk_branch.py --hook    one line only if the branch or HEAD differs
    python dusk_branch.py --selftest

The commit count is git rev-list --count OLD..NEW; when OLD is not in this history (a rewrite) it says "?". The
file lives in the git folder, never tracked. An unmoved repo gives no output.
Cost every session: 0 when unchanged; about 100 bytes when moved.
Measured: not measured. Dies if commits by others are missed in 1 of 20 moved trials.
"""

from __future__ import annotations

import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p / "kits") for p in HERE.parents if p.name == "loadout"][:1]
import hookkit as kit  # noqa: E402


def head_where(top: Path) -> Path:
    return kit.home(top) / "scratch" / "dusk" / "head.txt"


def head_now(top: Path) -> tuple:
    """(branch, sha) of this checkout; ("", "") when git gives none."""
    return (kit.git(top, "rev-parse", "--abbrev-ref", "HEAD").strip(), kit.git(top, "rev-parse", "HEAD").strip())


def reply(ev: dict) -> dict | None:
    top = kit.root(ev)
    where = head_where(top)
    if ev.get("hook_event_name") == "SessionEnd":
        branch, sha = head_now(top)
        if sha:
            where.parent.mkdir(parents=True, exist_ok=True)
            where.write_text(f"{branch}\t{sha}\t{int(time.time())}\n", encoding="utf-8")
        return None
    try:
        branch, sha, when = where.read_text(encoding="utf-8").split()[:3]
    except (OSError, ValueError):
        return None
    now_branch, now_sha = head_now(top)
    if not now_sha or now_sha == sha:
        return None
    count = kit.git(top, "rev-list", "--count", f"{sha}..{now_sha}").strip() or "?"
    days = (time.time() - int(when)) / 86400
    text = (f"[dusk.branch] the repo moved while the session slept: {branch} {sha[:8]} -> {now_branch} "
            f"{now_sha[:8]}, {count} commit(s), saved {days:.0f} day(s) ago")
    return kit.context("SessionStart", text)


def selftest() -> int:
    top = kit.sandbox()
    ev = lambda name, **kw: {"hook_event_name": name, "cwd": str(top), **kw}
    bad = []
    bad += ["spoke with no saved head"] * (reply(ev("SessionStart")) is not None)
    reply(ev("SessionEnd"))
    bad += ["spoke on an unmoved repo"] * (reply(ev("SessionStart")) is not None)
    kit.git(top, "commit", "--allow-empty", "-q", "-m", "second")
    said = reply(ev("SessionStart"))
    text = said["hookSpecificOutput"]["additionalContext"] if said else ""
    bad += ["a moved head was not reported"] * ("1 commit(s)" not in text)
    bad += ["the saved head was not shown"] * ("the repo moved" not in text)
    return kit.report("DUSK BRANCH", bad)


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    kit.run(reply)
