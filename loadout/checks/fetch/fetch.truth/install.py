"""fetch.truth: one command that fetches a page and says ok, blocked, refused, flagged or failed (truth_fetch.py).

    python <GithubMaster>/loadout/checks/fetch/fetch.truth/install.py <repo>

Copies truth_fetch.py and the three pieces it is bred from (guard_blockpage.py, guard_injection.py, secrets_write.py,
with kits/hookkit.py) to .claude/hooks/ and wires no hook: run it as
`python .claude/hooks/truth_fetch.py <URL>`. Safe to run again.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
LOADOUT = next(p for p in HERE.parents if p.name == "loadout")
sys.path.insert(0, str(LOADOUT))
import settings_merge  # noqa: E402

PARTS = (("guards/guard/guard.blockpage", "guard_blockpage.py"), ("guards/guard/guard.injection", "guard_injection.py"),
         ("guards/secrets/secrets.write", "secrets_write.py"), ("kits", "hookkit.py"))


def install(repo: Path) -> None:
    settings_merge.place(HERE, repo, "truth_fetch.py")
    for folder, name in PARTS:
        settings_merge.place(LOADOUT / folder, repo, name)


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("fetch.truth installed: python .claude/hooks/truth_fetch.py <URL>")
