"""A new session is told which TODO, FIXME, XXX or HACK lines the last 10 commits added.

    SessionStart hook (startup|clear):  python -S -B .claude/hooks/watch_todos.py
    python watch_todos.py --selftest

    python .claude/hooks/watch_todos.py --list     the same, by hand

Only lines still in their file count: one that was done and removed since is no work left. Each is told once, with
its newest commit; .claude/ (the pieces' own source) is skipped. At most 8 are shown, with file and commit. Silent
when there are none. added() is shared: watch.retro uses it for the week's new TODO lines.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)]   # installed, then in GithubMaster
if not (HERE / "hookkit.py").is_file() and HERE.parent.name != ".claude":      # beside decides; in GithubMaster the kit's folder, after the standard library
    sys.path += [str(p) for p in HERE.parents if p.name == "kits"][:1]
import hookkit as kit  # noqa: E402

MARK = re.compile(r"\b(TODO|FIXME|XXX|HACK)\b")
SHOWN = 8


def added(top, *spec) -> list:
    """[(commit, file, text)] for each marker line added in the commits `git log <spec>` names and still in its file."""
    found, sha, rel, now = [], "", "", {}
    for row in kit.git(top, "log", "-p", "--no-color", "--format=%x01%h", *spec, given={"GIT_NO_LAZY_FETCH": "1"}).splitlines():
        if row.startswith("\x01"):
            sha = row[1:]
        elif row.startswith("+++ "):
            rel = row[6:].rstrip("\t") if row.startswith("+++ b/") else rel      # git ends a name with a space in a tab
        elif row.startswith("+") and MARK.search(row) and not rel.startswith(".claude/"):
            text = row[1:].strip()
            if rel not in now:
                try:
                    now[rel] = {x.strip() for x in (Path(top) / rel).read_text(encoding="utf-8", errors="replace").splitlines()}
                except OSError:
                    now[rel] = set()
            if text in now[rel]:
                now[rel].discard(text)              # told once, with its newest commit
                found.append((sha, rel, text))
    return found


def reply(ev: dict) -> dict | None:
    found = added(kit.root(ev), "-10")
    if not found:
        return None
    lines = [f"[watch.todos] {len(found)} marker line(s) added in the last 10 commits and still there:"]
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
    bad += ["told a TODO that is done and gone"] * (reply(ev) is not None)
    (top / ".claude" / "hooks").mkdir(parents=True)        # a piece's own source is not this project's work
    (top / ".claude" / "hooks" / "x.py").write_text("# TODO not yours\n", encoding="utf-8")
    (top / "with space.md").write_text("- TODO: caf\u00e9\n", encoding="utf-8")
    kit.git(top, "add", "-A")
    kit.git(top, "commit", "-q", "--no-verify", "-m", "a piece")
    (top / "with space.md").write_text("one\n- TODO: caf\u00e9\n", encoding="utf-8")
    kit.git(top, "rm", "-q", "--cached", "with space.md")
    kit.git(top, "commit", "-q", "--no-verify", "-m", "out")
    kit.git(top, "add", "with space.md")
    kit.git(top, "commit", "-q", "--no-verify", "-m", "and in again")
    text = (reply(ev) or {}).get("hookSpecificOutput", {}).get("additionalContext", "")
    bad += [f"not the one line of the project, once: {text}"] * ("1 marker" not in text or "with space.md (" not in text or ".claude" in text)
    kit.git(top, "rm", "-qf", "with space.md")
    kit.git(top, "commit", "-q", "--no-verify", "-m", "done")
    (top / "b.py").write_text("\n".join(f"# FIXME {i}" for i in range(12)) + "\n", encoding="utf-8")
    kit.git(top, "add", "b.py")
    kit.git(top, "commit", "-q", "--no-verify", "-m", "add b")
    text = reply(ev)["hookSpecificOutput"]["additionalContext"]
    bad += ["commit not named"] * (kit.git(top, "rev-parse", "--short", "HEAD").strip() not in text)
    bad += ["more than 8 shown"] * (text.count("b.py") != SHOWN or "and 4 more" not in text)
    inst = HERE / "install.py"                     # the installer: files it places, hook events it wires
    if inst.is_file():
        import json as js
        import subprocess
        probe = kit.sandbox()
        run = subprocess.run([sys.executable, "-B", str(inst), str(probe)], capture_output=True, text=True)
        have = {x.name for x in (probe / ".claude" / "hooks").glob("*.py")}
        bad += ["install.py failed: " + run.stderr[-200:]] * (run.returncode != 0)
        bad += [f"install.py did not place {n}" for n in ['watch_todos.py', 'hookkit.py'] if n not in have]
        try:
            wired = js.loads((probe / ".claude" / "settings.json").read_text(encoding="utf-8"))["hooks"]
        except (OSError, ValueError, KeyError):
            wired = {}
        bad += [f"install.py did not wire {e}" for e in ['SessionStart'] if "watch_todos.py" not in js.dumps(wired.get(e, []))]
        bad += ["install.py wired a hook into an on-demand piece"] * (not ['SessionStart'] and bool(wired))
    return kit.report("WATCH TODOS", bad)


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    if sys.argv[1:2] == ["--list"]:
        said = reply({}) or {}
        print(said.get("hookSpecificOutput", {}).get("additionalContext") or "[watch.todos] no marker line added in the last 10 commits is still there")
    else:
        kit.run(reply)
