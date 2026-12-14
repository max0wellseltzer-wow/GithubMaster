"""lab.codebook: A glossary file of the repo's coined terms, built under a byte budget.

Why: card 091 (wave 10), resting on language assignment 8 and system 7 (the codebook layer; the contract is Max's to approve). See the card for what it asks, its floor and what kills it.

    python -B install.py <repo>          adds; safe to run twice
    python -B install.py --selftest      proves it on a temp folder; exit 0 means it works

Adds: a SessionStart hook (startup|clear) that shows .claude/codebook.md, and hookkit.py copied to .claude/hooks/. `build` writes the file from `term: x = y` lines.
Cost every session: the glossary's bytes at every start, at most 1500; nothing when the file is absent.
Measured: not measured. Builds the core only: the glossary, its byte budget and the hook. The kill test (real tokens below plain sutra with the glossary's cost added) needs card 008.
"""

import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
G = next(p for p in HERE.parents if p.name == "loadout")
sys.path.insert(0, str(G))
import settings_merge  # noqa: E402

SCRIPT = "codebook.py"
NEEDS = []     # (folder under kits/, file) copied beside it


def install(repo: Path) -> None:
    repo = Path(repo)
    if not repo.is_dir():
        raise SystemExit(f"REFUSED: {repo} is not a folder. Nothing was written.")
    settings_merge.kit(HERE, repo, SCRIPT, {"SessionStart": "startup|clear"}, "--hook")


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
    text = (repo / ".claude" / "settings.json").read_text(encoding="utf-8")
    bad += ["hook missing or doubled"] * (text.count("codebook.py") != 1)
    run = subprocess.run([sys.executable, "-S", "-B", str(hooks / SCRIPT), "--selftest"], capture_output=True, text=True)
    bad += [f"the installed copy fails: {run.stdout[-120:]}{run.stderr[-120:]}"] * (run.returncode != 0)
    for item in bad:
        print("  " + item)
    print("lab.codebook FAILED" if bad else "lab.codebook OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("lab.codebook installed")
