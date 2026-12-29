"""rebuild.near: a second version of a file, or a package named after one that is there, is put to the owner first (rebuild_near.py).

    python <GithubMaster>/loadout/guards/rebuild/rebuild.near/install.py <repo>

Silent when the owner's own words in the session name the new thing. It refuses nothing: the owner says yes or no.
Why: `parser_v2.py` beside `parser.py` is how a repo grows two of everything, and the pieces that saw it needed a graph
(dupes.graph) or asked about every new package (rebuild.notice).
Cost every session: no bytes at start; one PreToolUse run on Write, Bash and PowerShell, silent when clean.
Measured: workshop/research/2026-12-27_core/README.md (what it would ask in installed packages).
Copies the script and kits/hookkit.py to .claude/hooks/. Stacks on anything.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, "rebuild_near.py", {"PreToolUse": "Write|Bash|PowerShell"}, "--hook")


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("rebuild.near installed")
