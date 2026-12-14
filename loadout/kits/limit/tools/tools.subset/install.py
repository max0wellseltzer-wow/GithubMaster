"""tools.subset: wires tools_subset.py as a SubagentStart hook, with hookkit beside it.
Card 226 of breed batch 03; bred from tools.lean x subagent-loadout-trim (trim what each worker is offered).

    python <GithubMaster>/loadout/kits/limit/tools/tools.subset/install.py <repo>

Each spawned worker gets one line of context naming the tools its prompt points at (the core four when none).
Never a block. Cost every session: one hook run per spawn, about 120 bytes. Measured: not measured.
Safe to run again. The script's --selftest is the proof.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.kit(HERE, Path(repo), "tools_subset.py", {"SubagentStart": ""}, "--hook")


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("tools.subset installed")
