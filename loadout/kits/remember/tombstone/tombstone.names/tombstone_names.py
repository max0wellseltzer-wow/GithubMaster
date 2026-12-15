"""Warns when a Write recreates a file that git history shows was deleted on purpose; never refuses.

    PreToolUse hook (Write):  python -S -B .claude/hooks/tombstone_names.py --hook
    python tombstone_names.py                 the newest 20 deleted files, with date and deleting commit
    python tombstone_names.py --selftest

A Write whose relative path, or whose file name, matches a deleted file gets one line of context, once per path
per session. The list is cached in the git folder (tombstone-names.json) by HEAD, so history is read once per commit.
"""

from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)]
if not (HERE / "hookkit.py").is_file() and HERE.parent.name != ".claude":      # beside decides; in GithubMaster the kit's folder, after the standard library
    sys.path += [str(p) for p in HERE.parents if p.name == "kits"][:1]
import hookkit as kit  # noqa: E402

STATE, SEEN = "tombstone-names.json", "tombstone-seen.json"


def stones(top) -> list:
    head = kit.git(top, "rev-parse", "HEAD").strip()
    cached = kit.load(top, STATE)
    if head and cached.get("head") == head:
        return cached["items"]
    items, seen = [], set()
    for block in kit.git(top, "log", "--diff-filter=D", "--name-only", "--format=%x01%as%x09%s").split("\x01")[1:]:
        head_line, *paths = block.strip().splitlines()
        date, _, subject = head_line.partition("\t")
        for path in filter(None, paths):
            if path not in seen:
                seen.add(path)
                items.append({"path": path, "date": date, "subject": subject})
    kit.save(top, STATE, {"head": head, "items": items})
    return items


def reply(ev: dict) -> dict | None:
    ask = ev.get("tool_input") or {}
    target = Path(str(ask.get("file_path") or "")) if isinstance(ask, dict) else Path("")
    top = kit.root(ev)
    try:
        rel = target.resolve().relative_to(top.resolve()).as_posix()
    except ValueError:
        return None
    hit = next((s for s in stones(top) if s["path"] == rel or Path(s["path"]).name == target.name), None)
    if not hit:
        return None
    sid = str(ev.get("session_id") or "none")
    seen = kit.load(top, SEEN)
    if rel in seen.get(sid, []):
        return None
    kit.save(top, SEEN, {sid: seen.get(sid, []) + [rel]})
    return kit.context("PreToolUse", f"[tombstone] {hit['path']} was deleted on {hit['date']} by '{hit['subject']}'. "
                                     "Make sure you are not bringing back what was removed on purpose.")


def selftest() -> int:
    top = kit.sandbox()
    (top / "old").mkdir()
    (top / "old" / "gone.py").write_text("x\n", encoding="utf-8")
    kit.git(top, "add", "old/gone.py")
    kit.git(top, "commit", "-q", "--no-verify", "-m", "add gone")
    kit.git(top, "rm", "-q", "old/gone.py")
    kit.git(top, "commit", "-q", "--no-verify", "-m", "drop gone")
    ev = lambda path: {"cwd": str(top), "session_id": "s", "tool_input": {"file_path": str(top / path)}}
    bad = ["spoke on fresh file"] * (reply(ev("new.py")) is not None)
    said = (reply(ev("old/gone.py")) or {}).get("hookSpecificOutput", {}).get("additionalContext", "")
    bad += ["no warning"] * ("'drop gone'" not in said or "old/gone.py" not in said)
    bad += ["twice"] * (reply(ev("old/gone.py")) is not None)
    bad += ["name match missed"] * (reply(ev("src/gone.py")) is None)
    bad += ["cache wrong"] * (kit.load(top, STATE).get("head") != kit.git(top, "rev-parse", "HEAD").strip())
    bad += ["a path outside the repo was judged"] * (reply({"cwd": str(top), "tool_input": {"file_path": "/etc/hostname"}}) is not None)
    bad += ["a call with no path was judged"] * (reply({"cwd": str(top), "tool_input": {}}) is not None)
    (top / "old").mkdir(exist_ok=True)
    (top / "old" / "gone.py").write_text("again\n", encoding="utf-8")        # back, and deleted a second time: listed once
    kit.git(top, "add", "old/gone.py")
    kit.git(top, "commit", "-q", "--no-verify", "-m", "re-add gone")
    kit.git(top, "rm", "-q", "old/gone.py")
    kit.git(top, "commit", "-q", "--no-verify", "-m", "drop gone again")
    found = [s for s in stones(top) if s["path"] == "old/gone.py"]
    bad += [f"a file deleted twice is listed {len(found)} times, newest first"] * (
        len(found) != 1 or found[0]["subject"] != "drop gone again")
    if (HERE / "install.py").is_file():     # the installer copies the hook and wires it (absent once installed)
        import subprocess
        repo = kit.sandbox()
        done = subprocess.run([sys.executable, "-B", str(HERE / "install.py"), str(repo)], capture_output=True, text=True)
        wired = repo / ".claude" / "settings.json"
        bad += ["install.py did not copy and wire tombstone_names.py"] * (
            done.returncode != 0 or not (repo / ".claude" / "hooks" / "tombstone_names.py").is_file()
            or "tombstone_names.py" not in (wired.read_text(encoding="utf-8") if wired.is_file() else ""))
    return kit.report("TOMBSTONE NAMES", bad)


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    elif "--hook" in sys.argv:
        kit.run(reply)
    else:
        for s in stones(kit.root({}))[:20]:
            print(s["date"], s["path"], "-", s["subject"])
