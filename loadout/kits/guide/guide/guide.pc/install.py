"""guide.pc: pc <folder> <step>...: one single-line PowerShell 5 command per step, each checking it runs in the right git folder.

Why: 34 of 192 session cards gave Max commands for his PC, and several broke when pasted (2026-11-19_UiupVGde,
2026-11-25_Kj9uxzQi): Unix cp/rm -rf/&& in PowerShell 5, run from C:\\Users\\Max instead of the repo, multi-line
pastes cut, paths with spaces unquoted. guide_pc.py turns steps into lines that cannot do that: each goes to the folder
and throws 'wrong folder' when no .git is there, one line per step, Unix forms translated or refused. Code, no model.
guide.steps tells a session to answer as steps; this writes the PC lines of those steps (it is not a second steps rule).
What it adds to a workspace: .claude/hooks/guide_pc.py (a tool, wired to no hook; no settings written).
    python .claude/hooks/guide_pc.py C:\\GithubMaster "git pull" "cp a b && python3 x.py"
Cost every session: 0 at start, 0 per turn (run only when a session needs PC commands).
Measured: not measured (its selftest proves each break above is handled; no bench row of tokens yet).

    python -B install.py <repo>          adds; safe to run twice; refuses before writing if something is missing
    python -B install.py --selftest      proves it on a temp folder; exit 0 means it works
"""

import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
G = next(p for p in HERE.parents if p.name == "loadout")   # loadout/, at any depth
sys.path.insert(0, str(G))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.place(HERE, repo, "guide_pc.py")


def selftest() -> int:
    import tempfile
    bad, repo = [], Path(tempfile.mkdtemp())
    try:
        install(repo)
        install(repo)                                    # twice: same one file
    except SystemExit as stop:
        bad.append(f"install refused: {stop}")
    tool = repo / ".claude" / "hooks" / "guide_pc.py"
    bad += ["guide_pc.py was not placed byte for byte"] * (not tool.is_file() or tool.read_bytes() != (HERE / "guide_pc.py").read_bytes())
    bad += ["it wrote settings (it wires nothing)"] * (repo / ".claude" / "settings.json").exists()
    bad += ["something besides guide_pc.py was placed"] * (sorted(p.name for p in (repo / ".claude" / "hooks").iterdir()) != ["guide_pc.py"])
    run = subprocess.run([sys.executable, "-B", str(tool), "--selftest"], capture_output=True, text=True, timeout=60)
    bad += [f"the placed tool's selftest failed: {run.stdout[-400:]}"] * (run.returncode != 0)
    bad += settings_merge.unmade_repo(Path(__file__))    # no repo, a flag or no folder: refused, nothing written
    for item in bad:
        print("  " + item)
    print("guide.pc FAILED" if bad else "guide.pc OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("guide.pc installed")
