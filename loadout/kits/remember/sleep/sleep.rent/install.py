"""sleep.rent: a night job lists installed pieces with no fresh receipt and proposes them for removal; it removes nothing.

    python <GithubMaster>/loadout/kits/remember/sleep/sleep.rent/install.py <repo>
    python install.py --selftest

Card 086, bred from the night layer (system 8) and bred child `ledgeme`. Copies sleep_rent.py and hookkit.py to .claude/hooks/, and adds one line to config/night.txt for sleep.runner.
At session end it compares the hook scripts wired in .claude/settings.json with the rows of config/ledger.md (ledger.record's log) and writes ghm-night/rent.txt: pieces whose newest receipt is older than 30 days (GHM_RENT_DAYS), missing, or on another sheet label than the ledger's newest. A list for Max, shown on weeklyGHM's page; nothing is edited or uninstalled.
Only adds a line to config/night.txt (sleep.runner runs it at session end) and names that file as allowed.
Why: a piece with no receipt is a cost with no proof, and only a list makes someone decide.
Cost every session: no bytes at start; seconds at session end; the list is read only by Max, on that page.
Measured: not measured. Dies if every proposal is refused twice running. Safe to run again.
"""

import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
G = next(p for p in HERE.parents if p.name == "loadout")
sys.path.insert(0, str(G))
import settings_merge  # noqa: E402

LINE = 'rent | 30 | python -S -B .claude/hooks/sleep_rent.py'


def install(repo: Path) -> None:
    repo = Path(repo).resolve()
    if not repo.is_dir():
        raise SystemExit(f"REFUSED: {repo} is not a folder.")
    settings_merge.place(HERE, repo, "sleep_rent.py")
    settings_merge.place(G / "kits", repo, "hookkit.py")
    settings_merge.append_lines(repo / "config" / "night.txt", [LINE], "# name | seconds | command  (sleep.runner)")
    settings_merge.allow_new(repo, ["config/night.txt"], "sleep.rent")


def selftest() -> int:
    bad = []
    done = subprocess.run([sys.executable, "-B", str(HERE / "sleep_rent.py"), "--selftest"], capture_output=True, text=True)
    bad += ["script selftest failed: " + done.stdout[-200:]] * (done.returncode != 0)
    repo = Path(tempfile.mkdtemp())
    subprocess.run(["git", "-C", str(repo), "init", "-q"], capture_output=True)
    install(repo)
    install(repo)
    bad += ["script not placed"] * (not (repo / ".claude" / "hooks" / "sleep_rent.py").is_file())
    night = (repo / "config" / "night.txt").read_text(encoding="utf-8").splitlines()
    bad += ["night line missing or doubled"] * (night.count(LINE) != 1)
    print("\n".join("  " + b for b in bad) + ("\n" if bad else "") + ("sleep.rent FAILED" if bad else "sleep.rent OK"))
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("sleep.rent installed")
