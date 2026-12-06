"""budget.deck: wire a repo to Deck, Max's program that runs many Claude sessions at once (desktop and cloud).

Deck is its own program (repo max0wellseltzer-wow/deck), not shipped here. This piece only asks it to install its
hooks and MCP tools into a repo: `deck install <repo>`. What Deck then does (one deep-work slot, instructions given
mid-response, bloated sessions retired into fresh ones, the library) is in Deck's README.

Why a thin piece: Max, 2026-12-05: "it already is a program on my computer"; GithubMaster ships files and hooks,
not programs (loadout/README.md). Measured: nothing here; Deck's own tests are its proof.
Installing also retires the old budget_deck.py (the deck that lived in this repo): its hooks leave the repo's settings,
the copy in the repo's .claude/hooks becomes the pass-through beside this file, and its server (budget_deck.py serve)
is stopped.

    python -B install.py <repo>
"""

import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def stop_old_server() -> int:
    """Stop the old deck's server, the processes whose command line runs budget_deck.py serve. Returns how many."""
    if sys.platform == "win32":
        ps = ("$p = Get-CimInstance Win32_Process | Where-Object { $_.ProcessId -ne $PID -and $_.CommandLine -like ('*budget_deck' + '.py*serve*') }; "
              "$p | ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }; @($p).Count")
        r = subprocess.run(["powershell", "-NoProfile", "-Command", ps], capture_output=True, text=True, timeout=60)
        return int(r.stdout.strip() or 0) if r.stdout.strip().isdigit() else 0
    r = subprocess.run(["pkill", "-f", "budget_deck.py serve"], capture_output=True, timeout=30)
    return 1 if r.returncode == 0 else 0


def retire_old(repo: Path) -> None:
    gone = settings_merge.unhook(repo, "budget_deck.py")
    if gone:
        print(f"removed {gone} hooks of the old budget_deck.py")
    old = settings_merge.repo_folder(repo) / ".claude" / "hooks" / "budget_deck.py"
    new = HERE / "budget_deck.py"
    if old.is_file() and old.read_bytes() != new.read_bytes():
        shutil.copyfile(new, old)
        print(f"{old} is now the pass-through to deck")
    stopped = stop_old_server()
    if stopped:
        print(f"stopped the old deck server ({stopped} process{'es' if stopped > 1 else ''})")


def install(repo: Path) -> None:
    deck = shutil.which("deck")
    if not deck:
        raise SystemExit("REFUSED: budget.deck needs deck installed first: the deck program on PATH. Install it from the deck repo "
                         "(Install-Deck.bat on Windows); see loadout/README.md.")
    p = subprocess.run([deck, "install", str(Path(repo).resolve())], capture_output=True, text=True)
    if p.returncode:
        raise SystemExit(f"REFUSED: deck install said: {(p.stdout + p.stderr).strip()[-400:]}")
    print(p.stdout.strip())
    retire_old(repo)


if __name__ == "__main__":
    if len(sys.argv) > 2:
        sys.exit("usage: install.py <repo>   (an existing folder; this piece has no selftest of its own)")
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("budget.deck installed")
