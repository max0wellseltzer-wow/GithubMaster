"""meter.outputs: names the 5 biggest tool outputs of a session (card 137).

    python <GithubMaster>/loadout/kits/watch/meter/meter.outputs/install.py <repo>
    python <GithubMaster>/loadout/kits/watch/meter/meter.outputs/install.py --selftest

Copies outputs.py to <repo>/.claude/hooks/. No hook, no settings. Run `python -S -B .claude/hooks/outputs.py <transcript>`.
Cost every session: 0 at start. Measured: not measured. Safe to run again.
"""

import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.place(HERE, repo, "outputs.py")


def selftest() -> int:
    repo = Path(tempfile.mkdtemp())
    install(repo)
    install(repo)
    bad = ["outputs.py not placed"] * (not (repo / ".claude" / "hooks" / "outputs.py").is_file())
    bad += ["wrote settings it should not"] * (repo / ".claude" / "settings.json").exists()
    for item in bad:
        print("  " + item)
    print("meter.outputs FAILED" if bad else "meter.outputs OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("meter.outputs installed")
