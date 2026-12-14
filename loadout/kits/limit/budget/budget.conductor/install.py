"""budget.conductor: Conductor: attributes the usage-saving hooks' footprints in the session transcript, one owner meter line per Stop, and at most one cross-saver tip per reply.

Why: each usage-saving hook acts alone and none says what it saved. The conductor reads the footprints they already
leave in the session transcript and gives the owner one line per reply: what each saver saved this session (sized
from the numbers a saver prints itself, else bytes/4 marked "~"), and at most one cross-saver tip.
Cost every session: no bytes at start; one Stop hook run per reply that reads the whole transcript (about 0.1 s on a
1.9 MB transcript, measured on this session) and writes .claude/state/conductor.json.
Measured: not measured as a bench row; its --selftest covers each traced saver, each tip, and "nothing acted -> silent".
The hook itself is budget_conductor.py beside this file, built on loadout/kits/hookkit.py; its selftest is the proof.

    python -B install.py <repo>          copies budget_conductor.py and hookkit.py to .claude/hooks/, wires the hooks
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, "budget_conductor.py", {'Stop': ''}, "--hook")


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("budget.conductor installed")
