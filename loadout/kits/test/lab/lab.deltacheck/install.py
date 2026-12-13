"""lab.deltacheck: Refuses a packet that uses a coined term the codebook lacks; plain English words are never flagged.

Why: card 092 (wave 10), resting on system 7; dies if card 091 dies. See the card for what it asks, its floor and what kills it.

    python -B install.py <repo>          adds; safe to run twice
    python -B install.py --selftest      proves it on a temp folder; exit 0 means it works

Adds: deltacheck.py in .claude/hooks/, with codebook.py and hookkit.py beside it. No hook: run it on a packet.
Cost every session: one script run a packet; 0 at start.
Measured: not measured. Builds the core only: it sees backticked, snake_case, CamelCase and ALLCAPS terms, not bare coined words.
"""

import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
G = next(p for p in HERE.parents if p.name == "loadout")
sys.path.insert(0, str(G))
import settings_merge  # noqa: E402

SCRIPT = "deltacheck.py"
NEEDS = [("test/lab/lab.codebook", "codebook.py")]     # (folder under kits/, file) copied beside it


def install(repo: Path) -> None:
    """Copies deltacheck.py into the repo's .claude/hooks/ with codebook.py and hookkit.py beside it."""
    settings_merge.place(G / "kits" / "test" / "lab" / "lab.codebook", Path(repo), "codebook.py")
    settings_merge.place(G / "kits", Path(repo), "hookkit.py")
    settings_merge.place(HERE, Path(repo), "deltacheck.py")



def selftest() -> int:
    bad, repo = [], Path(tempfile.mkdtemp())
    subprocess.run(["git", "init", "-q", str(repo)])
    try:
        install(repo)
        install(repo)
    except SystemExit as stop:
        bad.append(f"install refused: {stop}")
    hooks = repo / ".claude" / "hooks"
    for f in [SCRIPT] + [n for _, n in NEEDS]:
        bad += [f"{f} was not copied"] * (not (hooks / f).is_file())

    run = subprocess.run([sys.executable, "-S", "-B", str(hooks / SCRIPT), "--selftest"], capture_output=True, text=True)
    bad += [f"the installed copy fails: {run.stdout[-120:]}{run.stderr[-120:]}"] * (run.returncode != 0)
    for item in bad:
        print("  " + item)
    print("lab.deltacheck FAILED" if bad else "lab.deltacheck OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("lab.deltacheck installed")
