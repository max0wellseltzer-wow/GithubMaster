"""SessionEnd hook: writes a handoff for the next session, sized by how this one ended.

    SessionEnd hook:  python -S -B .claude/hooks/dusk_exitkind.py --hook
    python dusk_exitkind.py --selftest

Why: the sleep.handoff skill writes the same long handoff whatever the reason, and the next session reads it all
(card 277, crossed from keep-going-latency and sleep.handoff: the skill reads how a turn ended, this reads how the
session ended). By reason: "clear" writes a full handoff (branch, last commit, every dirty path); "logout" writes a
short one (branch and a dirty count); any other reason writes only the dirty paths. Every exit appends one line to
exits.csv (time, reason, dirty count, bytes written) in the git folder, so the byte drop can be measured later.
Silent: no output to the session; when the tree is clean and the reason is not "clear", nothing is written at all.
Cost every session: 0 bytes at start; one SessionEnd run that reads git status and writes under 4 KB.
Measured: not measured.
Builds the full card as written; the handoff contents are a guess at what the next session needs, not tested.
"""

from __future__ import annotations

import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p / "kits") for p in HERE.parents if p.name == "loadout"][:1]
import hookkit as kit  # noqa: E402

FULL_LIMIT = 50   # dirty paths listed in a full handoff; the rest are counted


def handoff_text(reason: str, branch: str, last: str, dirty: list) -> str:
    """The text for one exit: full on "clear", short on "logout", dirty paths only otherwise."""
    if reason == "logout":
        return f"branch {branch}; {len(dirty)} dirty path(s) at logout\n"
    listed = "".join(f"  {line}\n" for line in dirty[:FULL_LIMIT])
    more = f"  ... {len(dirty) - FULL_LIMIT} more\n" if len(dirty) > FULL_LIMIT else ""
    if reason == "clear":
        return f"branch {branch}\nlast commit {last}\ndirty ({len(dirty)}):\n{listed}{more}"
    return f"dirty ({len(dirty)}):\n{listed}{more}"


def reply(ev: dict) -> dict | None:
    """SessionEnd: write the handoff and the exits.csv line. Always None: nothing is shown to the session."""
    top = kit.root(ev)
    reason = str(ev.get("reason") or "other")
    dirty = [line for line in kit.git(top, "status", "--short").splitlines() if line.strip()]
    if not dirty and reason != "clear":
        return None
    branch = kit.git(top, "rev-parse", "--abbrev-ref", "HEAD").strip() or "(no branch)"
    last = kit.git(top, "log", "-1", "--format=%h %s").strip() or "(no commit)"
    text = handoff_text(reason, branch, last, dirty)
    folder = kit.home(top)
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "handoff.md").write_text(text, encoding="utf-8")
    exits = folder / "exits.csv"
    if not exits.exists():
        exits.write_text("time,reason,dirty,bytes\n", encoding="utf-8")
    stamp = time.strftime("%Y-%m-%dT%H:%M:%S")
    with exits.open("a", encoding="utf-8") as log:
        log.write(f"{stamp},{reason},{len(dirty)},{len(text.encode('utf-8'))}\n")
    return None


def selftest() -> int:
    top = kit.sandbox()
    bad = []
    (top / "new.txt").write_text("x\n", encoding="utf-8")
    clear = reply({"cwd": str(top), "reason": "clear"})
    full = (kit.home(top) / "handoff.md").read_text(encoding="utf-8")
    bad += ["clear did not name the last commit"] * ("first" not in full)
    bad += ["clear did not list the dirty path"] * ("new.txt" not in full)
    bad += ["SessionEnd spoke to the session"] * (clear is not None)
    reply({"cwd": str(top), "reason": "logout"})
    short = (kit.home(top) / "handoff.md").read_text(encoding="utf-8")
    bad += ["logout handoff is not the short one"] * ("new.txt" in short or "1 dirty" not in short)
    reply({"cwd": str(top), "reason": "prompt_input_exit"})
    other = (kit.home(top) / "handoff.md").read_text(encoding="utf-8")
    bad += ["other reason lacks the dirty list"] * ("new.txt" not in other or "first" in other)
    bad += ["exits.csv has no line per exit"] * (len((kit.home(top) / "exits.csv").read_text().splitlines()) != 4)
    kit.git(top, "add", "new.txt")
    kit.git(top, "-c", "commit.gpgsign=false", "commit", "-q", "-m", "second")
    before = (kit.home(top) / "exits.csv").read_text(encoding="utf-8")
    reply({"cwd": str(top), "reason": "other"})
    bad += ["a clean tree on a non-clear exit was written"] * ((kit.home(top) / "exits.csv").read_text(encoding="utf-8") != before)
    return kit.report("dusk.exitkind", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
