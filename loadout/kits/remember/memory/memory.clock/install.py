"""A commit clock for memory files: a fact names the commit it was set at, and git says what was believed when.

    python <GithubMaster>/loadout/kits/remember/memory/memory.clock/install.py <repo>
    python install.py --selftest

What: copies memory_clock.py to .claude/hooks/ (a tool a session or a pre-commit runs, never a hook) and denies
edits to it. `check <file>` fails on a fact line `[id] value @<commit>; was OLD @<commit> because WHY` whose
commit is not in the repo, whose id is there twice, or that names no commit; `asof <file> <commit>` prints the
file as it stood then. Why: a memory file is rewritten in place, so "what did we believe at that commit" and
"is this fact newer than that code" are otherwise answered by reading old transcripts; with the clock they are
one git call, and a fact pointing at a commit git does not hold is caught instead of trusted (one amended or
rebased away still passes until git prunes it).
Cost every session: 0 bytes read at start, 0 hook runs. A check is one git process per file.
Quality floor: on its selftest repo (three commits) a valid file passes and each of a missing commit, a twice
written id, a fact with no commit, a branch name for a commit, a fact after a byte order mark or a bullet and a
file not UTF-8 fails; asof is git show's bytes, unchanged, also for a file since deleted. Any miss is a failure.
Not measured on the bench. Needs git and a git repo; stacks on anything. Safe to run again.
"""

import argparse
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(next(p for p in HERE.parents if p.name == "loadout")), str(HERE)]
import settings_merge  # noqa: E402
import memory_clock  # noqa: E402

FILE = ".claude/hooks/memory_clock.py"


def install(repo: Path) -> None:
    repo = Path(repo).resolve()
    if not repo.is_dir() or memory_clock.git(repo, "rev-parse", "--git-dir").returncode:
        raise SystemExit(f"REFUSED: memory.clock needs a git repo, and {repo} is not one. Nothing written.")
    settings_merge.repo_folder(repo)
    if memory_clock.selftest():                              # a tool that fails its own test is never installed
        raise SystemExit("REFUSED: memory.clock failed its selftest. Nothing written.")
    (repo / FILE).parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(HERE / "memory_clock.py", repo / FILE)
    settings_merge.merge(repo, deny=[f"Edit({FILE})", f"Write({FILE})"])


def selftest() -> int:
    import os
    import tempfile
    failed, plain, repo = memory_clock.selftest(), Path(tempfile.mkdtemp()), Path(tempfile.mkdtemp())
    memory_clock.git(repo, "init", "-q")
    old, os.environ["GIT_DIR"] = os.environ.get("GIT_DIR"), str(repo / ".git")   # planted: a git hook's environment
    try:
        install(plain)                                       # planted: a folder that is not a git repo
        failed = print("  a folder that is not a git repo was installed into") or 1
    except SystemExit:
        failed |= any(plain.iterdir()) and (print("  the refusal wrote files first") or 1)
    os.environ.pop("GIT_DIR") if old is None else os.environ.update(GIT_DIR=old)
    install(repo)
    install(repo)
    settings = (repo / ".claude" / "settings.json").read_text(encoding="utf-8")
    if not (repo / FILE).is_file() or settings.count(f"Edit({FILE})") != 1:
        failed = print("  two installs did not leave one tool and one deny rule") or 1
    print("MEMORY CLOCK INSTALL FAILED" if failed else "MEMORY CLOCK INSTALL OK (refuses a non-repo; twice is once)")
    return 1 if failed else 0


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Install the commit clock for memory files.")
    parser.add_argument("repo", nargs="?", type=Path)
    parser.add_argument("--selftest", action="store_true")
    args = parser.parse_args()
    if args.selftest:
        sys.exit(selftest())
    if not args.repo:
        parser.error("name the repo to install into")
    install(args.repo)
    print("memory.clock installed")
