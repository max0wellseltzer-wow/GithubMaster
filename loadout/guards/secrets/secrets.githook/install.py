"""secrets.githook: refuse a commit whose staged lines hold a private key or a cloud or API token, as a plain git pre-commit hook.

Why: secrets.write reads what a Claude Code session is about to write, so text a person typed, a script generated or
another AI tool wrote met no guard before `git commit`. This reads the lines being committed and asks secrets.write's own
`kind`: one list of patterns, nothing copied. Not a wall: `git commit --no-verify` skips every git hook.

    python -B install.py <repo>          adds; safe to run twice; refuses before writing if the folder is no git checkout
    python -B secrets_githook.py --selftest      a real commit in a real repo: a staged token refused and never echoed, a clean
                                         commit and the removal of a token let through, a hook that is not ours left alone

What it adds to a workspace: secrets_githook.py, secrets_write.py and hookkit.py in <git folder>/ghm-githooks/ (inside
.git, never tracked) and one `pre-commit` hook in the folder git runs hooks from. It writes nothing into the work tree,
replaces no hook (git runs one pre-commit: where the gate's `--commits` already put one, this says so and leaves it), and
where git runs hooks from the work tree (core.hooksPath=.githooks) it leaves that to the owner. Cost every session: 0 at
start, no Claude Code hook; one process per `git commit`. Measured: not measured (it is no part of a session).
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
G = next(p for p in HERE.parents if p.name == "loadout")
sys.path.insert(0, str(G))
import settings_merge  # noqa: E402


def install(repo: Path) -> str:
    """The pre-commit hook written, or one line saying why it was left alone."""
    return settings_merge.git_hook(repo, "pre-commit", [HERE / "secrets_githook.py", HERE.parent / "secrets.write" / "secrets_write.py"])


if __name__ == "__main__":
    print(install(settings_merge.repo_arg(sys.argv[1:], __doc__)))
