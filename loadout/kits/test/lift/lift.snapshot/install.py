"""lift.snapshot: saves which tests pass and shows what stopped passing since (card 295; bred from lift.marks x falsifier-view).

    python -B install.py --selftest      installs into a temp repo and checks both files landed
    python -B install.py <repo>          copies snap.py and hookkit.py to .claude/hooks/ as a tool (no hook is wired)

The script's own selftest is the proof: python -B snap.py --selftest. Cost every session: 0 at start; one pytest run
per save or diff. Measured: not measured.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    kits = next(p for p in HERE.parents if p.name == "kits")     # loadout/kits, at any depth (not kits/kits)
    settings_merge.place(kits, Path(repo), "hookkit.py")         # the dependency first: a refusal leaves no snap.py behind
    settings_merge.place(HERE, Path(repo), "snap.py")


def selftest() -> int:
    import tempfile
    bad, repo = [], Path(tempfile.mkdtemp())
    install(repo)
    hooks = repo / ".claude" / "hooks"
    bad += [f"{n} was not placed" for n in ("snap.py", "hookkit.py") if not (hooks / n).is_file()]
    bad += settings_merge.unmade_repo(Path(__file__))
    for item in bad:
        print("  " + item)
    print("LIFT SNAPSHOT INSTALL FAILED" if bad else "LIFT SNAPSHOT INSTALL OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]:
        sys.exit(selftest())
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("lift.snapshot installed")
