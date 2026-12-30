"""Pre-merge hygiene: what in each repo a merge from commits alone would miss. Reads git only; changes nothing.

    python -S -B hygiene.py <repo> [<repo> ...]
    python -S -B hygiene.py --selftest

Prints one block per repo: each held item (uncommitted, stash, branch, worktree), or `clean`. Exit 1 when any
repo holds work. The list is mergeGHM.held(), the same one the merge planner refuses on, so the two never disagree.
"""

from __future__ import annotations

import os
import subprocess
import sys
import tempfile
from pathlib import Path

LOADOUT = Path(__file__).resolve().parents[3]
sys.dont_write_bytecode = True
sys.path.insert(0, str(LOADOUT))
import mergeGHM  # noqa: E402


def block(repo: Path) -> tuple[str, int]:
    held = mergeGHM.held(repo.resolve())
    if not held:
        return f"{repo}: clean", 0
    return f"{repo}: {len(held)} held item(s)\n" + "\n".join("  " + item for item in held), len(held)


def selftest() -> int:
    os.environ.update(GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1")   # fixtures answer to no machine's git config (2026-12-24)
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
        (repo / ".git" / "HEAD").write_text("not a repo", encoding="utf-8")
        lost_text, lost_count = block(repo)
        checks = [
            ("a repo git cannot read is not clean", lost_count == 1 and "unreadable" in lost_text),
            ("a fresh commit with nothing held is clean", clean_count == 0 and clean_text.endswith("clean")),
            ("a stash is held", stashed_count >= 1 and "stash" in stashed_text),
        ]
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
    return 1 if total else 0


if __name__ == "__main__":
    sys.exit(main())
