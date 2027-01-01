"""latestGHM - "are we on the newest GithubMaster, saving the most?" answered by code. No model is ever asked.

    ghm latest [<folder>]                      the answer, then the doctor's word on the folder's pieces
    python loadout/latestGHM.py --selftest

presets/everywhereGHM.py says the same line at every session start as a `systemMessage`: the owner sees it, the model
does not, so it costs no tokens. Never move it to additionalContext or plain hook output: both reach the model.

A clean clone on its default branch that is only behind is fast-forwarded. Anything else (another branch, edited files,
commits of its own) is told, never touched. A start asks the network at most once an hour; `ghm latest` always asks.
"""

from __future__ import annotations

import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

sys.dont_write_bytecode = True
HOME = Path(__file__).resolve().parents[1]
EVERY = 3600


def git(repo: Path, *args: str, timeout: int = 10) -> tuple[bool, str]:
    try:
        done = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, timeout=timeout,
                              stdin=subprocess.DEVNULL, env={**os.environ, "GIT_TERMINAL_PROMPT": "0"})
    except (OSError, subprocess.TimeoutExpired):
        return False, ""
    return done.returncode == 0, done.stdout.strip()


def fetched(repo: Path, branch: str, every: int) -> bool:
    """True when origin/<branch> is known to be fresh: asked now, or asked within `every` seconds."""
    stamp = Path(git(repo, "rev-parse", "--absolute-git-dir")[1]) / "ghm-latest.stamp"
    try:
        if every and 0 <= time.time() - stamp.stat().st_mtime < every:
            return True
    except OSError:
        pass
    ok, _ = git(repo, "fetch", "--quiet", "origin", f"+refs/heads/{branch}:refs/remotes/origin/{branch}",
                "+refs/heads/baton-hel*:refs/remotes/origin/baton-hel*",       # the jobs git holds, where there are any: a pattern may match nothing
                timeout=5 if every else 30)
    if ok:
        try:
            stamp.touch()
        except OSError:
            pass
    return ok


def version(repo: Path, every: int = 0) -> tuple[bool, str]:
    """(newest?, the words for it). Fast-forwards the one case where that can lose nothing."""
    if not (repo / ".git").exists():
        return False, "installed as a package, not checked: run `ghm update`"
    ok, named = git(repo, "symbolic-ref", "--short", "refs/remotes/origin/HEAD")
    main = named.split("/", 1)[1] if ok and "/" in named else \
        next((b for b in ("master", "main") if git(repo, "rev-parse", "--verify", "-q", f"refs/remotes/origin/{b}")[0]), "master")
    if not fetched(repo, main, every):
        return False, "could not reach GitHub, so not checked"
    commit = git(repo, "rev-parse", "--short=8", "HEAD")[1]
    ok, counts = git(repo, "rev-list", "--left-right", "--count", f"HEAD...origin/{main}")
    if not ok:
        return False, f"could not compare {commit} with origin/{main}"
    ahead, behind = map(int, counts.split())
    if not behind:
        return True, f"newest ({commit})"
    branch = git(repo, "rev-parse", "--abbrev-ref", "HEAD")[1]
    clean = git(repo, "status", "--porcelain", "--untracked-files=no") == (True, "")
    if branch == main and clean and not ahead and git(repo, "merge", "--ff-only", "--quiet", f"origin/{main}", timeout=60)[0]:
        return True, f"updated itself, {behind} commit(s), now newest ({git(repo, 'rev-parse', '--short=8', 'HEAD')[1]})"
    why = f"on branch {branch}" if branch != main else "it has edited files or commits of its own"
    return False, f"{behind} commit(s) behind, not updated ({why}): in {repo}, run `git merge origin/{main}`"


def preset(folder: Path, default: str) -> tuple[bool, str]:
    """A folder on another preset chose it (everywhereGHM moves the old defaults), so that is told, not a fault."""
    try:
        named = ((folder / ".claude" / "preset.txt").read_text(encoding="utf-8", errors="replace").splitlines() or [""])[0].strip()
    except OSError:
        named = ""
    if not named:
        return False, f"no preset in this folder (the default is {default})"
    return True, f"preset {named} ({'the default' if named == default else f'chosen here; the default is {default}'})"


def line(folder: Path, default: str, every: int = 0, repo: Path = HOME) -> str:
    (new, said), (has, which) = version(repo, every), preset(folder, default)
    return f"GHM {'OK' if new and has else 'CHECK'}: {said}; {which}"


def selftest() -> int:
    bad = []
    with tempfile.TemporaryDirectory() as tmp:
        top = Path(tmp)
        far, near = top / "far", top / "near"

        def run(repo: Path, *args: str) -> None:
            subprocess.run(["git", "-C", str(repo), "-c", "user.name=t", "-c", "user.email=t@t", "-c", "commit.gpgsign=false",
                            "-c", f"core.hooksPath={top / 'no-hooks'}", *args], check=True, capture_output=True)

        def commit(repo: Path, text: str) -> None:
            (repo / "a.txt").write_text(text, encoding="utf-8")
            run(repo, "add", "a.txt")
            run(repo, "commit", "-qm", text)

        def want(what: str, got: tuple, good: bool, words: str) -> None:
            if got[0] != good or words not in got[1]:
                bad.append(f"{what}: {got}")

        far.mkdir()
        run(far, "init", "-q", "--template=", "-b", "master")
        commit(far, "one")
        run(top, "clone", "-q", "--template=", str(far), str(near))
        want("a current clone", version(near), True, "newest")
        commit(far, "two")
        want("asked again within the hour", version(near, EVERY), True, "newest")
        run(far, "branch", "baton-held")
        want("a clean clone behind", version(near), True, "updated itself, 1 commit")
        bad += ["the fast-forward did not land"] * ((near / "a.txt").read_text(encoding="utf-8") != "two")
        bad += ["the jobs git holds did not come along"] * (not git(near, "rev-parse", "-q", "--verify", "refs/remotes/origin/baton-held")[0])
        commit(far, "three")
        (near / "a.txt").write_text("mine", encoding="utf-8")
        want("an edited clone", version(near), False, "edited files")
        bad += ["an edited file was touched"] * ((near / "a.txt").read_text(encoding="utf-8") != "mine")
        (near / "a.txt").write_text("two", encoding="utf-8")
        run(near, "checkout", "-qb", "work")
        want("a work branch behind", version(near), False, "on branch work")
        run(near, "remote", "set-url", "origin", str(top / "gone"))
        want("no remote", version(near), False, "could not reach")
        want("a package", version(top), False, "ghm update")
        want("no preset", preset(near, "keel"), False, "no preset")
        (near / ".claude").mkdir()
        (near / ".claude" / "preset.txt").write_text("spark-long\n[]\n", encoding="utf-8")
        want("a chosen preset", preset(near, "keel"), True, "spark-long (chosen here; the default is keel)")
        want("the default preset", preset(near, "spark-long"), True, "(the default)")
        bad += ["one doubt did not read CHECK"] * (not line(near, "keel", repo=near).startswith("GHM CHECK"))
    print("\n".join(bad) if bad else "latestGHM selftest: ok")
    return 1 if bad else 0


def main(args: list[str]) -> int:
    if args[:1] == ["--selftest"]:
        return selftest()
    if len(args) > 1 or any(a.startswith("-") for a in args):
        print(__doc__)
        return 0 if args[0] in ("-h", "--help") else 2
    folder = Path(args[0] if args else ".").resolve()
    if not folder.is_dir():
        print(f"REFUSED: {folder} is not a folder")
        return 2
    sys.path.insert(0, str(HOME / "loadout" / "presets"))
    import everywhereGHM
    said = line(folder, everywhereGHM.DEFAULT)
    print(said, flush=True)
    code = subprocess.run([sys.executable, "-B", str(HOME / "loadout" / "doctorGHM.py"), str(folder)]).returncode
    return code or int(not said.startswith("GHM OK"))


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
