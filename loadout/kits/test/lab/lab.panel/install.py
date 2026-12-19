"""lab.panel: Prints each lever slot of a preset as filled, empty on purpose, or forgotten.

Why: card 098 (wave 10), resting on harness create/inspiration-library.md, P1 (an empty slot is a forgotten component). See the card for what it asks, its floor and what kills it.

    python -B install.py <repo>          adds; safe to run twice
    python -B install.py --selftest      proves it on a temp folder; exit 0 means it works

Adds: panel.py in .claude/hooks/. No hook.
Cost every session: none.
Measured: not measured. It reports and never fails a preset.
"""

import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
G = next(p for p in HERE.parents if p.name == "loadout")
sys.path.insert(0, str(G))
import settings_merge  # noqa: E402

SCRIPT = "panel.py"
NEEDS = []     # (folder under kits/, file) copied beside it


def install(repo: Path) -> None:
    """Copies panel.py into the repo's .claude/hooks/."""
    settings_merge.place(HERE, Path(repo), "panel.py")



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
    print("lab.panel FAILED" if bad else "lab.panel OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("lab.panel installed")
