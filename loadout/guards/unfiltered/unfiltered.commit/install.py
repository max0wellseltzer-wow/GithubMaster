"""unfiltered.commit: refuse a commit whose staged lines hold a placeholder where protected code belongs.

Why: a tool that hides code from a model by writing `BLOCK_<8 hex>` over it in the file on disk (agent-skills'
simplify-ignore hook does) puts the code back only when the session stops. A commit made before that holds the
placeholder instead of the code. secrets.githook does not look for it and the hiding tool does not watch git. Not a wall:
`git commit --no-verify` skips every git hook, and `git stash` runs none.

    python -B install.py <repo>          adds; safe to run twice; a folder that is no git checkout is told and left alone
    python -B unfiltered_githook.py --selftest   a real commit in a real repo: a placeholder refused, the code let through

What it adds to a workspace: unfiltered_githook.py and hookkit.py in <git folder>/ghm-githooks/ and one `pre-commit` hook.
It replaces no hook: where secrets.githook or the gate already put a pre-commit there, this says so, and the line it
names goes into that hook by hand. Cost every session: 0 at start; one process per `git commit`.
Idea of the placeholder from addyosmani/agent-skills hooks/simplify-ignore.sh (MIT).
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
G = next(p for p in HERE.parents if p.name == "loadout")
sys.path.insert(0, str(G))
import settings_merge  # noqa: E402

sys.path.insert(1, str(settings_merge.LOADOUT / "kits"))
import hookchain  # noqa: E402


def install(repo: Path) -> str:
    """The pre-commit hook written, or one line saying why it was left alone."""
    return hookchain.add(repo, "pre-commit", [HERE / "unfiltered_githook.py"])


if __name__ == "__main__":
    print(install(settings_merge.repo_arg(sys.argv[1:], __doc__)))
