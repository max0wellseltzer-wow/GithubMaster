"""budget.deck: wire a repo to Deck, Max's program that runs many Claude sessions at once (desktop and cloud).

Deck is its own program (repo max0wellseltzer-wow/deck), not shipped here. This piece only asks it to install its
hooks and MCP tools into a repo: `deck install <repo>`. What Deck then does (one deep-work slot, instructions given
mid-response, bloated sessions retired into fresh ones, the library) is in Deck's README.

Why a thin piece: Max, 2026-12-05: "it already is a program on my computer"; GithubMaster ships files and hooks,
not programs (loadout/README.md). Measured: nothing here; Deck's own tests are its proof.
Installing also removes the hooks of the old budget_deck.py (the deck that lived in this repo) from the repo.

    python -B install.py <repo>
"""

import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    deck = shutil.which("deck")
    if not deck:
        raise SystemExit("REFUSED: budget.deck needs deck installed first: the deck program on PATH. Install it from the deck repo "
                         "(Install-Deck.bat on Windows); see loadout/README.md.")
    p = subprocess.run([deck, "install", str(Path(repo).resolve())], capture_output=True, text=True)
    if p.returncode:
        raise SystemExit(f"REFUSED: deck install said: {(p.stdout + p.stderr).strip()[-400:]}")
    print(p.stdout.strip())
    gone = settings_merge.unhook(repo, "budget_deck.py")
    if gone:
        print(f"removed {gone} hooks of the old budget_deck.py")


if __name__ == "__main__":
    if len(sys.argv) > 2:
        sys.exit("usage: install.py <repo>   (an existing folder; this piece has no selftest of its own)")
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("budget.deck installed")
