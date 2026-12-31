"""Install the coroner at session start: a new session is told how the last one here died, once.

    python <GithubMaster>/loadout/checks/coroner/coroner.base/install.py <repo>
    python install.py --selftest

One SessionStart hook that runs loadout/coronerGHM.py --start on the workspace. It acts on a fresh start only
(not resume, compact or clear), reads the previous session's transcript and prints a line for each cause of death
(cut off mid-action, a usage limit, failing calls, a question left unanswered, edits left uncommitted), each with
a needle. A session that ended cleanly costs nothing: it prints nothing. It never blocks a session from starting.
Nothing is copied into the workspace: the hook runs the coroner where GithubMaster keeps it. Stacks on anything.
Cost per session: 0 bytes after a clean end; not measured beyond that.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
G = HERE.parents[2]
sys.path.insert(0, str(G))
import settings_merge  # noqa: E402
import startproof  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.start_hook(Path(repo).resolve(), G / "coronerGHM.py")


def selftest() -> int:
    def left(repo, home, _env):                 # the last session ended on a question nobody answered
        import json
        import os
        import re
        folder = home / ".claude" / "projects" / re.sub(r"[^A-Za-z0-9]", "-", str(repo))
        folder.mkdir(parents=True)
        rows = [{"type": role, "timestamp": "2026-12-01T10:00:00Z", "message": {"role": role, "content": [{"type": "text", "text": text}]}}
                for role, text in (("user", "please fix the parser"), ("assistant", "I changed it. Which file do you want?"))]
        (folder / "aaaa1111.jsonl").write_text("\n".join(json.dumps(row) for row in rows), encoding="utf-8")
        os.utime(folder / "aaaa1111.jsonl", (1_700_000_000, 1_700_000_000))
    return startproof.proof(G / "coronerGHM.py", "unanswered", left)


if __name__ == "__main__":
    if "--selftest" in sys.argv:
        sys.exit(selftest())
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("coroner.base installed")
