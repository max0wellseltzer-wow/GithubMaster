"""mainpush.githook: refuse a push to main or master as a plain git pre-push hook, for a person, a script or another AI tool.

Why: mainpush.refuse reads the command a Claude Code session is about to run, so a push from a terminal, a script or
another tool met no guard at all. Git itself tells a pre-push hook the exact remote ref, so this reads that and asks
mainpush.refuse's own `target` and `TRUNKS`: one list of trunks, nothing copied. Not a wall: `git push --no-verify` skips
every git hook, and the page says so where it refuses.

    python -B install.py <repo>          adds; safe to run twice; a folder that is no git checkout is told and left alone
    python -B mainpush_githook.py --selftest     a real push to a real bare remote: main refused, a branch let through,
                                         a hook that is not ours left alone

What it adds to a workspace: mainpush_githook.py, mainpush_refuse.py and hookkit.py in <git folder>/ghm-githooks/ (inside
.git, never tracked) and one `pre-push` hook in the folder git runs hooks from. It writes nothing into the work tree,
replaces no hook, and where git runs hooks from the work tree (core.hooksPath=.githooks) it says so and leaves it to the
owner. Cost every session: 0 at start, no Claude Code hook; one process per `git push`. Measured: not measured (it is no
part of a session).
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
G = next(p for p in HERE.parents if p.name == "loadout")
sys.path.insert(0, str(G))
import settings_merge  # noqa: E402


def install(repo: Path) -> str:
    """The pre-push hook written, or one line saying why it was left alone."""
    return settings_merge.git_hook(repo, "pre-push", [HERE / "mainpush_githook.py", HERE.parent / "mainpush.refuse" / "mainpush_refuse.py"])


if __name__ == "__main__":
    print(install(settings_merge.repo_arg(sys.argv[1:], __doc__)))
