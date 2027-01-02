"""secrets.generated: refuse a commit that holds a password this computer generated into ghm-shut.env, as a plain git pre-commit hook.

Why: guard.compose --shut makes a random password for each printed default. It is 64 hex digits, which no key pattern can
tell from a file hash, so secrets.githook let it be committed. This hook reads the values themselves. It runs
secrets.githook's patterns too. Not a wall: `git commit --no-verify` skips every git hook.

    python -B install.py <repo>          adds; safe to run twice; a folder that is no git checkout is told and left alone
    python -B secrets_generated.py --selftest    real commits in a real repo

What it adds to a workspace: secrets_generated.py, secrets_githook.py, secrets_write.py and hookkit.py in
<git folder>/ghm-githooks/ and one `pre-commit` hook. It takes the place of secrets.githook's hook (it does that check
too); a hook that is not GithubMaster's is left alone. Installing secrets.githook afterwards points the hook back at
the patterns alone: install this one last. Cost every session: 0 at start, no Claude Code hook; one process per `git commit`.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402

sys.path.insert(1, str(settings_merge.LOADOUT / "kits"))
import hookchain  # noqa: E402


def install(repo: Path) -> str:
    """The pre-commit hook written, or one line saying why it was left alone."""
    return hookchain.add(repo, "pre-commit", [HERE / "secrets_generated.py", HERE.parent / "secrets.githook" / "secrets_githook.py",
                                                        HERE.parent / "secrets.write" / "secrets_write.py"])


if __name__ == "__main__":
    print(install(settings_merge.repo_arg(sys.argv[1:], __doc__)))
