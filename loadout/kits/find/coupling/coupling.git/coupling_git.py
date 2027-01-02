"""An edited file is paired with the files that usually change with it in the last 300 commits (merges not counted).

    PostToolUse hook (Edit|Write|MultiEdit):  python -S -B .claude/hooks/coupling_git.py
    python coupling_git.py --selftest

Says "[coupling] a.py usually changes with b.py (7/9 commits)" for up to 3 files that changed in the same
commit as the edited one in at least 3 commits and at least half of its commits. Commits touching more than 30
files are ignored, and a partner that no longer exists is not named. Once per file per session. The commit table is kept in the git folder (coupling-git.json) and
rebuilt when HEAD changes. Silent when there is no history, no partner, the partner was
edited already in this session, or the file was already named.
"""

from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)]
if not (HERE / "hookkit.py").is_file() and HERE.parent.name != ".claude":      # beside decides; in GithubMaster the kit's folder, after the standard library
    sys.path += [str(p) for p in HERE.parents if p.name == "kits"][:1]
import hookkit as kit  # noqa: E402

TABLE, SEEN = "coupling-git.json", "coupling-seen.json"
COMMITS, WIDE, NEED, SHARE, NAMED = 300, 30, 3, 0.5, 3


def table(top: Path, head: str) -> list:
    have = kit.load(top, TABLE)
    if have.get("head") == head and "commits" in have:
        return have["commits"]
    out = kit.git(top, "log", f"-{COMMITS}", "--no-merges", "--name-only", "--no-renames", "--format=%x00")
    commits = [c for c in ([x for x in block.splitlines() if x] for block in out.split("\0")) if 0 < len(c) <= WIDE]
    kit.save(top, TABLE, {"head": head, "commits": commits})
    return commits


def partners(commits: list, path: str, here=lambda name: True) -> tuple:
    mine = [c for c in commits if path in c]
    count = {}
    for c in mine:
        for f in c:
            count[f] = count.get(f, 0) + 1
    count.pop(path, None)
    best = sorted(((n, f) for f, n in count.items() if n >= NEED and n >= SHARE * len(mine) and here(f)), key=lambda r: (-r[0], r[1]))
    return len(mine), best[:NAMED]


def reply(ev: dict) -> dict | None:
    ask = ev.get("tool_input")
    given = ask.get("file_path") if isinstance(ask, dict) else None
    top = kit.root(ev)
    head = kit.git(top, "rev-parse", "HEAD").strip()
    if not given or not head:
        return None
    try:
        path = Path(given).resolve().relative_to(top).as_posix()
    except ValueError:
        return None
    seen = kit.load(top, SEEN)
    mine = seen.setdefault(str(ev.get("session_id") or "-"), [])
    if path in mine:
        return None
    mine.append(path)
    kit.save(top, SEEN, dict(list(seen.items())[-20:]))
    total, best = partners(table(top, head), path, lambda name: (top / name).is_file())
    best = [(n, f) for n, f in best if f not in mine]      # edited already in this session: not forgotten
    if not best:
        return None
    return kit.context("PostToolUse", "\n".join(
        f"[coupling] {path} usually changes with {f} ({n}/{total} commits)" for n, f in best))


def selftest() -> int:
    top = kit.sandbox()
    for i in range(4):
        for name in ("a.py", "b.py", "c.py") if i < 3 else ("a.py",):
            (top / name).write_text(f"{i}\n", encoding="utf-8")
            kit.git(top, "add", name)
        kit.git(top, "commit", "-q", "--no-verify", "-m", f"c{i}")
    ev = {"cwd": str(top), "session_id": "s1", "tool_input": {"file_path": str(top / "a.py")}}
    text = (reply(ev) or {}).get("hookSpecificOutput", {}).get("additionalContext", "")
    bad = ["pair not named"] * ("a.py usually changes with b.py (3/4 commits)" not in text)
    bad += ["second pair not named"] * ("c.py (3/4" not in text)
    bad += ["named twice in one session"] * (reply(ev) is not None)
    bad += ["silent for new session failed"] * (reply({**ev, "session_id": "s2"}) is None)
    done = {**ev, "session_id": "s5"}              # b.py was edited first: nothing forgotten there, c.py still is
    reply({**done, "tool_input": {"file_path": str(top / "b.py")}})
    text = (reply(done) or {}).get("hookSpecificOutput", {}).get("additionalContext", "")
    bad += [f"a partner this session already edited was named: {text}"] * ("with b.py" in text or "with c.py" not in text)
    bad += ["spoke for a file without history"] * (reply({**ev, "session_id": "s3", "tool_input": {
        "file_path": str(top / "README.md")}}) is not None)
    # the limits: 3 shared commits name a partner, 2 do not; half of the file's commits, not under; at most 3 named
    two, three = [["a", "b"]] * 2, [["a", "b"]] * 3
    bad += ["2 shared commits named a partner"] * bool(partners(two, "a")[1])
    bad += ["3 shared commits did not name a partner"] * (partners(three, "a")[1] != [(3, "b")])
    bad += ["a partner under half of the commits was named"] * bool(partners(three + [["a"]] * 4, "a")[1])
    bad += ["a partner at exactly half was not named"] * (partners(three + [["a"]] * 3, "a")[1] != [(3, "b")])
    bad += ["more than 3 partners were named"] * (len(partners([["a", "b", "c", "d", "e"]] * 3, "a")[1]) != 3)
    bad += ["a file outside the repo was answered"] * (reply({**ev, "session_id": "s4", "tool_input": {"file_path": "/nowhere/else.py"}}) is not None)
    # a commit of 30 files counts, one of 31 does not (a bulk change says nothing of what goes together)
    for width, named in ((30, True), (31, False)):
        wide = kit.sandbox()
        for i in range(3):
            for n in range(width):
                (wide / f"w{n}.py").write_text(f"{i}\n", encoding="utf-8")
            kit.git(wide, "add", "-A")
            kit.git(wide, "commit", "-q", "--no-verify", "-m", f"w{i}")
        got = reply({"cwd": str(wide), "session_id": "w", "tool_input": {"file_path": str(wide / "w0.py")}})
        bad += [f"a commit of {width} files {'was ignored' if named else 'counted'}"] * (bool(got) != named)
    # a partner that is gone is not named, and does not use up one of the 3 places
    gone = kit.sandbox()
    for i in range(3):
        for name in ("a.py", "0.py", "old.py", "x.py", "y.py"):
            (gone / name).write_text(f"{i}\n", encoding="utf-8")
        kit.git(gone, "add", "-A")
        kit.git(gone, "commit", "-q", "--no-verify", "-m", f"g{i}")
    kit.git(gone, "rm", "-q", "0.py", "old.py")
    kit.git(gone, "commit", "-q", "--no-verify", "-m", "gone")
    text = (reply({"cwd": str(gone), "session_id": "g", "tool_input": {"file_path": str(gone / "a.py")}}) or {})
    text = text.get("hookSpecificOutput", {}).get("additionalContext", "")
    bad += [f"a deleted partner was named, or a living one lost its place: {text}"] * ("old.py" in text or "y.py" not in text)
    # merge commits list no files: they must not use up the window of commits read
    merged = kit.sandbox()
    trunk = kit.git(merged, "branch", "--show-current").strip()
    for i in range(3):
        kit.git(merged, "checkout", "-q", "-b", f"side{i}")
        for name in ("a.py", "b.py"):
            (merged / name).write_text(f"{i}\n", encoding="utf-8")
        kit.git(merged, "add", "-A")
        kit.git(merged, "commit", "-q", "--no-verify", "-m", f"s{i}")
        kit.git(merged, "checkout", "-q", trunk)
        kit.git(merged, "merge", "-q", "--no-ff", "--no-verify", "-m", f"m{i}", f"side{i}")
    tip = kit.git(merged, "rev-parse", "HEAD").strip()
    global COMMITS
    whole, COMMITS = COMMITS, 4
    try:
        bad += ["merge commits used up the window"] * (len([c for c in table(merged, tip) if "a.py" in c]) != 3)
    finally:
        COMMITS = whole
    return kit.report("COUPLING GIT", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
