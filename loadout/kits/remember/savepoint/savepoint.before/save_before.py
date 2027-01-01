"""Before work can be lost, a copy of it: taken at the owner's message, when Claude is done, and right before a command that throws files away.

    UserPromptSubmit, PreToolUse, Stop hook:  python -S -B .claude/hooks/save_before.py
    python save_before.py list                     every copy: number, age, when it was taken, which files are not as it has them
    python save_before.py diff <n>                 the files that differ between copy n and the folder now
    python save_before.py restore <n> [path ...]   put the folder, or only those paths, back as copy n had them
    python save_before.py --selftest

The core's need "work not yet committed is not lost" had no piece behind it: `git checkout .`, `git restore a.py`, `rm a.py`
and `> a.py` threw an hour of edits away and nothing held a copy (2026-12-31; only `git reset --hard` and `rm -rf` were
refused). Refusing every one of them would stop honest work. This lets them run, and keeps what they take.

savepoint.prompt's own savepoints (save_point.py beside this: a git tree under refs/savepoints/, the index, branch, HEAD and
stash never touched, the newest 50 kept), with three things an always-on piece needs:
  - also right before the command, so work made and lost within one turn is in it; and when Claude is done, so what the owner
    then loses by hand, in a terminal no hook sees, is in it too
  - bounded: a file over BIG is left out, and all untracked files when they are more than MANY or together over MOST, so a data
    set beside the code is not copied into .git; `list` says what the last copy left out
  - quick from the first one on: it starts from git's own index, not from nothing
Says nothing, refuses nothing, 0 tokens. Not kept: ignored files (`.env`, `build/`), files outside the repo, a folder that is no
git repo. The copies live in .git on this computer: a lost disk or a thrown-away cloud container takes them along.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "savepoint.prompt")]
import save_point  # noqa: E402

BIG, MOST, MANY = 5_000_000, 100_000_000, 5_000                  # bytes of one file, bytes of all new files, number of new files
STALE = 60                                                       # seconds after which a lock nobody holds is a killed git's
MADE = re.compile(r"(?:^|/)(?:__pycache__|node_modules|\.pytest_cache)/|\.pyc$")       # kept like the rest, but not worth a name in the list


def folders(at: Path) -> tuple:
    """(top of the checkout, its git folder), read from the disk where they stand there plainly, else asked of git; ("", "") outside a repo."""
    if (at / ".git" / "objects").is_dir() and (at / ".git" / "HEAD").is_file():
        return at, at / ".git"
    top, git = (save_point.git(at, "rev-parse", ask, path=True) for ask in ("--show-toplevel", "--absolute-git-dir"))
    return (Path(top), Path(git)) if top and git else ("", "")


def changed(top: Path) -> tuple:
    """({path: bytes} of new files, the same of tracked ones that differ from the last commit, one word that changes when any of them does)."""
    new, old, marks = {}, {}, []
    for entry in save_point.git(top, "status", "--porcelain=v1", "-z", "--no-renames", "--untracked-files=all").split("\0"):
        # git() strips the answer, so the first entry may have lost the space its mark begins with
        mark, _, name = entry.strip().partition(" ")
        try:
            held = (top / name.lstrip()).lstat() if name else None
        except OSError:
            held = None
        (new if mark == "??" else old)[name.lstrip()] = held.st_size if held else 0
        marks.append(f"{mark} {name} {held and (held.st_size, held.st_mtime_ns)}")
    new.pop("", None), old.pop("", None)
    return new, old, hashlib.sha256("\n".join(marks).encode("utf-8", "replace")).hexdigest() if new or old else ""


def bounded(repo: Path, seen: tuple = ()) -> str:
    """save_point.tree_now, but bounded, and from git's own index: tracked and untracked files as they stand."""
    top, folder = folders(Path(repo).resolve())
    if not top:
        return ""
    side, lock = folder / "ghm-savebefore.index", folder / "ghm-savebefore.index.lock"
    try:
        if lock.exists() and time.time() - lock.stat().st_mtime > STALE:
            lock.unlink()
        if not side.exists() and (folder / "index").is_file():
            shutil.copyfile(folder / "index", side)
    except OSError:
        pass
    new, old, _ = seen or changed(top)
    out = sorted(name for name, size in {**new, **old}.items() if size > BIG)
    rest = [name for name in new if name not in out]
    crowd = len(rest) > MANY or sum(new[name] for name in rest) > MOST
    (folder / "ghm-savebefore.txt").write_text("\n".join(out + [f"{len(rest)} new files"] * crowd), encoding="utf-8")
    save_point.git(top, "add", *(["-u"] if crowd else ["-A"]), "--", ".", *(f":(exclude,top,literal){name}" for name in out), index=side)
    return save_point.git(top, "write-tree", index=side)


save_point.tree_now = bounded


def reply(ev: dict) -> None:
    """One copy, unless nothing differs from the last commit or from the last copy: then one `git status` is all that ran."""
    given = ev.get("tool_input") if isinstance(ev.get("tool_input"), dict) else {}
    said = f"`{given['command']}`" if given.get("command") else str(ev.get("prompt") or "when Claude was done")
    top, folder = folders(Path(ev.get("cwd") or ".").resolve())
    if not top:
        return
    seen, mark = changed(top), folder / "ghm-savebefore.mark"
    if not seen[2] or mark.is_file() and mark.read_text(encoding="utf-8") == seen[2]:
        return
    tree, saved = bounded(top, seen), save_point.points(top)
    head = save_point.git(top, "rev-parse", "-q", "--verify", "HEAD")
    label = " ".join(f"{time.strftime('%m-%d %H:%M')} {said}".split())[:100]
    commit = tree and save_point.git(top, "commit-tree", tree, *(["-p", head] if head else []), "-m", label)
    if not commit:
        return
    save_point.git(top, "update-ref", f"{save_point.REFS}{saved[-1][0] + 1 if saved else 1}", commit)
    for old, *_ in saved[:max(len(saved) + 1 - save_point.KEEP, 0)]:
        save_point.git(top, "update-ref", "-d", f"{save_point.REFS}{old}")
    mark.write_text(seen[2], encoding="utf-8")


def listed(repo: Path) -> str:
    rows = save_point.points(repo)
    if not rows:
        return "No copy of unsaved work is kept here: nothing was changed since the last commit when a message or a command came."
    here = Path(__file__).resolve()
    me = f"python3 {here.relative_to(repo.resolve()).as_posix() if here.is_relative_to(repo.resolve()) else here.as_posix()}"
    folder = save_point.git(repo, "rev-parse", "--absolute-git-dir", path=True)
    try:
        left = (Path(folder) / "ghm-savebefore.txt").read_text(encoding="utf-8").splitlines()
    except OSError:
        left = []
    now, held = bounded(repo), []
    for number, commit, age, label in rows[::-1][:15]:
        names = save_point.git(repo, "diff", "--name-only", "--no-renames", commit, now).splitlines() if now else []
        names = [name for name in names if not MADE.search(name)]
        more = f" and {len(names) - 4} more" if len(names) > 4 else ""
        held.append(f"{number:>4}  {age}, {label[:60]}  | not as now: {', '.join(names[:4]) or 'nothing'}{more}")
    return "\n".join([f"Put back: {me} restore N [path ...]  (can itself be undone)    What would change: {me} diff N",
                      *([f"The last copy left out, too big or too many: {', '.join(left[:5])}"] if left else []),
                      "Copies of the work, newest first; each was taken at a message, at the end of a turn, or right before the command named:", *held])


def selftest() -> int:
    global BIG, MANY
    bad, home = [], Path(tempfile.mkdtemp()).resolve()
    repo, git = home / "repo", save_point.git
    repo.mkdir()
    git(repo, "init", "-q", "--template=")
    for key, value in (("core.autocrlf", "false"), ("core.safecrlf", "false"), ("core.hooksPath", os.devnull), ("commit.gpgsign", "false")):
        git(repo, "config", key, value)
    (repo / "src").mkdir()
    (repo / "a.py").write_text("one\n", encoding="utf-8")
    (repo / "src" / "b.py").write_text("b\n", encoding="utf-8")
    git(repo, "add", "-A"), git(repo, "commit", "-q", "-m", "start")
    prompt = lambda text, at=repo: reply({"hook_event_name": "UserPromptSubmit", "cwd": str(at), "prompt": text})  # noqa: E731
    before = lambda line: reply({"hook_event_name": "PreToolUse", "tool_name": "Bash", "cwd": str(repo), "tool_input": {"command": line}})  # noqa: E731
    prompt("nothing changed yet")
    bad += ["a clean checkout got a copy"] * bool(save_point.points(repo))
    (repo / "a.py").write_text("an hour of work\n", encoding="utf-8")            # made in the turn, lost in the turn
    (repo / "note.md").write_text("mine\n", encoding="utf-8")
    status = git(repo, "status", "--porcelain")
    before("git checkout . && rm note.md")
    bad += ["the index, the branch or the stash was touched"] * (git(repo, "status", "--porcelain") != status or git(repo, "stash", "list") != "")
    git(repo, "checkout", "."), (repo / "note.md").unlink()
    bad += ["the list does not say when the copy was taken"] * ("git checkout ." not in listed(repo))
    (repo / "a.py").write_text("y\n", encoding="utf-8")
    bad += ["the list does not name what is not as in the copy"] * (not any("git checkout ." in row and "a.py" in row.split("| not as now:")[-1] for row in listed(repo).splitlines()))
    (repo / "__pycache__").mkdir(), (repo / "__pycache__" / "a.pyc").write_bytes(b"x")
    bad += ["the list names a cache"] * ("a.pyc" in listed(repo))
    save_point.restore(repo, 1, [])
    bad += ["what the command threw away did not come back"] * (
        (repo / "a.py").read_text(encoding="utf-8") != "an hour of work\n" or not (repo / "note.md").is_file())
    BIG, was = 1000, BIG
    (repo / "data.bin").write_bytes(b"x" * 2000)
    (repo / "small.txt").write_text("s\n", encoding="utf-8")
    prompt("from a folder below", repo / "src")
    held = git(repo, "ls-tree", "-r", "--name-only", f"{save_point.REFS}{save_point.points(repo)[-1][0]}").splitlines()
    bad += [f"a big file was copied, or the rest was not, from a folder below the top: {held}"] * ("data.bin" in held or not {"small.txt", "a.py", "src/b.py"} <= set(held))
    bad += ["the list does not name what was left out"] * ("data.bin" not in listed(repo))
    BIG, MANY, many = was, 3, MANY
    for n in range(5):
        (repo / f"row{n}.csv").write_text(f"{n}\n", encoding="utf-8")
    (repo / "a.py").write_text("two hours of work\n", encoding="utf-8")
    prompt("a crowd of new files")
    last = f"{save_point.REFS}{save_point.points(repo)[-1][0]}"
    bad += ["a crowd of new files was copied, or stopped the copy of the work"] * (
        "row3.csv" in git(repo, "ls-tree", "-r", "--name-only", last) or git(repo, "show", f"{last}:a.py") != "two hours of work")
    MANY = many
    lock = repo / ".git" / "ghm-savebefore.index.lock"               # a git killed half-way leaves its lock
    lock.write_text("", encoding="utf-8")
    os.utime(lock, (time.time() - 3600,) * 2)
    (repo / "a.py").write_text("three hours\n", encoding="utf-8")
    count = len(save_point.points(repo))
    prompt("after a crash")
    bad += ["a killed git's lock stopped every later copy"] * (len(save_point.points(repo)) != count + 1)
    prompt("no repo here", home)
    bad += ["a folder that is no repo was written to"] * (sorted(p.name for p in home.iterdir()) != ["repo"])
    for item in bad:
        print("  " + item)
    shutil.rmtree(home, ignore_errors=True)
    print("SAVEPOINT.BEFORE FAILED" if bad else "SAVEPOINT.BEFORE OK")
    return 1 if bad else 0


def main(argv: list) -> int:
    if argv[:1] == ["--selftest"]:
        return selftest()
    if argv:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        if argv[0] == "list":
            print(listed(Path(argv[1] if argv[1:] else ".")))
            return 0
        return save_point.main(argv)
    try:                                                         # the hook: never in the way of a message or a command
        ev = json.loads(sys.stdin.read() or "{}")
        reply(ev if isinstance(ev, dict) else {})
    except Exception:
        pass
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
