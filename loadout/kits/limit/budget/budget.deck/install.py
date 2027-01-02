"""budget.deck: wire a repo to Deck, Max's program that runs many Claude sessions at once (desktop and cloud).

Deck ships with GithubMaster (vendor/deck, kept level with its own repo by `ghm programs sync deck`). A PC with
no `deck` command gets one that runs that copy. This piece asks Deck to install its
hooks and MCP tools into a repo: `deck install <repo>`. What Deck then does (one deep-work slot, instructions given
mid-response, bloated sessions retired into fresh ones, the library) is in Deck's README.

Why a thin piece: Max, 2026-12-05: "it already is a program on my computer". Since 2027-01-01 Deck is
also a part of GithubMaster (Max). Measured: nothing here; Deck's own tests are its proof.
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

# GithubMaster's own Deck. Named here in full: a small GithubMaster (lensGHM) made for this piece brings along what it names.
DECK = [settings_merge.LOADOUT.parent / "vendor" / "deck" / "deck", settings_merge.LOADOUT.parent / "vendor" / "programs.json"]


def stop_old_server() -> int:
    """Stop the old deck's server, the python processes whose command line runs budget_deck.py serve. Returns how
    many were stopped; 0 when none ran or the process list cannot be read."""
    try:
        if sys.platform == "win32":
            ps = ("$n = 0; Get-CimInstance Win32_Process | Where-Object { $_.ProcessId -ne $PID -and "
                  "$_.CommandLine -like ('*python*budget_deck' + '.py*serve*') } | ForEach-Object { "
                  "try { Stop-Process -Id $_.ProcessId -Force -ErrorAction Stop; $n++ } catch {} }; $n")
            r = subprocess.run(["powershell", "-NoProfile", "-Command", ps], capture_output=True, text=True, timeout=60)
            out = r.stdout.strip().splitlines()[-1:] or ["0"]
            return int(out[0]) if out[0].isdigit() else 0
        r = subprocess.run(["pkill", "-e", "-f", r"python[^ ]* .*budget_deck\.py serve"], capture_output=True,
                           text=True, timeout=30)
        return r.stdout.count("killed")
    except (OSError, subprocess.SubprocessError):
        return 0


def retire_old(repo: Path) -> None:
    gone = settings_merge.unhook(repo, "budget_deck.py")
    if gone:
        print(f"removed {gone} hooks of the old budget_deck.py")
    old = settings_merge.repo_folder(repo) / ".claude" / "hooks" / "budget_deck.py"
    new = HERE / "budget_deck.py"
    if old.is_file() and old.read_bytes() != new.read_bytes():
        try:
            shutil.copyfile(new, old)
            print(f"{old} is now the pass-through to deck")
        except OSError as e:
            print(f"{old} could not be replaced ({e}); its hooks are gone, so it no longer runs")
    stopped = stop_old_server()
    if stopped:
        print(f"stopped the old deck server ({stopped} process{'es' if stopped > 1 else ''})")


def install(repo: Path) -> None:
    import programsGHM
    gone = [str(path) for path in DECK if not path.exists()]
    if gone:
        raise SystemExit(f"REFUSED: budget.deck needs GithubMaster's own Deck: {', '.join(gone)} is not there. Nothing was written.")
    if not shutil.which("deck"):                       # hooks and a person both type `deck`: give them GHM's own copy
        code, said = programsGHM.install("deck")
        print(said)
        if code:
            raise SystemExit(f"REFUSED: budget.deck needs deck: {said}")
    p = subprocess.run([*programsGHM.command("deck"), "install", str(Path(repo).resolve())], capture_output=True, text=True)
    if p.returncode:
        raise SystemExit(f"REFUSED: deck install said: {(p.stdout + p.stderr).strip()[-400:]}")
    print(p.stdout.strip())
    retire_old(repo)


if __name__ == "__main__":
    if len(sys.argv) > 2:
        sys.exit("usage: install.py <repo>   (an existing folder; this piece has no selftest of its own)")
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("budget.deck installed")
