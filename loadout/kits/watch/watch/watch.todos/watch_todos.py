"""A new session is told which TODO, FIXME, XXX or HACK lines the last 10 commits added.

    SessionStart hook (startup|clear):  python -S -B .claude/hooks/watch_todos.py
    python watch_todos.py --selftest

Only added lines count (a removed TODO is good news). At most 8 are shown, with file and commit. Silent when
there are none. added() is shared: watch.retro uses it for the week's new TODO lines.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p) for p in HERE.parents if p.name == "kits"][:1]   # installed, then in GithubMaster
import hookkit as kit  # noqa: E402

MARK = re.compile(r"\b(TODO|FIXME|XXX|HACK)\b")
SHOWN = 8


def added(top, *spec) -> list:
    """[(commit, file, text)] for each added line with a marker, in the commits `git log <spec>` names."""
    found, sha, rel = [], "", ""
    for row in kit.git(top, "log", "-p", "--no-color", "--format=%x01%h", *spec).splitlines():
        if row.startswith("\x01"):
            sha = row[1:]
        elif row.startswith("+++ "):
            rel = row[6:] if row.startswith("+++ b/") else rel
        elif row.startswith("+") and MARK.search(row):
            found.append((sha, rel, row[1:].strip()))
    return found


def reply(ev: dict) -> dict | None:
    found = added(kit.root(ev), "-10")
    if not found:
        return None
    lines = [f"[watch.todos] {len(found)} marker line(s) added in the last 10 commits:"]
    lines += [f"  {rel} ({sha}): {text[:100]}" for sha, rel, text in found[:SHOWN]]
    lines += [f"  ... and {len(found) - SHOWN} more"] * (len(found) > SHOWN)
    return kit.context("SessionStart", "\n".join(lines))


def selftest() -> int:
    top = kit.sandbox()
    ev = {"hook_event_name": "SessionStart", "cwd": str(top)}
    bad = ["spoke with no markers"] * (reply(ev) is not None)
    (top / "a.py").write_text("x = 1  # TODO fix this\ny = 2\n", encoding="utf-8")
    kit.git(top, "add", "a.py")
    kit.git(top, "commit", "-q", "--no-verify", "-m", "add a")
    text = (reply(ev) or {}).get("hookSpecificOutput", {}).get("additionalContext", "")
    bad += ["did not name the TODO"] * ("a.py" not in text or "TODO fix this" not in text)
    (top / "a.py").write_text("x = 1\ny = 2\n", encoding="utf-8")
    kit.git(top, "commit", "-aq", "--no-verify", "-m", "fix a")
    bad += ["counted a removed TODO"] * ("1 marker" not in (reply(ev) or {}).get("hookSpecificOutput", {}).get("additionalContext", ""))
    (top / "b.py").write_text("\n".join(f"# FIXME {i}" for i in range(12)) + "\n", encoding="utf-8")
    kit.git(top, "add", "b.py")
    kit.git(top, "commit", "-q", "--no-verify", "-m", "add b")
    text = reply(ev)["hookSpecificOutput"]["additionalContext"]
    bad += ["more than 8 shown"] * (text.count("b.py") != SHOWN or "and 5 more" not in text)
    two = kit.sandbox()
    for rel, body, msg in (("sub/dir/h.py", "a = 1  # HACK one\n", "c1"), ("x.py", "# XXX two\nb = 2  # note\n", "c2"),
                           ("plain.py", "c = 3\n", "c3")):
        (two / rel).parent.mkdir(parents=True, exist_ok=True)
        (two / rel).write_text(body, encoding="utf-8")
        kit.git(two, "add", rel)
        kit.git(two, "commit", "-q", "--no-verify", "-m", msg)
    got = [(rel, text) for _, rel, text in added(two, "-10")]
    bad += ["HACK/XXX markers or exact paths wrong"] * (sorted(got) != [("sub/dir/h.py", "a = 1  # HACK one"), ("x.py", "# XXX two")])
    bad += ["the older commits were not counted"] * (len(added(two, "-10")) != 2)
    text = reply({"hook_event_name": "SessionStart", "cwd": str(two)})["hookSpecificOutput"]["additionalContext"]
    bad += ["oldest commit's marker lost"] * ("sub/dir/h.py (" not in text or "2 marker" not in text)
    return kit.report("WATCH TODOS", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
