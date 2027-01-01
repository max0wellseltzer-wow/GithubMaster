"""cache.startpack: one SessionStart entry that runs the start hooks listed in .claude/startpack.txt in parallel and
gives back one deduped, stable-first, byte-capped packet, logging each hook's bytes and ms to ~/.githubmaster/startbytes.tsv.

Why: this repo fired 16 SessionStart hooks (workshop/research/2026-12-18_full-use/IDEAS.md, ideas #1, #2, #3, #13, #47):
16 Python starts and 16 blocks of start text that every turn re-reads, with nothing deduping, ordering or counting them.
Cost every session: one hook run at SessionStart plus the hooks it lists (in parallel); the packet is at most
GHM_STARTPACK_CAP bytes (6000). Measured: throwaway clone of GithubMaster, 2026-12-18 (build-A.md): the numbers are there.
The hook itself is cache_startpack.py beside this file, built on loadout/kits/hookkit.py; its selftest is the proof.

    python -B install.py <repo>          copies cache_startpack.py and hookkit.py to .claude/hooks/, wires SessionStart
    python -B install.py --selftest
Then move the repo's other SessionStart hooks into .claude/startpack.txt (`cache_startpack.py adopt <repo>` prints it).
"""

import sys
from pathlib import Path

sys.path.insert(0, str(next(p for p in Path(__file__).resolve().parents if p.name == "loadout")))
from plain_install import installer  # noqa: E402

install = installer(__file__, "cache_startpack.py", {'SessionStart': ''}, "--hook")


def selftest() -> int:
    return install.selftest()


if __name__ == "__main__":
    install.main(__doc__)
