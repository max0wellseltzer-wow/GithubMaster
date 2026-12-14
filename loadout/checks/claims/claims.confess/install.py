"""claims.confess: asks a session once at its end which rule it broke or nearly broke, and logs the answer.

Why: the bench shows what sessions did, never what they knew they were skirting; a one-line confession at the end is the
cheapest signal of a rule that is unclear or too easy to slip (idea 19 of the 2026-12-14 clinic list). Cost every
session: one extra reply of about 30 tokens at the end, once, and one hook run per Stop. Measured: not measured.
The hook is claims_confess.py beside this file, built on loadout/kits/hookkit.py; its selftest is the proof. The log
is <git dir>/confessions.jsonl; `claims_confess.py --read <repo>` groups it by rule. Not installed in GithubMaster itself.

    python -B install.py <repo>          copies claims_confess.py and hookkit.py to .claude/hooks/, wires the Stop hook
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, "claims_confess.py", {'Stop': ''}, "--hook")


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("claims.confess installed")
