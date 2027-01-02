"""borrow.tools: `ghm borrow JOB INPUT` in a repo's own folder, so a session there can use 52 outside tools through one door.

    python <GithubMaster>/loadout/kits/reflex/borrow/borrow.tools/install.py <repo>

Why: 52 open source AI projects were studied for GithubMaster (2027-01-01). Most are not worth installing for good and some
are for one job a month. This asks by job, not by name: it picks a tool that can run on this computer, tries the next when
one fails, and remembers which answered.
What it adds: borrow_tools.py and cards.jsonl (the tools, their pinned versions and what each needs) in .claude/bin/. No hook.
It downloads nothing without --get, sends nothing of yours away without --send, and never holds a key: a card only names
the variable a tool reads.
Cost every session: 0 bytes, no process. Safe to run again.
"""

import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    repo = Path(repo).resolve()
    settings_merge.sound(repo)
    there = repo / ".claude" / "bin"
    there.mkdir(parents=True, exist_ok=True)
    for name in ("borrow_tools.py", "cards.jsonl"):
        shutil.copyfile(HERE / name, there / name)


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("borrow.tools installed: python .claude/bin/borrow_tools.py")
