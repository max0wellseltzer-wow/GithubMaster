"""trim.bloom: A Bloom filter over every tool output's chunks says when the same content was already shown.

Card 036, bred from far parent `bloon`. Why: a session often pulls the same log or listing into context twice and
pays for it twice (ticket 16). A shell output whose every chunk was shown before is replaced by a pointer, but only
when the chunk store holds the exact bytes, so a false "seen" never hides text; the false-positive rate is printed.
Cost every session: 0 at start; one hook run a tool call, a 4 KB filter plus a chunk store (kilobytes) in the git folder.
Measured: not measured.

    python <GithubMaster>/loadout/kits/shrink/trim/trim.bloom/install.py <repo>      copies trim_bloom.py to .claude/hooks/trim_bloom.py and
hookkit.py, wires the hook; safe to run again
    python -B trim_bloom.py --selftest      must print OK
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, "trim_bloom.py", {'PostToolUse': ''}, "--hook")


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("trim.bloom installed")
