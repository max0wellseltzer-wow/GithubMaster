"""trim.agebin: wires trim_agebin.py as a PostToolUse hook (Bash, Read, Grep) and a UserPromptSubmit hook (turn count).
Card 221 of breed batch 03; bred from trim.same x telephoto-compression (the older the first copy, the more a pointer saves).

    python <GithubMaster>/loadout/kits/shrink/trim/trim.agebin/install.py <repo>

The output table and turn count live in the git folder. Cost every session: one hook run per Bash, Read or Grep call
(about 3 ms) and one per prompt; a table read and write each. Measured: not measured.
Safe to run again. The script's --selftest is the proof.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.kit(HERE, Path(repo), "trim_agebin.py",
                       {"PostToolUse": "Bash|Read|Grep", "UserPromptSubmit": ""}, "--hook")


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("trim.agebin installed")
