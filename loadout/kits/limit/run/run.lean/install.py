"""run.lean: a command that runs one task as a headless Claude session that starts small (leanp.py).

    python <GithubMaster>/loadout/kits/limit/run/run.lean/install.py <repo>
    python install.py --selftest

Copies leanp.py to <repo>/.claude/bin/leanp.py. Then, from the repo: python .claude/bin/leanp.py [--read] "task".
For batch work, bench runs and side questions whose answer is a line: it prints only the answer.
Why (wave 7, 2026-11-25, headless haiku in GithubMaster, 5 tasks with known answers, list-price $ per run, each arm
against the same repo's default session): no setting sources (no hooks, plugins, MCP), no skill or slash listing,
a 3-sentence system prompt, Bash only: -81%, 15/15 right (first 3 runs of 5 a task; the full table is in ticket 22).
The default system prompt kept, the same cuts: -75%. Read tools instead of Bash only: -70%.
Single parts alone: skill/slash listing off -42%, no setting sources -34%, Max's KERNEL appended +9%.
Not measured: long tasks, edits, tasks that need a skill, web or MCP (this runner has none of them).
Safe to run again: a leanp.py already there with other text is left as it is and said.
"""
from __future__ import annotations

import shutil
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent


def install(repo: Path) -> str:
    dest = Path(repo).resolve() / ".claude" / "bin"
    dest.mkdir(parents=True, exist_ok=True)
    target, source = dest / "leanp.py", HERE / "leanp.py"
    if target.is_file() and target.read_text(encoding="utf-8") != source.read_text(encoding="utf-8"):
        return f"kept       {target} (it differs from this piece's; not overwritten)"
    shutil.copyfile(source, target)
    return f"command    {target}"


def selftest() -> int:
    with tempfile.TemporaryDirectory() as t:
        repo = Path(t)
        assert install(repo).startswith("command") and (repo / ".claude" / "bin" / "leanp.py").is_file()
        assert install(repo).startswith("command")                                   # same text: refreshed
        (repo / ".claude" / "bin" / "leanp.py").write_text("mine")
        assert install(repo).startswith("kept") and (repo / ".claude" / "bin" / "leanp.py").read_text() == "mine"
    sys.path.insert(0, str(HERE))
    import leanp
    leanp.selftest()
    print("selftest ok")
    return 0


if __name__ == "__main__":
    a = sys.argv[1:]
    if a == ["--selftest"]:
        sys.exit(selftest())
    if not a or a[0].startswith("--"):
        sys.exit(__doc__)
    print(install(Path(a[0])))
