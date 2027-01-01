"""A savepoint of the whole working tree at every prompt, kept in git and out of the way; any one can be put back.

    UserPromptSubmit hook:  python -S -B .claude/hooks/save_point.py
    python save_point.py list [repo]               every savepoint: number, age, the prompt it was taken before
    python save_point.py diff <n> [repo]           the files that differ between savepoint n and the folder now
    python save_point.py restore <n> [path ...]    put the folder, or only those paths, back as savepoint n had them
    python save_point.py --selftest

A database's SAVEPOINT: a named point inside a transaction that can be rolled back to without ending it. Claude
Code's own rewind puts back what its editing tools wrote; a file changed by a shell command (a formatter, a script, a
`git checkout`, a `sed -i`) is not in it. This is: before each prompt is acted on, the tree as it stands, untracked
files included and ignored files not, is written as a git tree through an index of its own and kept under
refs/savepoints/<n>. The real index, the branch, HEAD and the stash are never touched, `git status` shows nothing
new, and `git log` does not list a savepoint. No savepoint is taken when nothing changed since the last one, or when
a clean tree has none yet (HEAD is that savepoint). The newest KEEP are kept, a ring buffer; an older one's ref is
deleted and git's own garbage collection takes its objects.

`restore` first takes a savepoint of the tree as it is, so a restore is itself undone by restoring that one. It puts
back every file the savepoint had; a file made since is left where it is and named. Nothing here commits or pushes.
One `git add` into the side index per prompt (git re-hashes only files whose size or time changed); no tokens ever.
Needs a git repo; outside one it does nothing. Standard library only.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import time
from pathlib import Path

REFS, KEEP = "refs/savepoints/", 50
WHO = {"GIT_AUTHOR_NAME": "savepoint", "GIT_AUTHOR_EMAIL": "savepoint@localhost",
       "GIT_COMMITTER_NAME": "savepoint", "GIT_COMMITTER_EMAIL": "savepoint@localhost"}


def git(repo: Path, *args: str, index: Path | None = None, path: bool = False) -> str:
    """git's answer, or "" when it failed. With `index`, git works on that index file and not the repo's own. With
    `path`, the answer is a path git printed: its one line end is taken off and nothing else, because a folder's name
    may end in a space (a git folder named `store ` was read as its neighbour `store`, and the side index was written
    there: attack round 15 of the neural lace, found by the native twin's parity case). A path is read from the bytes
    git wrote: as text, a carriage return in a folder's name came back as a line feed (round 16; on Windows alone the
    one before the line end goes too, where no name holds one)."""
    try:
        done = subprocess.run(["git", *args], cwd=repo, capture_output=True,
                              timeout=80, env={**os.environ, **WHO, **({"GIT_INDEX_FILE": str(index)} if index else {})})
    except (OSError, subprocess.TimeoutExpired):
        return ""
    if done.returncode != 0:
        return ""
    if not path:
        return done.stdout.decode("utf-8", "replace").replace("\r\n", "\n").replace("\r", "\n").strip()
    raw = done.stdout[:-1] if done.stdout.endswith(b"\n") else done.stdout
    raw = raw[:-1] if os.name == "nt" and done.stdout.endswith(b"\r\n") else raw
    try:
        return os.fsdecode(raw)
    except UnicodeDecodeError:
        return raw.decode("utf-8", "replace")


def tree_now(repo: Path) -> str:
    """The folder as it stands, as a git tree: tracked and untracked files, ignored ones left out. "" outside a repo."""
    folder = git(repo, "rev-parse", "--absolute-git-dir", path=True)
    if not folder:
        return ""
    side = Path(folder) / "ghm-savepoint.index"
    git(repo, "add", "-A", index=side)
    # tracked although .gitignore covers it: add -A into an index of its own passes it by, so an edit to one had no way back (2026-12-31)
    top = Path(git(repo, "rev-parse", "--show-toplevel", path=True) or repo)
    also = [name for name in git(top, "ls-files", "-z", "-ci", "--exclude-standard", path=True).split("\0") if name and os.path.lexists(top / name)]
    for start in range(0, len(also), 500):
        git(top, "--literal-pathspecs", "add", "-f", "--", *also[start:start + 500], index=side)
    return git(repo, "write-tree", index=side)


def points(repo: Path) -> list[tuple[int, str, str, str]]:
    """(number, commit, age, label) of every savepoint, oldest first."""
    rows = git(repo, "for-each-ref", "--format=%(refname)\t%(objectname)\t%(creatordate:relative)\t%(subject)", REFS)
    found = [row.split("\t", 3) for row in rows.splitlines() if row.count("\t") == 3]
    return sorted((int(ref[len(REFS):]), sha, age, label) for ref, sha, age, label in found if ref[len(REFS):].isdigit())


def take(repo: Path, label: str, keep: int = KEEP) -> int:
    """Save the folder as it stands. The savepoint's number, or 0 when none was needed or none could be made."""
    tree, saved = tree_now(repo), points(repo)
    head = git(repo, "rev-parse", "-q", "--verify", "HEAD")
    last = saved[-1][1] if saved else head
    if not tree or (last and git(repo, "rev-parse", last + "^{tree}") == tree):
        return 0
    commit = git(repo, "commit-tree", tree, *(["-p", head] if head else []), "-m", " ".join(label.split())[:100] or "savepoint")
    number = saved[-1][0] + 1 if saved else 1
    if not commit:
        return 0
    git(repo, "update-ref", f"{REFS}{number}", commit)
    for old, *_ in saved[:max(len(saved) + 1 - keep, 0)]:
        git(repo, "update-ref", "-d", f"{REFS}{old}")
    return number if git(repo, "rev-parse", "-q", "--verify", f"{REFS}{number}") else 0


def differ(repo: Path, number: int) -> list[str]:
    """`M path` / `A path` (made since the savepoint) / `D path` (gone since) for savepoint `number` against now."""
    now = tree_now(repo)
    return git(repo, "-c", "core.quotepath=false", "diff", "--name-status", "--no-renames", f"{REFS}{number}", now).replace("\t", " ").splitlines() if now else []


def restore(repo: Path, number: int, paths: list[str]) -> list[str]:
    """Put back what savepoint `number` held. Returns the lines to print; the first says what happened."""
    if not git(repo, "rev-parse", "-q", "--verify", f"{REFS}{number}"):
        return [f"REFUSED: there is no savepoint {number}. `python save_point.py list` shows them."]
    before = take(repo, f"before restoring savepoint {number}")
    changed = [row for row in differ(repo, number) if not paths or any(row[2:] == p or row[2:].startswith(p.rstrip("/") + "/") for p in paths)]
    back = [row[2:] for row in changed if row[0] != "A"]
    for start in range(0, len(back), 200):
        git(repo, "restore", f"--source={REFS}{number}", "--worktree", "--", *back[start:start + 200])
    undo = f"Undo this with: restore {before}." if before else "The folder already matched its last savepoint, so nothing was lost."
    made = [row[2:] for row in changed if row[0] == "A"]
    return [f"restored {len(back)} file(s) to savepoint {number}. {undo}",
            *([f"left in place, made since that savepoint: {', '.join(made[:20])}" + (f" and {len(made) - 20} more" if len(made) > 20 else "")] if made else [])]


def selftest() -> int:
    import tempfile
    bad, repo = [], Path(tempfile.mkdtemp())
    bad += ["a folder that is not a repo got a savepoint"] * (take(repo, "x") != 0)
    git(repo, "init", "-q", "--template=")   # 2026-12-04: no machine template hooks in the fixture
    git(repo, "config", "core.autocrlf", "false"), git(repo, "config", "core.safecrlf", "false"), git(repo, "config", "core.hooksPath", os.devnull)
    (repo / ".gitignore").write_text("secret.env\n", encoding="utf-8")
    (repo / "a.py").write_text("one\n", encoding="utf-8")
    bad += ["a repo with no commit yet was not saved"] * (take(repo, "first prompt") != 1)
    (repo / "out").mkdir()
    (repo / "out" / "r.txt").write_text("one\n", encoding="utf-8")
    (repo / "out" / ".gitignore").write_text("r.txt\n", encoding="utf-8")
    git(repo, "add", "-A"), git(repo, "add", "-f", "out/r.txt")
    git(repo, "-c", "commit.gpgsign=false", "commit", "-q", "-m", "start")
    for ref in [row[0] for row in points(repo)]:
        git(repo, "update-ref", "-d", f"{REFS}{ref}")
    bad += ["a clean tree with no savepoint got one"] * (take(repo, "x") != 0)
    (repo / "a.py").write_text("two\n", encoding="utf-8")
    (repo / "new.txt").write_text("untracked\n", encoding="utf-8")
    (repo / "secret.env").write_text("KEY=1\n", encoding="utf-8")
    (repo / "out" / "r.txt").write_text("two\n", encoding="utf-8")
    status = git(repo, "status", "--porcelain")
    bad += ["a changed tree was not saved"] * (take(repo, "fix the\nparser " + "x" * 200) != 1)
    bad += ["the repo's own index, branch or stash was touched"] * (
        git(repo, "status", "--porcelain") != status or git(repo, "stash", "list") != "" or git(repo, "log", "--oneline").count("\n") != 0)
    bad += ["an unchanged tree was saved twice"] * (take(repo, "again") != 0)
    held = git(repo, "ls-tree", "-r", "--name-only", f"{REFS}1").splitlines()
    bad += ["an untracked file is not in the savepoint"] * ("new.txt" not in held)
    bad += ["an edit to a tracked file that .gitignore covers is not in the savepoint"] * (git(repo, "show", f"{REFS}1:out/r.txt") != "two")
    bad += ["an ignored file is in the savepoint"] * ("secret.env" in held)
    label = points(repo)[0][3]
    bad += ["the label is not the prompt on one line, cut"] * (not label.startswith("fix the parser xxx") or len(label) > 100)
    (repo / "a.py").write_text("three\n", encoding="utf-8")
    (repo / "new.txt").unlink()
    (repo / "later.txt").write_text("made later\n", encoding="utf-8")
    bad += ["a second change was not savepoint 2"] * (take(repo, "second") != 2)
    (repo / "a.py").write_text("four, never saved\n", encoding="utf-8")
    bad += ["diff does not name what changed, came and went"] * (sorted(differ(repo, 1)) != ["A later.txt", "D new.txt", "M a.py"])
    said = restore(repo, 1, [])
    bad += ["restore did not put a changed and a deleted file back"] * (
        (repo / "a.py").read_text(encoding="utf-8") != "two\n" or not (repo / "new.txt").is_file())
    bad += ["restore removed, or did not name, a file made since"] * (not (repo / "later.txt").is_file() or "later.txt" not in " ".join(said))
    bad += ["restore touched an ignored file"] * ((repo / "secret.env").read_text(encoding="utf-8") != "KEY=1\n")
    bad += ["restore did not first save the unsaved work, or did not say how to undo"] * (
        "restore 3" not in said[0] or git(repo, "show", f"{REFS}3:a.py") != "four, never saved")
    restore(repo, 3, ["a.py"])
    bad += ["a restore of one path did not undo the restore there, or reached another file"] * (
        (repo / "a.py").read_text(encoding="utf-8") != "four, never saved\n" or not (repo / "new.txt").is_file())
    bad += ["a savepoint that does not exist was restored"] * (not restore(repo, 99, [])[0].startswith("REFUSED"))
    for turn in range(6):
        (repo / "a.py").write_text(f"turn {turn}\n", encoding="utf-8")
        take(repo, f"turn {turn}", keep=3)
    numbers = [row[0] for row in points(repo)]
    bad += [f"the ring kept {numbers}, not the newest 3"] * (len(numbers) != 3 or numbers != sorted(numbers) or numbers[-1] - numbers[0] != 2)
    import shutil
    both = Path(tempfile.mkdtemp())                      # a git folder whose name ends in a space, beside one without it
    try:
        (both / "work").mkdir()
        (both / "store").mkdir()
        subprocess.run(["git", "init", "-q", "--separate-git-dir", str(both / "store "), str(both / "work")], capture_output=True, check=True)
        if sorted(os.listdir(both)) != ["store", "store ", "work"]:
            raise OSError
        (both / "work" / "a.py").write_text("one\n", encoding="utf-8")
        take(both / "work", "first prompt")
        bad += [f"the side index went to the neighbour of the git folder: {os.listdir(both / 'store')}"] * (
            bool(os.listdir(both / "store")) or not (both / "store " / "ghm-savepoint.index").is_file())
    except (OSError, subprocess.CalledProcessError):
        print("savepoint: NOT RUN here: a git folder whose name ends in a space", file=sys.stderr)
    try:                                                 # a carriage return in a checkout's name, beside one with a line feed there:
        for name in ("a\rb", "a\nb"):                    # read as text, git's answer named the neighbour (attack round 16). (A GIT
            (both / name).mkdir()                        # folder whose own name ENDS in one is no case: git 2.43 reads the
            subprocess.run(["git", "init", "-q", str(both / name)], capture_output=True, check=True)    # .git file without it.)
        if not {"a\rb", "a\nb"} <= set(os.listdir(both)):
            raise OSError
        (both / "a\rb" / "a.py").write_text("one\n", encoding="utf-8")
        take(both / "a\rb", "first prompt")
        bad += ["the side index of a checkout with a carriage return in its name went to its neighbour, or nowhere"] * (
            (both / "a\nb" / ".git" / "ghm-savepoint.index").exists() or not (both / "a\rb" / ".git" / "ghm-savepoint.index").is_file())
    except (OSError, ValueError, subprocess.CalledProcessError):
        print("savepoint: NOT RUN here: a checkout with a carriage return in its name", file=sys.stderr)
    for item in bad:
        print("  " + item)
    shutil.rmtree(both, ignore_errors=True)
    shutil.rmtree(repo, ignore_errors=True)
    print("SAVEPOINT FAILED" if bad else "SAVEPOINT OK")
    return 1 if bad else 0


def main(argv: list[str]) -> int:
    if argv[:1] == ["--selftest"]:
        return selftest()
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if argv[:1] == ["list"]:
        rows = points(Path(argv[1] if argv[1:] else "."))
        print("\n".join(f"{number:>4}  {age:<16} {label}" for number, _, age, label in rows) or "no savepoints yet")
    elif argv[:1] in (["diff"], ["restore"]) and argv[1:] and argv[1].isdigit():
        if argv[0] == "diff":
            print("\n".join(differ(Path(argv[2] if argv[2:] else "."), int(argv[1]))) or "no file differs (or there is no such savepoint)")
        else:
            print("\n".join(restore(Path("."), int(argv[1]), argv[2:])))
    elif not argv:                                           # the hook: never in the way of a prompt
        try:
            told = json.loads(sys.stdin.read() or "{}")
            told = told if isinstance(told, dict) else {}
            take(Path(told.get("cwd") or "."), f"{time.strftime('%m-%d %H:%M')} {told.get('prompt') or ''}")
        except Exception:
            pass
    else:
        print(__doc__.split("\n\n")[1])
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
