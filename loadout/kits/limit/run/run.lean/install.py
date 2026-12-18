"""run.lean: a command that runs one task as a headless Claude session that starts small (leanp.py).

    python <GithubMaster>/loadout/kits/limit/run/run.lean/install.py <repo>
    python install.py --selftest

Copies leanp.py to <repo>/.claude/bin/leanp.py. Then, from the repo: python .claude/bin/leanp.py [--read] "task".
For batch work, bench runs and side questions whose answer is a line: it prints only the answer.
Why (wave 7, 2026-11-25, headless haiku in GithubMaster, 5 tasks with known answers x 5 runs, list-price $ per run,
each arm against the same repo's default session; runs that hit the account's weekly limit or timed out are left
out, not counted wrong): this runner's flags -81%, 19/20 right (one wrong piece name on t4); the same cuts without
the deny rules -81%, 25/25. The default system prompt kept, the same cuts: -77% 25/25. Read tools instead of Bash
only: -68% 25/25. Single parts alone: skill/slash listing off -45%, no setting sources -35%, Max's KERNEL
appended +9%. On sonnet the same cuts: $0.0093 against $0.0633 a run on t1 (-85%). The full table is in ticket 22.
Not measured: long tasks, edits, tasks that need a skill, web or MCP (this runner has none of them).
Safe to run again: a leanp.py already there with other text is left as it is and said.
"""
from __future__ import annotations

import hashlib
import shutil
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def install(repo: Path) -> str:
    """A copy this piece wrote and nobody changed since is upgraded (its hash is kept beside it); a changed one is kept."""
    if not Path(repo).is_dir():                # a mistyped path, or `--help` taken for one, is not made
        raise SystemExit(f"REFUSED: {repo} is not a folder. Nothing was written.\nusage:\n"
                         + "\n".join(line for line in (__doc__ or "").splitlines() if line.startswith("    python ")))
    dest = Path(repo).resolve() / ".claude" / "bin"
    dest.mkdir(parents=True, exist_ok=True)
    target, source, mark = dest / "leanp.py", HERE / "leanp.py", dest / "leanp.py.sha256"
    wrote = mark.read_text(encoding="utf-8").split() if mark.is_file() else []
    if target.is_file() and sha(target) != sha(source) and sha(target) not in wrote:
        return f"kept       {target} (it differs from this piece's and from every copy it wrote; not overwritten)"
    shutil.copyfile(source, target)
    mark.write_text(sha(source) + "\n", encoding="utf-8")
    return f"command    {target}"


def selftest() -> int:
    with tempfile.TemporaryDirectory() as t:
        repo = Path(t)
        assert install(repo).startswith("command") and (repo / ".claude" / "bin" / "leanp.py").is_file()
        assert install(repo).startswith("command")                                   # same text: refreshed
        (repo / ".claude" / "bin" / "leanp.py").write_text("mine")
        assert install(repo).startswith("kept") and (repo / ".claude" / "bin" / "leanp.py").read_text() == "mine"
        (repo / ".claude" / "bin" / "leanp.py").write_text("old piece text")                   # an older copy it wrote
        (repo / ".claude" / "bin" / "leanp.py.sha256").write_text(sha(repo / ".claude" / "bin" / "leanp.py"))
        assert install(repo).startswith("command") and sha(repo / ".claude/bin/leanp.py") == sha(HERE / "leanp.py")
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
