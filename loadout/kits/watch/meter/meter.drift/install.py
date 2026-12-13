"""meter.drift: scores each forecast against the final total (card 136).

    python <GithubMaster>/loadout/kits/watch/meter/meter.drift/install.py <repo>
    python <GithubMaster>/loadout/kits/watch/meter/meter.drift/install.py --selftest

Copies drift.py to <repo>/.claude/hooks/. No hook, no settings. Run `python -S -B .claude/hooks/drift.py`. Builds the
core only: it reads .claude/state/forecast.log ("task,forecast,final"), which nothing here writes yet. Cost every
session: 0 at start. Measured: not measured. Safe to run again.
"""

import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.place(HERE, repo, "drift.py")


def selftest() -> int:
    repo = Path(tempfile.mkdtemp())
    install(repo)
    install(repo)
    bad = ["drift.py not placed"] * (not (repo / ".claude" / "hooks" / "drift.py").is_file())
    bad += ["wrote settings it should not"] * (repo / ".claude" / "settings.json").exists()
    for item in bad:
        print("  " + item)
    print("meter.drift FAILED" if bad else "meter.drift OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("meter.drift installed")
