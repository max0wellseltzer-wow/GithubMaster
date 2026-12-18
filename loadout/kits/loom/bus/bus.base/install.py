"""bus.base: An append-only events.jsonl that GHM hooks, Deck and graphify all read: emit, tail, since.

    python -B install.py <repo>          copies loom_bus.py to <repo>/.claude/hooks/; safe to run twice
    python -B install.py --selftest      proves it on a temp folder; exit 0 means it works

Why: 2026-12-18 full-use research (workshop/research/2026-12-18_full-use/IDEAS.md #25): 546 pieces each poll their
own output and none hears another; the idea held through three Crucible rounds with no prior art found. The bus is
the one file they can all append to and read (`loom_bus.py emit|tail|since`; seq numbers survive rotation).
What it adds: .claude/hooks/loom_bus.py only. No hook, no setting: writers (bridge.deck, chain runs, tests) call it.
Cost every session: 0 at start, 0 hook runs. Measured: not measured (no session has used it yet).
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> Path:
    return settings_merge.place(HERE, repo, "loom_bus.py")


def selftest() -> int:
    import subprocess
    import tempfile
    bad, repo = [], Path(tempfile.mkdtemp())
    install(repo)
    install(repo)
    copied = repo / ".claude" / "hooks" / "loom_bus.py"
    bad += ["loom_bus.py not copied"] * (not copied.is_file() or copied.read_bytes() != (HERE / "loom_bus.py").read_bytes())
    bad += ["install wrote settings (it must not)"] * (repo / ".claude" / "settings.json").exists()
    ran = subprocess.run([sys.executable, "-B", str(HERE / "loom_bus.py"), "--selftest"], capture_output=True, text=True)
    bad += [f"loom_bus selftest: {ran.stdout.strip()[-200:]}"] * (ran.returncode != 0)
    bad += settings_merge.unmade_repo(Path(__file__))
    for item in bad:
        print("  " + item)
    print("bus.base FAILED" if bad else "bus.base OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("bus.base installed")
