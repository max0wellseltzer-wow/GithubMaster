"""Stop hook records tracked files; the next prompt names up to five that changed while the session idled.

    Stop hook:                 python -S -B .claude/hooks/nap_outside.py --hook
    UserPromptSubmit hook:     the same command (the event decides what it does)
    python nap_outside.py --selftest

Why: an editor, a formatter or a git pull can change files while the session sleeps, and the session then reads
stale copies (card 280, mediant of index.changed and sleep.preanswer: a table of stamps plus the idle time between
them). Stop saves (path, mtime, size) for every tracked file in the git folder under scratch/nap/mt.json. The
first UserPromptSubmit after it compares the tree with that table, prints at most five changed paths (plus a count)
in under 200 bytes, and saves the table again, so each change is named once. The session's own edits happen before
Stop, so they are in the table and are not reported.
Silent: no output when nothing changed, and on the first prompt of a repo that has no table yet.
Cost every session: a Stop run and a UserPromptSubmit run, each one git ls-files and one stat per tracked file;
0 bytes into the session when nothing changed.
Measured: not measured.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p / "kits") for p in HERE.parents if p.name == "loadout"][:1]
import hookkit as kit  # noqa: E402

TABLE = "scratch/nap/mt.json"
MOST = 5
CAP_BYTES = 200


def snapshot(top: Path) -> dict:
    """{path: [mtime_ns, size]} for each tracked file that still exists."""
    out = {}
    for path in kit.git(top, "ls-files", "-z").split("\0"):
        if not path or path.endswith((".pyc", ".pyo", ".claude/settings.local.json")):      # a cache, or a switch the setup itself turned: no news
            continue
        try:
            st = os.stat(top / path)
        except OSError:
            continue
        out[path] = [st.st_mtime_ns, st.st_size]
    return out


def changed(old: dict, new: dict, since: int = 0) -> list:
    """Paths created, deleted or with a new mtime or size since the table was saved, at `since`. A file written before that
    and only now tracked is not new: somebody committed what the session had made (a trial session, 2026-12-28)."""
    return sorted(p for p in set(old) | set(new) if old.get(p) != new.get(p) and (p in old or new[p][0] > since))


def message(paths: list) -> str:
    text = "changed while idle: " + ", ".join(paths[:MOST])
    if len(paths) > MOST:
        text += f" (+{len(paths) - MOST} more)"
    return text.encode("utf-8")[:CAP_BYTES].decode("utf-8", errors="ignore")


def reply(ev: dict) -> dict | None:
    top = kit.root(ev)
    name = ev.get("hook_event_name")
    now = snapshot(top)
    if name == "Stop":
        kit.save(top, TABLE, now)
        return None
    if name != "UserPromptSubmit":
        return None
    old = kit.load(top, TABLE, {})
    try:
        since = (kit.home(top) / TABLE).stat().st_mtime_ns
    except OSError:
        since = 0
    kit.save(top, TABLE, now)
    if not old:
        return None
    paths = changed(old, now, since)
    return kit.context("UserPromptSubmit", message(paths)) if paths else None


def selftest() -> int:
    top = kit.sandbox()
    bad = []
    ev = lambda name: {"hook_event_name": name, "cwd": str(top)}
    bad += ["first prompt with no table spoke"] * (reply(ev("UserPromptSubmit")) is not None)
    readme = top / "README.md"
    later = lambda: os.utime(readme, ns=(readme.stat().st_mtime_ns + 10**10,) * 2)
    (top / "made.py").write_text("x = 1\n", encoding="utf-8")            # the session made it, the owner commits it
    reply(ev("Stop"))
    kit.git(top, "add", "made.py")
    bad += ["a file that was only committed was called changed"] * (reply(ev("UserPromptSubmit")) is not None)
    reply(ev("Stop"))
    readme.write_text("changed outside\n", encoding="utf-8")
    later()
    got = (reply(ev("UserPromptSubmit")) or {}).get("hookSpecificOutput", {}).get("additionalContext", "")
    bad += [f"an outside change was not named: {got!r}"] * ("README.md" not in got)
    bad += ["the same change was named twice"] * (reply(ev("UserPromptSubmit")) is not None)
    reply(ev("Stop"))
    (top / "own.txt").write_text("made by the session\n", encoding="utf-8")
    kit.git(top, "add", "own.txt")
    reply(ev("Stop"))
    bad += ["a file the session wrote before Stop was reported"] * (reply(ev("UserPromptSubmit")) is not None)
    reply(ev("Stop"))
    bad += ["silent case spoke"] * (reply(ev("UserPromptSubmit")) is not None)
    for i in range(7):
        (top / f"f{i}.txt").write_text("x\n", encoding="utf-8")
    kit.git(top, "add", "-A")
    reply(ev("Stop"))
    for i in range(7):
        later_path = top / f"f{i}.txt"
        later_path.write_text("y\n", encoding="utf-8")
        os.utime(later_path, ns=(later_path.stat().st_mtime_ns + 10**10,) * 2)
    got = (reply(ev("UserPromptSubmit")) or {}).get("hookSpecificOutput", {}).get("additionalContext", "")
    bad += [f"more than five named: {got!r}"] * (got.count(".txt") != MOST)
    bad += ["the count of the rest is missing"] * ("(+2 more)" not in got)
    return kit.report("nap.outside", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
