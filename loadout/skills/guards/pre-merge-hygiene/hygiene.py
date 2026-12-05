"""Pre-merge hygiene: what in each repo a merge from commits alone would miss. Reads git only; changes nothing.

    python -S -B hygiene.py <repo> [<repo> ...]
    python -S -B hygiene.py --selftest

Prints one block per repo: each held item (uncommitted, stash, branch, worktree), or `clean`. Exit 1 when any
repo holds work; exit 2 (ERROR line) when a path is missing or not a git repo. The list is mergeGHM.held(), the same one the merge planner refuses on, so the two never disagree.
"""

from __future__ import annotations

import subprocess
import sys
import tempfile
from pathlib import Path

LOADOUT = Path(__file__).resolve().parents[3]
sys.dont_write_bytecode = True
sys.path.insert(0, str(LOADOUT))
import mergeGHM  # noqa: E402


def block(repo: Path) -> tuple[str, int]:
    probe = subprocess.run(["git", "-C", str(repo), "rev-parse", "--is-inside-work-tree"], capture_output=True, text=True) \
        if repo.is_dir() else None
    if probe is None or probe.returncode != 0:
        why = "path does not exist or is not a folder" if probe is None else "not a git repo"
        return f"{repo}: ERROR unknown, {why}", 1
    held = mergeGHM.held(repo.resolve())
    if not held:
        return f"{repo}: clean", 0
    return f"{repo}: {len(held)} held item(s)\n" + "\n".join("  " + item for item in held), len(held)


def selftest() -> int:
    with tempfile.TemporaryDirectory() as tmp:
        repo = Path(tmp)
        git = lambda *args: subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True)
        git("init", "-q")
        git("config", "user.email", "t@t")
        git("config", "user.name", "t")
        (repo / "a.txt").write_text("one", encoding="utf-8")
        git("add", "a.txt")
        git("commit", "-qm", "first")
        clean_text, clean_count = block(repo)
        (repo / "a.txt").write_text("two", encoding="utf-8")
        git("stash", "-q")
        stashed_text, stashed_count = block(repo)
        checks = [
            ("a fresh commit with nothing held is clean", clean_count == 0 and clean_text.endswith("clean")),
            ("a stash is held", stashed_count >= 1 and "stash" in stashed_text),
        ]
        ran = lambda path: subprocess.run([sys.executable, "-B", __file__, str(path)], capture_output=True, text=True)
        git("stash", "drop", "-q")
        git("branch", "-M", "main")
        clean_run = ran(repo)
        checks.append(("a clean repo exits 0 and says clean", clean_run.returncode == 0 and clean_run.stdout.strip().endswith("clean")))
        (repo / "a.txt").write_text("three", encoding="utf-8")
        dirty_text, dirty_count = block(repo)
        checks.append(("an uncommitted change is held", dirty_count == 1 and "uncommitted   a.txt" in dirty_text))
        dirty_run = ran(repo)
        checks.append(("a held repo exits 1", dirty_run.returncode == 1 and "1 held item(s)" in dirty_run.stdout))
        git("checkout", "-q", "--", "a.txt")
        git("checkout", "-q", "-b", "side")
        (repo / "b.txt").write_text("b", encoding="utf-8")
        git("add", "b.txt")
        git("commit", "-qm", "side")
        git("checkout", "-q", "main")
        branch_text, branch_count = block(repo)
        checks.append(("a branch with commits main lacks is held",
                       branch_count == 1 and "branch        side has 1 commits that main lacks" in branch_text))
        git("branch", "-D", "side")
        wt = Path(tempfile.mkdtemp()) / "wt-out"
        git("worktree", "add", "-q", str(wt), "-b", "wtb")
        wt_text, wt_count = block(repo)
        checks.append(("an extra worktree is held", wt_count == 1 and f"worktree      {wt.resolve()}" in wt_text))
        git("worktree", "remove", "--force", str(wt))
        git("branch", "-D", "wtb")
        checks.append(("held items gone: clean again", block(repo)[1] == 0))
        # a path git cannot read is UNKNOWN, never clean: ERROR line, exit 2
        with tempfile.TemporaryDirectory() as plain:
            plain_text, _ = block(Path(plain))
            checks.append(("a non-repo folder reports ERROR, not clean", "ERROR" in plain_text and "clean" not in plain_text))
            plain_run = ran(plain)
            checks.append(("a non-repo folder exits 2", plain_run.returncode == 2 and "ERROR" in plain_run.stdout))
            gone = Path(plain) / "nope"
            gone_run = ran(gone)
            checks.append(("a missing path exits 2 with ERROR", gone_run.returncode == 2 and "ERROR" in gone_run.stdout
                           and "clean" not in gone_run.stdout))
        checks.append(("a real clean repo still reports clean", block(repo)[0].endswith("clean") and ran(repo).returncode == 0))
        bad = [name for name, ok in checks if not ok]
        print("selftest:", "PASS" if not bad else "FAIL " + ", ".join(bad))
        return 1 if bad else 0


def main() -> int:
    if "--selftest" in sys.argv:
        return selftest()
    if len(sys.argv) < 2:
        print(__doc__)
        return 2
    texts, total = [], 0
    for arg in sys.argv[1:]:
        text, count = block(Path(arg))
        texts.append(text)
        total += count
    print("\n".join(texts))
    if any(": ERROR " in t for t in texts):
        return 2
    return 1 if total else 0


if __name__ == "__main__":
    sys.exit(main())
